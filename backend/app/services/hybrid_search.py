from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any, Literal, Optional

from app.core.config import get_settings
from app.core.database import get_db_connection
from app.services.embeddings import EmbeddingService, tokenize
from app.services.vector_store import get_vector_store, matches_metadata_filter


@dataclass
class HybridResult:
    chunk_id: str
    document_id: str
    document_title: str
    filename: str
    source_type: str
    department: str
    confidentiality: str
    chunk_index: int
    content: str
    metadata: dict[str, Any]
    bm25_score: float
    dense_score: float
    rrf_score: float
    bm25_rank: Optional[int]
    dense_rank: Optional[int]


class BM25Index:
    """Pure-Python BM25Okapi lexical ranker (k1=1.5, b=0.75) for exact keyword & identifier recall."""

    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.docs = docs
        self.corpus_size = len(docs)
        self.doc_lens = [len(d) for d in docs]
        self.avgdl = (sum(self.doc_lens) / self.corpus_size) if self.corpus_size else 1.0

        self.doc_freqs: list[dict[str, int]] = []
        df: dict[str, int] = {}
        for doc in docs:
            freqs: dict[str, int] = {}
            for term in doc:
                freqs[term] = freqs.get(term, 0) + 1
            self.doc_freqs.append(freqs)
            for term in freqs:
                df[term] = df.get(term, 0) + 1

        self.idf: dict[str, float] = {}
        for term, freq in df.items():
            # Robertson-Sparck Jones IDF with smoothing
            self.idf[term] = math.log(1.0 + (self.corpus_size - freq + 0.5) / (freq + 0.5))

    def get_scores(self, query_tokens: list[str]) -> list[float]:
        if not self.corpus_size or not query_tokens:
            return [0.0] * self.corpus_size

        scores = [0.0] * self.corpus_size
        for idx in range(self.corpus_size):
            doc_len = self.doc_lens[idx]
            freqs = self.doc_freqs[idx]
            score = 0.0
            for q in query_tokens:
                tf = freqs.get(q, 0)
                if tf == 0:
                    continue
                idf = self.idf.get(q, 0.0)
                denom = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avgdl))
                score += idf * ((tf * (self.k1 + 1.0)) / denom)
            scores[idx] = score
        return scores


class HybridSearchEngine:
    """
    Combines BM25Okapi lexical search + Dense Vector Search via Reciprocal Rank Fusion (RRF),
    strictly isolated by `tenant_id` and constrained by metadata filters.
    Uses SQLite FTS5 C-level BM25 + two-stage dense reranking for large corpora (>1,500 chunks)
    so retrieval stays under ~50ms even with 100,000+ indexed chunks.
    """

    LARGE_CORPUS_THRESHOLD = 1500
    STOP_WORDS = {
        # English
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
        "from", "how", "i", "in", "is", "it", "its", "me", "my", "of", "on", "or",
        "our", "that", "the", "their", "this", "to", "us", "we", "what", "when",
        "where", "which", "who", "why", "with", "you", "your",
        # German
        "aber", "als", "am", "an", "auch", "auf", "aus", "bei", "bis", "das", "dem",
        "den", "der", "des", "die", "durch", "ein", "eine", "einem", "einen", "einer",
        "eines", "für", "hat", "haben", "ihr", "im", "ist", "mit", "nach", "nicht",
        "nur", "oder", "sich", "sie", "sind", "über", "und", "uns", "unter", "von",
        "wann", "war", "waren", "warum", "was", "welche", "welcher", "welches", "wer",
        "wie", "wir", "wird", "werden", "wo", "zu", "zum", "zur",
    }

    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedder = EmbeddingService()
        self.vector_store = get_vector_store()

    def _fts5_bm25_candidates(
        self,
        tenant_id: str,
        query: str,
        clean_filters: dict[str, Any],
        limit: int = 250,
    ) -> list[tuple[dict[str, Any], float]]:
        raw_tokens = tokenize(query)
        q_tokens = [t for t in raw_tokens if t not in self.STOP_WORDS and len(t) >= 2] or raw_tokens
        if not q_tokens:
            return []
        # Escape tokens for FTS5 OR query
        fts_expr = " OR ".join(f'"{t}"' for t in dict.fromkeys(q_tokens[:16]))

        sql = """
            SELECT c.id, c.document_id, c.chunk_index, c.content, c.metadata_json,
                   d.title AS doc_title, d.filename AS doc_filename,
                   d.source_type, d.department, d.confidentiality,
                   (-bm25(document_chunks_fts)) AS fts_score
            FROM document_chunks_fts
            JOIN document_chunks c ON c.id = document_chunks_fts.chunk_id
            JOIN documents d ON c.document_id = d.id
            WHERE document_chunks_fts MATCH ?
              AND c.tenant_id = ?
              AND d.tenant_id = ?
        """
        params: list[Any] = [fts_expr, tenant_id, tenant_id]
        if clean_filters.get("source_type"):
            sql += " AND d.source_type = ?"
            params.append(clean_filters["source_type"])
        if clean_filters.get("department"):
            sql += " AND d.department = ?"
            params.append(clean_filters["department"])
        if clean_filters.get("confidentiality"):
            sql += " AND d.confidentiality = ?"
            params.append(clean_filters["confidentiality"])
        if clean_filters.get("document_id"):
            sql += " AND d.id = ?"
            params.append(clean_filters["document_id"])

        sql += " ORDER BY bm25(document_chunks_fts) ASC LIMIT ?"
        params.append(limit)

        with get_db_connection() as conn:
            try:
                rows = conn.execute(sql, params).fetchall()
            except Exception:
                return []

        out: list[tuple[dict[str, Any], float]] = []
        for row in rows:
            meta = json.loads(row["metadata_json"])
            meta.setdefault("source_type", row["source_type"])
            meta.setdefault("department", row["department"])
            meta.setdefault("confidentiality", row["confidentiality"])
            meta.setdefault("document_id", row["document_id"])
            if not matches_metadata_filter(meta, clean_filters):
                continue
            item = {
                "chunk_id": row["id"],
                "document_id": row["document_id"],
                "document_title": row["doc_title"],
                "filename": row["doc_filename"],
                "source_type": row["source_type"],
                "department": row["department"],
                "confidentiality": row["confidentiality"],
                "chunk_index": row["chunk_index"],
                "content": row["content"],
                "metadata": meta,
            }
            out.append((item, max(float(row["fts_score"]), 0.0)))
        return out

    def search(
        self,
        tenant_id: str,
        query: str,
        top_k: int = 5,
        search_mode: Literal["hybrid", "dense", "bm25"] = "hybrid",
        hybrid_alpha: float = 0.6,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[HybridResult]:
        clean_filters = {k: v for k, v in (filters or {}).items() if v is not None and v != ""}

        with get_db_connection() as conn:
            total_chunks = conn.execute(
                "SELECT COUNT(*) AS cnt FROM document_chunks WHERE tenant_id = ?",
                (tenant_id,),
            ).fetchone()["cnt"]

        if total_chunks == 0:
            return []

        if total_chunks > self.LARGE_CORPUS_THRESHOLD:
            return self._search_large_corpus(
                tenant_id=tenant_id,
                query=query,
                top_k=top_k,
                search_mode=search_mode,
                hybrid_alpha=hybrid_alpha,
                clean_filters=clean_filters,
            )

        # Standard exact scan for small/medium corpora (<= 1,500 chunks, <15ms)
        with get_db_connection() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.document_id, c.chunk_index, c.content, c.metadata_json,
                       d.title AS doc_title, d.filename AS doc_filename,
                       d.source_type, d.department, d.confidentiality
                FROM document_chunks c
                JOIN documents d ON c.document_id = d.id
                WHERE c.tenant_id = ? AND d.tenant_id = ?
                """,
                (tenant_id, tenant_id),
            ).fetchall()

        filtered_rows = []
        chunk_lookup: dict[str, dict[str, Any]] = {}
        for row in rows:
            meta = json.loads(row["metadata_json"])
            meta.setdefault("source_type", row["source_type"])
            meta.setdefault("department", row["department"])
            meta.setdefault("confidentiality", row["confidentiality"])
            meta.setdefault("document_id", row["document_id"])
            if not matches_metadata_filter(meta, clean_filters):
                continue
            item = {
                "chunk_id": row["id"],
                "document_id": row["document_id"],
                "document_title": row["doc_title"],
                "filename": row["doc_filename"],
                "source_type": row["source_type"],
                "department": row["department"],
                "confidentiality": row["confidentiality"],
                "chunk_index": row["chunk_index"],
                "content": row["content"],
                "metadata": meta,
            }
            filtered_rows.append(item)
            chunk_lookup[row["id"]] = item

        if not filtered_rows:
            return []

        candidate_pool_k = min(len(filtered_rows), max(top_k * 4, 25))

        # 1. BM25 Lexical Ranking
        bm25_scores_map: dict[str, float] = {}
        bm25_ranks_map: dict[str, int] = {}
        if search_mode in ("hybrid", "bm25"):
            tokenized_corpus = [
                tokenize(f"{r['document_title']} {r['department']} {r['content']}")
                for r in filtered_rows
            ]
            bm25 = BM25Index(tokenized_corpus)
            q_tokens = tokenize(query)
            raw_scores = bm25.get_scores(q_tokens)

            ranked_bm25 = sorted(
                zip(filtered_rows, raw_scores),
                key=lambda pair: pair[1],
                reverse=True,
            )
            for rank_idx, (item, sc) in enumerate(ranked_bm25[:candidate_pool_k], start=1):
                bm25_scores_map[item["chunk_id"]] = float(sc)
                if sc > 0:
                    bm25_ranks_map[item["chunk_id"]] = rank_idx

        # 2. Dense Semantic Vector Ranking
        dense_scores_map: dict[str, float] = {}
        dense_ranks_map: dict[str, int] = {}
        if search_mode in ("hybrid", "dense"):
            q_embedding = self.embedder.embed_query(query)
            dense_hits = self.vector_store.query_dense(
                tenant_id=tenant_id,
                query_embedding=q_embedding,
                top_k=candidate_pool_k,
                filters=clean_filters,
            )
            for rank_idx, hit in enumerate(dense_hits, start=1):
                if hit.chunk_id in chunk_lookup:
                    dense_scores_map[hit.chunk_id] = float(hit.score)
                    dense_ranks_map[hit.chunk_id] = rank_idx

        return self._fuse_results(
            chunk_lookup=chunk_lookup,
            bm25_scores_map=bm25_scores_map,
            bm25_ranks_map=bm25_ranks_map,
            dense_scores_map=dense_scores_map,
            dense_ranks_map=dense_ranks_map,
            search_mode=search_mode,
            hybrid_alpha=hybrid_alpha,
            top_k=top_k,
        )

    def _search_large_corpus(
        self,
        *,
        tenant_id: str,
        query: str,
        top_k: int,
        search_mode: Literal["hybrid", "dense", "bm25"],
        hybrid_alpha: float,
        clean_filters: dict[str, Any],
    ) -> list[HybridResult]:
        """Two-stage FTS5 + Dense vector reranking for 10k-1M+ chunk tenants (<50ms latency)."""
        fts_hits = self._fts5_bm25_candidates(tenant_id, query, clean_filters, limit=max(top_k * 20, 160))

        chunk_lookup: dict[str, dict[str, Any]] = {}
        bm25_scores_map: dict[str, float] = {}
        bm25_ranks_map: dict[str, int] = {}

        for rank_idx, (item, score) in enumerate(fts_hits, start=1):
            cid = item["chunk_id"]
            chunk_lookup[cid] = item
            if search_mode in ("hybrid", "bm25"):
                bm25_scores_map[cid] = score
                bm25_ranks_map[cid] = rank_idx

        dense_scores_map: dict[str, float] = {}
        dense_ranks_map: dict[str, int] = {}
        if search_mode in ("hybrid", "dense"):
            q_embedding = self.embedder.embed_query(query)
            candidate_ids = list(chunk_lookup.keys()) if chunk_lookup else None
            if hasattr(self.vector_store, "query_dense") and candidate_ids:
                try:
                    dense_hits = self.vector_store.query_dense(  # type: ignore[call-arg]
                        tenant_id=tenant_id,
                        query_embedding=q_embedding,
                        top_k=max(top_k * 4, 25),
                        filters=clean_filters,
                        candidate_chunk_ids=candidate_ids,
                    )
                except TypeError:
                    dense_hits = self.vector_store.query_dense(
                        tenant_id=tenant_id,
                        query_embedding=q_embedding,
                        top_k=max(top_k * 4, 25),
                        filters=clean_filters,
                    )
            else:
                dense_hits = self.vector_store.query_dense(
                    tenant_id=tenant_id,
                    query_embedding=q_embedding,
                    top_k=max(top_k * 4, 25),
                    filters=clean_filters,
                )

            # Hydrate any dense hits not already in chunk_lookup
            missing_ids = [h.chunk_id for h in dense_hits if h.chunk_id not in chunk_lookup]
            if missing_ids:
                placeholders = ",".join("?" for _ in missing_ids)
                with get_db_connection() as conn:
                    extra_rows = conn.execute(
                        f"""
                        SELECT c.id, c.document_id, c.chunk_index, c.content, c.metadata_json,
                               d.title AS doc_title, d.filename AS doc_filename,
                               d.source_type, d.department, d.confidentiality
                        FROM document_chunks c
                        JOIN documents d ON c.document_id = d.id
                        WHERE c.tenant_id = ? AND c.id IN ({placeholders})
                        """,
                        [tenant_id, *missing_ids],
                    ).fetchall()
                for row in extra_rows:
                    chunk_lookup[row["id"]] = {
                        "chunk_id": row["id"],
                        "document_id": row["document_id"],
                        "document_title": row["doc_title"],
                        "filename": row["doc_filename"],
                        "source_type": row["source_type"],
                        "department": row["department"],
                        "confidentiality": row["confidentiality"],
                        "chunk_index": row["chunk_index"],
                        "content": row["content"],
                        "metadata": json.loads(row["metadata_json"]),
                    }

            for rank_idx, hit in enumerate(dense_hits, start=1):
                if hit.chunk_id in chunk_lookup:
                    dense_scores_map[hit.chunk_id] = float(hit.score)
                    dense_ranks_map[hit.chunk_id] = rank_idx

        if not chunk_lookup:
            return []

        return self._fuse_results(
            chunk_lookup=chunk_lookup,
            bm25_scores_map=bm25_scores_map,
            bm25_ranks_map=bm25_ranks_map,
            dense_scores_map=dense_scores_map,
            dense_ranks_map=dense_ranks_map,
            search_mode=search_mode,
            hybrid_alpha=hybrid_alpha,
            top_k=top_k,
        )

    def _fuse_results(
        self,
        *,
        chunk_lookup: dict[str, dict[str, Any]],
        bm25_scores_map: dict[str, float],
        bm25_ranks_map: dict[str, int],
        dense_scores_map: dict[str, float],
        dense_ranks_map: dict[str, int],
        search_mode: Literal["hybrid", "dense", "bm25"],
        hybrid_alpha: float,
        top_k: int,
    ) -> list[HybridResult]:
        rrf_k = self.settings.RRF_K
        candidate_ids = set(bm25_scores_map.keys()) | set(dense_scores_map.keys())

        results: list[HybridResult] = []
        for cid in candidate_ids:
            item = chunk_lookup[cid]
            b_score = bm25_scores_map.get(cid, 0.0)
            d_score = dense_scores_map.get(cid, 0.0)
            b_rank = bm25_ranks_map.get(cid)
            d_rank = dense_ranks_map.get(cid)

            if search_mode == "bm25":
                fused = b_score
            elif search_mode == "dense":
                fused = d_score
            else:
                rrf_dense = (1.0 / (rrf_k + d_rank)) if d_rank is not None else 0.0
                rrf_bm25 = (1.0 / (rrf_k + b_rank)) if b_rank is not None else 0.0
                max_possible = 1.0 / (rrf_k + 1.0)
                fused = ((hybrid_alpha * rrf_dense) + ((1.0 - hybrid_alpha) * rrf_bm25)) / max_possible

            results.append(
                HybridResult(
                    chunk_id=cid,
                    document_id=item["document_id"],
                    document_title=item["document_title"],
                    filename=item["filename"],
                    source_type=item["source_type"],
                    department=item["department"],
                    confidentiality=item["confidentiality"],
                    chunk_index=item["chunk_index"],
                    content=item["content"],
                    metadata=item["metadata"],
                    bm25_score=round(b_score, 4),
                    dense_score=round(d_score, 4),
                    rrf_score=round(fused, 4),
                    bm25_rank=b_rank,
                    dense_rank=d_rank,
                )
            )

        results.sort(key=lambda r: (r.rrf_score, r.dense_score, r.bm25_score), reverse=True)
        return results[:top_k]

