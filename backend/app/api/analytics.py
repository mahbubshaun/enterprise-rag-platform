from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.core.config import get_settings
from app.core.database import get_db_connection
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.models.schemas import AnalyticsOverview, AuditLogItem
from app.services.embeddings import EmbeddingService
from app.services.rag_pipeline import RAGPipeline
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/api/analytics", tags=["Security Telemetry & Audit"])


@router.get("/overview", response_model=AnalyticsOverview)
def get_analytics_overview(user: AuthenticatedUser = Depends(get_current_user)) -> AnalyticsOverview:
    settings = get_settings()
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
        data_residency=settings.active_data_residency,
        pii_redaction_enabled=settings.PII_REDACTION_ENABLED,
        audit_retention_days=settings.AUDIT_LOG_RETENTION_DAYS,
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


@router.get("/gdpr-export")
def export_tenant_gdpr_bundle(
    user: AuthenticatedUser = Depends(require_roles("owner", "admin")),
) -> dict[str, Any]:
    """
    DSGVO / GDPR Art. 20 Data Portability Export for the authenticated tenant.
    Returns tenant metadata, RBAC users (without credential hashes), document inventory,
    chat sessions, evaluation runs, and audit logs strictly scoped to `user.tenant_id`.
    """
    settings = get_settings()
    with get_db_connection() as conn:
        tenant = conn.execute(
            "SELECT id, name, slug, plan, vector_namespace, created_at FROM tenants WHERE id = ?",
            (user.tenant_id,),
        ).fetchone()
        users = conn.execute(
            "SELECT id, email, full_name, role, created_at FROM users WHERE tenant_id = ? ORDER BY created_at ASC",
            (user.tenant_id,),
        ).fetchall()
        documents = conn.execute(
            """
            SELECT id, title, filename, source_type, department, confidentiality, tags_json,
                   chunk_count, char_count, status, created_at
            FROM documents WHERE tenant_id = ? ORDER BY created_at DESC
            """,
            (user.tenant_id,),
        ).fetchall()
        sessions = conn.execute(
            "SELECT id, user_id, title, created_at, updated_at FROM chat_sessions WHERE tenant_id = ?",
            (user.tenant_id,),
        ).fetchall()
        audit_logs = conn.execute(
            """
            SELECT id, user_email, action, resource, metadata_json, latency_ms, created_at
            FROM audit_logs WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 500
            """,
            (user.tenant_id,),
        ).fetchall()

    return {
        "schema_version": "gdpr-export-v1",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "exported_by": user.email,
        "data_residency": settings.active_data_residency,
        "pii_redaction_enabled": settings.PII_REDACTION_ENABLED,
        "audit_retention_days": settings.AUDIT_LOG_RETENTION_DAYS,
        "tenant": dict(tenant) if tenant else {"id": user.tenant_id},
        "users": [dict(u) for u in users],
        "documents": [
            {
                **{k: d[k] for k in d.keys() if k != "tags_json"},
                "tags": json.loads(d["tags_json"]),
            }
            for d in documents
        ],
        "chat_sessions": [dict(s) for s in sessions],
        "audit_logs": [
            {
                **{k: a[k] for k in a.keys() if k != "metadata_json"},
                "metadata": json.loads(a["metadata_json"]),
            }
            for a in audit_logs
        ],
    }
