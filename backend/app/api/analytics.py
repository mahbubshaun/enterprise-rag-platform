from __future__ import annotations

import json
from fastapi import APIRouter, Depends, Query

from app.core.database import get_db_connection
from app.core.security import AuthenticatedUser, get_current_user
from app.models.schemas import AnalyticsOverview, AuditLogItem
from app.services.embeddings import EmbeddingService
from app.services.rag_pipeline import RAGPipeline
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/api/analytics", tags=["Security Telemetry & Audit"])


@router.get("/overview", response_model=AnalyticsOverview)
def get_analytics_overview(user: AuthenticatedUser = Depends(get_current_user)) -> AnalyticsOverview:
    with get_db_connection() as conn:
        tenant_row = conn.execute(
            "SELECT vector_namespace FROM tenants WHERE id = ?",
            (user.tenant_id,),
        ).fetchone()
        doc_rows = conn.execute(
            "SELECT source_type, department, confidentiality, chunk_count FROM documents WHERE tenant_id = ?",
            (user.tenant_id,),
        ).fetchall()
        query_stats = conn.execute(
            """
            SELECT COUNT(*) AS cnt, COALESCE(AVG(latency_ms), 0.0) AS avg_lat
            FROM audit_logs
            WHERE tenant_id = ? AND action IN ('RAG_QUERY', 'RAG_CHAT_TURN')
            """,
            (user.tenant_id,),
        ).fetchone()
        eval_stats = conn.execute(
            """
            SELECT COUNT(*) AS cnt,
                   COALESCE(AVG(avg_faithfulness), 0.0) AS avg_faith,
                   COALESCE(AVG(pass_rate), 0.0) AS avg_pass
            FROM eval_runs
            WHERE tenant_id = ?
            """,
            (user.tenant_id,),
        ).fetchone()

    source_breakdown: dict[str, int] = {}
    dept_breakdown: dict[str, int] = {}
    conf_breakdown: dict[str, int] = {}
    total_chunks = 0

    for r in doc_rows:
        total_chunks += r["chunk_count"]
        source_breakdown[r["source_type"]] = source_breakdown.get(r["source_type"], 0) + 1
        dept_breakdown[r["department"]] = dept_breakdown.get(r["department"], 0) + 1
        conf_breakdown[r["confidentiality"]] = conf_breakdown.get(r["confidentiality"], 0) + 1

    return AnalyticsOverview(
        tenant_id=user.tenant_id,
        tenant_name=user.tenant_name,
        vector_namespace=tenant_row["vector_namespace"] if tenant_row else f"ns_{user.tenant_slug}",
        vector_provider=get_vector_store().provider_name,
        embedding_model=EmbeddingService().active_model_name,
        llm_model=RAGPipeline().active_llm_name,
        total_documents=len(doc_rows),
        total_chunks=total_chunks,
        total_queries=query_stats["cnt"],
        avg_latency_ms=round(float(query_stats["avg_lat"]), 2),
        source_breakdown=source_breakdown,
        department_breakdown=dept_breakdown,
        confidentiality_breakdown=conf_breakdown,
        total_eval_runs=eval_stats["cnt"],
        avg_eval_faithfulness=round(float(eval_stats["avg_faith"]), 4),
        avg_eval_pass_rate=round(float(eval_stats["avg_pass"]), 4),
    )


@router.get("/audit-logs", response_model=list[AuditLogItem])
def get_audit_logs(
    limit: int = Query(default=30, ge=1, le=100),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[AuditLogItem]:
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, user_email, action, resource, metadata_json, latency_ms, created_at
            FROM audit_logs
            WHERE tenant_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user.tenant_id, limit),
        ).fetchall()

    return [
        AuditLogItem(
            id=r["id"],
            user_email=r["user_email"],
            action=r["action"],
            resource=r["resource"],
            metadata=json.loads(r["metadata_json"]),
            latency_ms=r["latency_ms"],
            created_at=r["created_at"],
        )
        for r in rows
    ]

