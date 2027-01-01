from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Iterator, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.query import _to_retrieved_chunks
from app.core.config import get_settings
from app.core.database import get_db_connection
from app.core.logging_config import redact_pii
from app.core.rate_limit import rate_limit
from app.core.security import AuthenticatedUser, get_current_user
from app.models.schemas import (
    ChatMessageOut,
    ChatMessageRequest,
    ChatSessionCreate,
    ChatSessionSummary,
    ChatTurnResponse,
    FaithfulnessReport,
    RetrievedChunk,
)
from app.services.rag_pipeline import RAGPipeline

router = APIRouter(prefix="/api/chat", tags=["Production RAG Chatbot"])


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _auto_title(message: str) -> str:
    cleaned = " ".join(message.strip().split())
    return cleaned[:56] + ("..." if len(cleaned) > 56 else "")


def _persist_chat_turn(
    *,
    session_id: str,
    sess_title: str,
    prior_count: int,
    req: ChatMessageRequest,
    filters_dict: dict,
    output: dict,
    user: AuthenticatedUser,
) -> ChatTurnResponse:
    settings = get_settings()
    citations = _to_retrieved_chunks(output["results"])
    eval_data = output.get("evaluation")
    eval_report = FaithfulnessReport(**eval_data) if eval_data else None
    user_msg_id = f"msg_{uuid.uuid4().hex[:12]}"
    asst_msg_id = f"msg_{uuid.uuid4().hex[:12]}"
    now_user = _utc_now()
    now_asst = _utc_now()

    new_title = sess_title
    if prior_count == 0 and sess_title == "New Conversation":
        new_title = _auto_title(req.message)

    asst_meta = {
        "search_mode": req.search_mode,
        "hybrid_alpha": req.hybrid_alpha,
        "provider": output["provider"],
        "llm_model": output["llm_model"],
        "retrieval_latency_ms": output["retrieval_latency_ms"],
        "effective_query": output["effective_query"],
        "filters": filters_dict,
        "evaluation": eval_data,
        "fallback_warning": output.get("fallback_warning"),
    }
    audit_query = redact_pii(req.message[:180]) if settings.PII_REDACTION_ENABLED else req.message[:180]

    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_messages (id, session_id, tenant_id, role, content, citations_json, metadata_json, latency_ms, created_at)
            VALUES (?, ?, ?, 'user', ?, '[]', ?, 0.0, ?)
            """,
            (user_msg_id, session_id, user.tenant_id, req.message, json.dumps({"filters": filters_dict}), now_user),
        )
        conn.execute(
            """
            INSERT INTO chat_messages (id, session_id, tenant_id, role, content, citations_json, metadata_json, latency_ms, created_at)
            VALUES (?, ?, ?, 'assistant', ?, ?, ?, ?, ?)
            """,
            (
                asst_msg_id,
                session_id,
                user.tenant_id,
                output["answer"],
                json.dumps([c.model_dump() for c in citations]),
                json.dumps(asst_meta),
                output["latency_ms"],
                now_asst,
            ),
        )
        conn.execute(
            "UPDATE chat_sessions SET title = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (new_title, now_asst, session_id, user.tenant_id),
        )
        conn.execute(
            """
            INSERT INTO audit_logs (id, tenant_id, user_id, user_email, action, resource, metadata_json, latency_ms, created_at)
            VALUES (?, ?, ?, ?, 'RAG_CHAT_TURN', ?, ?, ?, ?)
            """,
            (
                f"aud_{uuid.uuid4().hex[:12]}",
                user.tenant_id,
                user.user_id,
                user.email,
                f"chat:{session_id}",
                json.dumps(
                    {
                        "query": audit_query,
                        "hits": len(citations),
                        "mode": req.search_mode,
                        "faithfulness_score": eval_report.faithfulness_score if eval_report else None,
                    }
                ),
                output["latency_ms"],
                now_asst,
            ),
        )

    return ChatTurnResponse(
        session_id=session_id,
        session_title=new_title,
        effective_query=output["effective_query"],
        user_message=ChatMessageOut(
            id=user_msg_id,
            session_id=session_id,
            role="user",
            content=req.message,
            citations=[],
            metadata={"filters": filters_dict},
            latency_ms=0.0,
            created_at=now_user,
        ),
        assistant_message=ChatMessageOut(
            id=asst_msg_id,
            session_id=session_id,
            role="assistant",
            content=output["answer"],
            citations=citations,
            metadata=asst_meta,
            evaluation=eval_report,
            latency_ms=output["latency_ms"],
            created_at=now_asst,
        ),
    )


@router.get("/sessions", response_model=list[ChatSessionSummary])
def list_chat_sessions(
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[ChatSessionSummary]:
    """Lists chat threads strictly scoped to the authenticated tenant and user."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.tenant_id, s.title, s.created_at, s.updated_at,
                   COUNT(m.id) AS message_count
            FROM chat_sessions s
            LEFT JOIN chat_messages m ON s.id = m.session_id
            WHERE s.tenant_id = ? AND s.user_id = ?
            GROUP BY s.id
            ORDER BY s.updated_at DESC
            """,
            (user.tenant_id, user.user_id),
        ).fetchall()

    return [
        ChatSessionSummary(
            id=r["id"],
            tenant_id=r["tenant_id"],
            title=r["title"],
            message_count=r["message_count"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in rows
    ]


@router.post("/sessions", response_model=ChatSessionSummary, status_code=status.HTTP_201_CREATED)
def create_chat_session(
    req: Optional[ChatSessionCreate] = None,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ChatSessionSummary:
    session_id = f"chat_{uuid.uuid4().hex[:12]}"
    now = _utc_now()
    title = (req.title.strip() if req and req.title else None) or "New Conversation"

    with get_db_connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_sessions (id, tenant_id, user_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, user.tenant_id, user.user_id, title, now, now),
        )

    return ChatSessionSummary(
        id=session_id,
        tenant_id=user.tenant_id,
        title=title,
        message_count=0,
        created_at=now,
        updated_at=now,
    )


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageOut])
def get_session_messages(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[ChatMessageOut]:
    with get_db_connection() as conn:
        sess = conn.execute(
            "SELECT id FROM chat_sessions WHERE id = ? AND tenant_id = ? AND user_id = ?",
            (session_id, user.tenant_id, user.user_id),
        ).fetchone()
        if not sess:
            raise HTTPException(status_code=404, detail="Chat session not found in your workspace.")

        rows = conn.execute(
            """
            SELECT id, session_id, role, content, citations_json, metadata_json, latency_ms, created_at
            FROM chat_messages
            WHERE session_id = ? AND tenant_id = ?
            ORDER BY created_at ASC
            """,
            (session_id, user.tenant_id),
        ).fetchall()

    messages: list[ChatMessageOut] = []
    for r in rows:
        meta = json.loads(r["metadata_json"])
        eval_data = meta.get("evaluation")
        messages.append(
            ChatMessageOut(
                id=r["id"],
                session_id=r["session_id"],
                role=r["role"],
                content=r["content"],
                citations=[RetrievedChunk(**c) for c in json.loads(r["citations_json"])],
                metadata=meta,
                evaluation=FaithfulnessReport(**eval_data) if isinstance(eval_data, dict) else None,
                latency_ms=r["latency_ms"],
                created_at=r["created_at"],
            )
        )
    return messages


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatTurnResponse,
    dependencies=[Depends(rate_limit("rag_chat", "RATE_LIMIT_QUERY_PER_MIN"))],
)
def send_chat_message(
    session_id: str,
    req: ChatMessageRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ChatTurnResponse:
    """
    Executes a multi-turn, context-aware Hybrid RAG turn within a tenant-isolated chat session.
    """
    with get_db_connection() as conn:
        sess = conn.execute(
            "SELECT id, title FROM chat_sessions WHERE id = ? AND tenant_id = ? AND user_id = ?",
            (session_id, user.tenant_id, user.user_id),
        ).fetchone()
        if not sess:
            raise HTTPException(status_code=404, detail="Chat session not found in your workspace.")

        prior_rows = conn.execute(
            """
            SELECT role, content FROM chat_messages
            WHERE session_id = ? AND tenant_id = ?
            ORDER BY created_at ASC
            """,
            (session_id, user.tenant_id),
        ).fetchall()

    history = [{"role": r["role"], "content": r["content"]} for r in prior_rows]
    filters_dict = req.filters.model_dump(exclude_none=True) if req.filters else {}

    pipeline = RAGPipeline()
    output = pipeline.run(
        tenant_id=user.tenant_id,
        query=req.message,
        search_mode=req.search_mode,
        hybrid_alpha=req.hybrid_alpha,
        top_k=req.top_k,
        filters=filters_dict,
        history=history,
        tenant_name=user.tenant_name,
        allow_conversational_bypass=True,
    )

    return _persist_chat_turn(
        session_id=session_id,
        sess_title=sess["title"],
        prior_count=len(prior_rows),
        req=req,
        filters_dict=filters_dict,
        output=output,
        user=user,
    )


@router.post(
    "/sessions/{session_id}/messages/stream",
    dependencies=[Depends(rate_limit("rag_chat_stream", "RATE_LIMIT_QUERY_PER_MIN"))],
)
def stream_chat_message(
    session_id: str,
    req: ChatMessageRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> StreamingResponse:
    """
    Server-Sent Events (SSE) streaming variant of multi-turn RAG chat.
    Emits `meta` (retrieved citations), incremental `token` deltas, and final persisted `done` payload.
    """
    with get_db_connection() as conn:
        sess = conn.execute(
            "SELECT id, title FROM chat_sessions WHERE id = ? AND tenant_id = ? AND user_id = ?",
            (session_id, user.tenant_id, user.user_id),
        ).fetchone()
        if not sess:
            raise HTTPException(status_code=404, detail="Chat session not found in your workspace.")

        prior_rows = conn.execute(
            """
            SELECT role, content FROM chat_messages
            WHERE session_id = ? AND tenant_id = ?
            ORDER BY created_at ASC
            """,
            (session_id, user.tenant_id),
        ).fetchall()

    history = [{"role": r["role"], "content": r["content"]} for r in prior_rows]
    filters_dict = req.filters.model_dump(exclude_none=True) if req.filters else {}
    sess_title = sess["title"]
    prior_count = len(prior_rows)

    def _event_generator() -> Iterator[str]:
        pipeline = RAGPipeline()
        for event in pipeline.stream_run(
            tenant_id=user.tenant_id,
            query=req.message,
            search_mode=req.search_mode,
            hybrid_alpha=req.hybrid_alpha,
            top_k=req.top_k,
            filters=filters_dict,
            history=history,
            tenant_name=user.tenant_name,
            allow_conversational_bypass=True,
        ):
            etype = event["type"]
            if etype == "meta":
                citations = [c.model_dump() for c in _to_retrieved_chunks(event["results"])]
                payload = {
                    "effective_query": event["effective_query"],
                    "retrieval_latency_ms": event["retrieval_latency_ms"],
                    "provider": event["provider"],
                    "llm_model": event["llm_model"],
                    "citations": citations,
                }
                yield f"event: meta\ndata: {json.dumps(payload)}\n\n"
            elif etype == "token":
                yield f"event: token\ndata: {json.dumps({'delta': event['delta']})}\n\n"
            elif etype == "done":
                turn = _persist_chat_turn(
                    session_id=session_id,
                    sess_title=sess_title,
                    prior_count=prior_count,
                    req=req,
                    filters_dict=filters_dict,
                    output=event["result"],
                    user=user,
                )
                yield f"event: done\ndata: {turn.model_dump_json()}\n\n"

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.delete("/sessions/{session_id}")
def delete_chat_session(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    with get_db_connection() as conn:
        cur = conn.execute(
            "DELETE FROM chat_sessions WHERE id = ? AND tenant_id = ? AND user_id = ?",
            (session_id, user.tenant_id, user.user_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Chat session not found in your workspace.")
    return {"status": "deleted", "session_id": session_id}
