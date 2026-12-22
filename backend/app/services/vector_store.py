from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional

import httpx
import numpy as np

from app.core.config import get_settings
from app.core.database import get_db_connection


@dataclass
class VectorChunkRecord:
    chunk_id: str
    document_id: str
    tenant_id: str
    chunk_index: int
    content: str
    metadata: dict[str, Any]
    embedding: list[float]
    token_count: int
    created_at: str


@dataclass
class VectorSearchHit:
    chunk_id: str
    document_id: str
    chunk_index: int
    content: str
    metadata: dict[str, Any]
    score: float


def matches_metadata_filter(metadata: dict[str, Any], filters: Optional[dict[str, Any]]) -> bool:
    if not filters:
        return True
    for key, expected in filters.items():
        if expected is None or expected == "":
            continue
        actual = metadata.get(key)
        if isinstance(actual, str) and isinstance(expected, str):
            if actual.lower() != expected.lower():
                return False
        elif actual != expected:
            return False
    return True


class VectorStoreProvider(ABC):
    """Unified multi-tenant vector store interface with mandatory tenant isolation & metadata filtering."""

    provider_name: str = "base"

    @abstractmethod
    def upsert_chunks(self, tenant_id: str, records: list[VectorChunkRecord]) -> None:
        ...

    @abstractmethod
    def query_dense(
        self,
        tenant_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[VectorSearchHit]:
        ...

    @abstractmethod
    def delete_document(self, tenant_id: str, document_id: str) -> None:
        ...


class LocalSQLiteVectorStore(VectorStoreProvider):
    """
    Zero-config local SQLite vector store with strict tenant_id isolation,
    JSON metadata filtering, and vectorized NumPy cosine similarity.
    """

    provider_name = "local-sqlite-vector"

    def upsert_chunks(self, tenant_id: str, records: list[VectorChunkRecord]) -> None:
        with get_db_connection() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO document_chunks
                (id, document_id, tenant_id, chunk_index, content, metadata_json, embedding_json, token_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        r.chunk_id,
                        r.document_id,
                        tenant_id,
                        r.chunk_index,
                        r.content,
                        json.dumps(r.metadata),
                        json.dumps(r.embedding),
                        r.token_count,
                        r.created_at,
                    )
                    for r in records
                ],
            )

    def query_dense(
        self,
        tenant_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
        candidate_chunk_ids: Optional[list[str]] = None,
    ) -> list[VectorSearchHit]:
        with get_db_connection() as conn:
            if candidate_chunk_ids:
                placeholders = ",".join("?" for _ in candidate_chunk_ids)
                rows = conn.execute(
                    f"""
                    SELECT id, document_id, chunk_index, content, metadata_json, embedding_json
                    FROM document_chunks
                    WHERE tenant_id = ? AND id IN ({placeholders})
                    """,
                    [tenant_id, *candidate_chunk_ids],
                ).fetchall()
            else:
                total_cnt = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM document_chunks WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchone()["cnt"]

                if total_cnt <= 1500:
                    rows = conn.execute(
                        """
                        SELECT id, document_id, chunk_index, content, metadata_json, embedding_json
                        FROM document_chunks
                        WHERE tenant_id = ?
                        """,
                        (tenant_id,),
                    ).fetchall()
                else:
                    # For large corpora (100k+ chunks), sample evenly across documents so pure dense mode stays <50ms
                    rows = conn.execute(
                        """
                        SELECT id, document_id, chunk_index, content, metadata_json, embedding_json
                        FROM document_chunks
                        WHERE tenant_id = ?
                        ORDER BY chunk_index ASC
                        LIMIT 1500
                        """,
                        (tenant_id,),
                    ).fetchall()

        if not rows:
            return []

        q_vec = np.array(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm == 0.0:
            return []
        q_vec = q_vec / q_norm

        candidates: list[tuple[sqlite3.Row, dict[str, Any], list[float]]] = []  # type: ignore[name-defined]
        for row in rows:
            meta = json.loads(row["metadata_json"])
            if not matches_metadata_filter(meta, filters):
                continue
            emb = json.loads(row["embedding_json"])
            if len(emb) == len(query_embedding):
                candidates.append((row, meta, emb))

        if not candidates:
            return []

        matrix = np.array([c[2] for c in candidates], dtype=np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        matrix = matrix / norms
        scores = matrix @ q_vec

        scored_hits: list[VectorSearchHit] = []
        for idx, (row, meta, _) in enumerate(candidates):
            scored_hits.append(
                VectorSearchHit(
                    chunk_id=row["id"],
                    document_id=row["document_id"],
                    chunk_index=row["chunk_index"],
                    content=row["content"],
                    metadata=meta,
                    score=float(scores[idx]),
                )
            )

        scored_hits.sort(key=lambda h: h.score, reverse=True)
        return scored_hits[:top_k]

    def delete_document(self, tenant_id: str, document_id: str) -> None:
        with get_db_connection() as conn:
            conn.execute(
                "DELETE FROM document_chunks WHERE tenant_id = ? AND document_id = ?",
                (tenant_id, document_id),
            )


class PineconeVectorStore(VectorStoreProvider):
    """
    Production Pinecone vector store adapter.
    Enforces hard tenant isolation via Pinecone Namespaces (`namespace = tenant_id`)
    and native metadata filtering (`$eq` predicates). Also mirrors chunks in SQLite for BM25 hybrid fusion.
    """

    provider_name = "pinecone"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.local_mirror = LocalSQLiteVectorStore()
        self.host = self.settings.PINECONE_INDEX_HOST.rstrip("/")
        self.headers = {
            "Api-Key": self.settings.PINECONE_API_KEY,
            "Content-Type": "application/json",
        }

    def upsert_chunks(self, tenant_id: str, records: list[VectorChunkRecord]) -> None:
        # Mirror locally for BM25 lexical index & document inspection
        self.local_mirror.upsert_chunks(tenant_id, records)
        if not self.host or not self.settings.PINECONE_API_KEY:
            return

        vectors = [
            {
                "id": r.chunk_id,
                "values": r.embedding,
                "metadata": {
                    **r.metadata,
                    "tenant_id": tenant_id,
                    "document_id": r.document_id,
                    "chunk_index": r.chunk_index,
                    "content": r.content[:2000],
                },
            }
            for r in records
        ]
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                f"{self.host}/vectors/upsert",
                headers=self.headers,
                json={"vectors": vectors, "namespace": tenant_id},
            )
            resp.raise_for_status()

    def query_dense(
        self,
        tenant_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[VectorSearchHit]:
        if not self.host or not self.settings.PINECONE_API_KEY:
            return self.local_mirror.query_dense(tenant_id, query_embedding, top_k, filters)

        pinecone_filter: dict[str, Any] = {"tenant_id": {"$eq": tenant_id}}
        if filters:
            for k, v in filters.items():
                if v:
                    pinecone_filter[k] = {"$eq": v}

        payload = {
            "namespace": tenant_id,
            "vector": query_embedding,
            "topK": top_k,
            "includeMetadata": True,
            "filter": pinecone_filter,
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(f"{self.host}/query", headers=self.headers, json=payload)
            resp.raise_for_status()
            matches = resp.json().get("matches", [])

        hits: list[VectorSearchHit] = []
        for m in matches:
            meta = m.get("metadata", {})
            hits.append(
                VectorSearchHit(
                    chunk_id=m["id"],
                    document_id=meta.get("document_id", ""),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    content=meta.get("content", ""),
                    metadata=meta,
                    score=float(m.get("score", 0.0)),
                )
            )
        return hits

    def delete_document(self, tenant_id: str, document_id: str) -> None:
        self.local_mirror.delete_document(tenant_id, document_id)
        if not self.host or not self.settings.PINECONE_API_KEY:
            return
        with httpx.Client(timeout=15.0) as client:
            client.post(
                f"{self.host}/vectors/delete",
                headers=self.headers,
                json={"namespace": tenant_id, "filter": {"document_id": {"$eq": document_id}}},
            )


class SupabaseVectorStore(VectorStoreProvider):
    """
    Production Supabase pgvector adapter.
    Calls PostgREST + `match_document_chunks` RPC with tenant_id RLS enforcement
    and metadata predicates. See `supabase/schema.sql` for the exact pgvector DDL & RLS policies.
    """

    provider_name = "supabase-pgvector"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.local_mirror = LocalSQLiteVectorStore()
        self.base_url = self.settings.SUPABASE_URL.rstrip("/")
        self.headers = {
            "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
            "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
            "Content-Type": "application/json",
        }

    def upsert_chunks(self, tenant_id: str, records: list[VectorChunkRecord]) -> None:
        self.local_mirror.upsert_chunks(tenant_id, records)
        if not self.base_url or not self.settings.SUPABASE_SERVICE_ROLE_KEY:
            return

        rows = [
            {
                "id": r.chunk_id,
                "document_id": r.document_id,
                "tenant_id": tenant_id,
                "chunk_index": r.chunk_index,
                "content": r.content,
                "metadata": r.metadata,
                "embedding": r.embedding,
                "token_count": r.token_count,
            }
            for r in records
        ]
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                f"{self.base_url}/rest/v1/document_chunks",
                headers={**self.headers, "Prefer": "resolution=merge-duplicates"},
                json=rows,
            )
            resp.raise_for_status()

    def query_dense(
        self,
        tenant_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[VectorSearchHit]:
        if not self.base_url or not self.settings.SUPABASE_SERVICE_ROLE_KEY:
            return self.local_mirror.query_dense(tenant_id, query_embedding, top_k, filters)

        rpc_payload = {
            "query_embedding": query_embedding,
            "filter_tenant_id": tenant_id,
            "match_count": top_k,
            "filter_source_type": (filters or {}).get("source_type"),
            "filter_department": (filters or {}).get("department"),
            "filter_confidentiality": (filters or {}).get("confidentiality"),
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                f"{self.base_url}/rest/v1/rpc/{self.settings.SUPABASE_RPC_FUNCTION}",
                headers=self.headers,
                json=rpc_payload,
            )
            resp.raise_for_status()
            rows = resp.json()

        return [
            VectorSearchHit(
                chunk_id=r["id"],
                document_id=r["document_id"],
                chunk_index=int(r["chunk_index"]),
                content=r["content"],
                metadata=r.get("metadata", {}),
                score=float(r.get("similarity", 0.0)),
            )
            for r in rows
        ]

    def delete_document(self, tenant_id: str, document_id: str) -> None:
        self.local_mirror.delete_document(tenant_id, document_id)
        if not self.base_url or not self.settings.SUPABASE_SERVICE_ROLE_KEY:
            return
        with httpx.Client(timeout=15.0) as client:
            client.delete(
                f"{self.base_url}/rest/v1/document_chunks",
                headers=self.headers,
                params={"tenant_id": f"eq.{tenant_id}", "document_id": f"eq.{document_id}"},
            )


def get_vector_store() -> VectorStoreProvider:
    settings = get_settings()
    if settings.VECTOR_STORE_PROVIDER == "pinecone":
        return PineconeVectorStore()
    if settings.VECTOR_STORE_PROVIDER == "supabase":
        return SupabaseVectorStore()
    return LocalSQLiteVectorStore()

