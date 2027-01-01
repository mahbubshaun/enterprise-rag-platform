from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.core.database import get_db_connection
from app.core.logging_config import redact_pii
from app.core.rate_limit import rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.models.schemas import (
    CompareSearchResponse,
    FaithfulnessReport,
    QueryRequest,
    QueryResponse,
    RetrievedChunk,
)
from app.services.hybrid_search import HybridResult, HybridSearchEngine
from app.services.rag_pipeline import RAGPipeline

router = APIRouter(prefix="/api/query", tags=["Hybrid RAG & Retrieval"])


def _to_retrieved_chunks(results: list[HybridResult]) -> list[RetrievedChunk]:
    return [
        RetrievedChunk(
            citation_id=idx,
            chunk_id=r.chunk_id,
            document_id=r.document_id,
            document_title=r.document_title,
            filename=r.filename,
            source_type=r.source_type,
            department=r.department,
            confidentiality=r.confidentiality,
            chunk_index=r.chunk_index,
            content=r.content,
            bm25_score=r.bm25_score,
            dense_score=r.dense_score,
            rrf_score=r.rrf_score,
            bm25_rank=r.bm25_rank,
            dense_rank=r.dense_rank,
            metadata=r.metadata,
        )
        for idx, r in enumerate(results, start=1)
    ]


@router.post(
    "",
    response_model=QueryResponse,
    dependencies=[Depends(rate_limit("rag_query", "RATE_LIMIT_QUERY_PER_MIN"))],
)
def execute_rag_query(
    req: QueryRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> QueryResponse:
    """
    Executes a tenant-isolated Hybrid Search (BM25 + Dense Vector + RRF) with metadata filtering
    and synthesizes a grounded RAG answer with inline citations.
    """
    settings = get_settings()
    filters_dict = req.filters.model_dump(exclude_none=True) if req.filters else {}
    pipeline = RAGPipeline()
    output = pipeline.run(
        tenant_id=user.tenant_id,
        query=req.query,
        search_mode=req.search_mode,
        hybrid_alpha=req.hybrid_alpha,
        top_k=req.top_k,
        filters=filters_dict,
    )

    citations = _to_retrieved_chunks(output["results"])
    eval_report = FaithfulnessReport(**output["evaluation"]) if output.get("evaluation") else None
    audit_query = redact_pii(req.query[:200]) if settings.PII_REDACTION_ENABLED else req.query[:200]

    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (id, tenant_id, user_id, user_email, action, resource, metadata_json, latency_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"aud_{uuid.uuid4().hex[:12]}",
                user.tenant_id,
                user.user_id,
                user.email,
                "RAG_QUERY",
                f"mode:{req.search_mode}",
                json.dumps(
                    {
                        "query": audit_query,
                        "search_mode": req.search_mode,
                        "hybrid_alpha": req.hybrid_alpha,
                        "filters": filters_dict,
                        "hits": len(citations),
                        "faithfulness_score": eval_report.faithfulness_score if eval_report else None,
                        "hallucination_risk": eval_report.hallucination_risk if eval_report else None,
                    }
                ),
                output["latency_ms"],
                datetime.now(timezone.utc).isoformat(),
            ),
        )

    return QueryResponse(
        query=req.query,
        answer=output["answer"],
        search_mode=req.search_mode,
        hybrid_alpha=req.hybrid_alpha,
        provider=output["provider"],
        llm_model=output["llm_model"],
        latency_ms=output["latency_ms"],
        retrieval_latency_ms=output["retrieval_latency_ms"],
        generation_latency_ms=output["generation_latency_ms"],
        tenant_id=user.tenant_id,
        filters_applied=filters_dict,
        citations=citations,
        evaluation=eval_report,
        fallback_warning=output.get("fallback_warning"),
    )


@router.post(
    "/compare",
    response_model=CompareSearchResponse,
    dependencies=[Depends(rate_limit("rag_compare", "RATE_LIMIT_QUERY_PER_MIN"))],
)
def compare_retrieval_modes(
    req: QueryRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> CompareSearchResponse:
    """Runs BM25, Dense, and Hybrid RRF side-by-side so buyers can inspect hybrid retrieval gains."""
    t0 = time.perf_counter()
    filters_dict = req.filters.model_dump(exclude_none=True) if req.filters else {}
    engine = HybridSearchEngine()

    bm25_hits = engine.search(user.tenant_id, req.query, top_k=req.top_k, search_mode="bm25", filters=filters_dict)
    dense_hits = engine.search(user.tenant_id, req.query, top_k=req.top_k, search_mode="dense", filters=filters_dict)
    hybrid_hits = engine.search(
        user.tenant_id,
        req.query,
        top_k=req.top_k,
        search_mode="hybrid",
        hybrid_alpha=req.hybrid_alpha,
        filters=filters_dict,
    )

    return CompareSearchResponse(
        query=req.query,
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        bm25_top=_to_retrieved_chunks(bm25_hits),
        dense_top=_to_retrieved_chunks(dense_hits),
        hybrid_top=_to_retrieved_chunks(hybrid_hits),
    )
