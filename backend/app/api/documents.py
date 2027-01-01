from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status

from app.core.config import get_settings
from app.core.database import get_db_connection
from app.core.security import AuthenticatedUser, get_current_user, require_roles
from app.models.schemas import (
    DbDumpImportRequest,
    DocumentChunkOut,
    DocumentSummary,
    NotionImportRequest,
    UrlImportRequest,
)
from app.services.ingestion import (
    IngestionService,
    extract_text_from_pdf,
    fetch_url_content,
    parse_db_dump,
    parse_notion_content,
)
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/api/documents", tags=["Documents & Ingestion"])


def _record_audit(
    user: AuthenticatedUser,
    action: str,
    resource: str,
    metadata: dict,
    latency_ms: float,
) -> None:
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
                action,
                resource,
                json.dumps(metadata),
                round(latency_ms, 2),
                datetime.now(timezone.utc).isoformat(),
            ),
        )


@router.get("", response_model=list[DocumentSummary])
def list_documents(
    source_type: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    confidentiality: Optional[str] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[DocumentSummary]:
    """Lists documents strictly scoped to the authenticated user's tenant."""
    sql = "SELECT * FROM documents WHERE tenant_id = ?"
    params: list[str] = [user.tenant_id]

    if source_type:
        sql += " AND source_type = ?"
        params.append(source_type)
    if department:
        sql += " AND department = ?"
        params.append(department)
    if confidentiality:
        sql += " AND confidentiality = ?"
        params.append(confidentiality)

    sql += " ORDER BY created_at DESC"

    with get_db_connection() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [
        DocumentSummary(
            id=r["id"],
            tenant_id=r["tenant_id"],
            title=r["title"],
            filename=r["filename"],
            source_type=r["source_type"],
            department=r["department"],
            confidentiality=r["confidentiality"],
            tags=json.loads(r["tags_json"]),
            chunk_count=r["chunk_count"],
            char_count=r["char_count"],
            status=r["status"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("/upload", response_model=DocumentSummary, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    source_type: Optional[str] = Form(default=None),
    department: str = Form(default="General"),
    confidentiality: str = Form(default="Internal"),
    tags: str = Form(default=""),
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> DocumentSummary:
    """
    Uploads and indexes a PDF, Notion export (.md/.html/.txt), or Database Dump (.sql/.csv/.json)
    into the authenticated tenant's isolated vector namespace.
    """
    t0 = time.perf_counter()
    settings = get_settings()
    raw_bytes = await file.read(settings.max_upload_bytes + 1)
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Uploaded file exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    filename = file.filename or "untitled.txt"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"

    inferred_source = source_type
    if not inferred_source:
        if ext == "pdf":
            inferred_source = "pdf"
        elif ext in ("sql", "csv", "json"):
            inferred_source = "db_dump"
        else:
            inferred_source = "notion"

    try:
        if ext == "pdf":
            sections = [(p, txt) for p, txt in extract_text_from_pdf(raw_bytes)]
            if not sections:
                raise ValueError("PDF contains no extractable text layer.")
        else:
            decoded = raw_bytes.decode("utf-8", errors="replace")
            if inferred_source == "db_dump":
                fmt = ext if ext in ("sql", "csv", "json") else "sql"
                sections = [(None, parse_db_dump(decoded, fmt))]
            else:
                sections = [(None, parse_notion_content(decoded))]
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {exc}") from exc

    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    doc_title = (title or filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")).strip()

    ingestor = IngestionService()
    doc = ingestor.ingest_document(
        tenant_id=user.tenant_id,
        uploaded_by=user.user_id,
        title=doc_title,
        filename=filename,
        source_type=inferred_source,
        department=department,
        confidentiality=confidentiality,
        tags=tag_list,
        text_sections=sections,
    )

    latency = (time.perf_counter() - t0) * 1000.0
    _record_audit(
        user,
        "DOCUMENT_UPLOADED",
        f"document:{doc['id']}",
        {"filename": filename, "source_type": inferred_source, "chunks": doc["chunk_count"]},
        latency,
    )
    return DocumentSummary(**doc)


@router.post("/notion", response_model=DocumentSummary, status_code=status.HTTP_201_CREATED)
def import_notion_page(
    req: NotionImportRequest,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> DocumentSummary:
    """Ingests a Notion page (Markdown/HTML/JSON) directly into the tenant's hybrid index."""
    t0 = time.perf_counter()
    processed = parse_notion_content(req.content)
    filename = f"notion_{req.title.lower().replace(' ', '_')[:40]}.md"

    ingestor = IngestionService()
    doc = ingestor.ingest_document(
        tenant_id=user.tenant_id,
        uploaded_by=user.user_id,
        title=req.title,
        filename=filename,
        source_type="notion",
        department=req.department,
        confidentiality=req.confidentiality,
        tags=req.tags,
        text_sections=[(None, processed)],
        extra_metadata={"notion_url": req.notion_url} if req.notion_url else None,
    )
    latency = (time.perf_counter() - t0) * 1000.0
    _record_audit(
        user,
        "NOTION_PAGE_IMPORTED",
        f"document:{doc['id']}",
        {"title": req.title, "chunks": doc["chunk_count"]},
        latency,
    )
    return DocumentSummary(**doc)


@router.post("/db-dump", response_model=DocumentSummary, status_code=status.HTTP_201_CREATED)
def import_db_dump(
    req: DbDumpImportRequest,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> DocumentSummary:
    """Ingests a SQL, CSV, or JSON database dump into the tenant's hybrid index."""
    t0 = time.perf_counter()
    processed = parse_db_dump(req.content, req.format)
    filename = f"{req.title.lower().replace(' ', '_')[:40]}.{req.format}"

    ingestor = IngestionService()
    doc = ingestor.ingest_document(
        tenant_id=user.tenant_id,
        uploaded_by=user.user_id,
        title=req.title,
        filename=filename,
        source_type="db_dump",
        department=req.department,
        confidentiality=req.confidentiality,
        tags=req.tags,
        text_sections=[(None, processed)],
        extra_metadata={"dump_format": req.format},
    )
    latency = (time.perf_counter() - t0) * 1000.0
    _record_audit(
        user,
        "DB_DUMP_IMPORTED",
        f"document:{doc['id']}",
        {"title": req.title, "format": req.format, "chunks": doc["chunk_count"]},
        latency,
    )
    return DocumentSummary(**doc)


@router.post("/url", response_model=DocumentSummary, status_code=status.HTTP_201_CREATED)
def import_web_url(
    req: UrlImportRequest,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> DocumentSummary:
    """Fetches a public web/documentation page (with SSRF protection) and indexes it into the tenant's vault."""
    t0 = time.perf_counter()
    try:
        derived_title, clean_text = fetch_url_content(req.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch URL: {exc}") from exc

    doc_title = (req.title or derived_title).strip()
    safe_slug = "".join(c if c.isalnum() else "_" for c in doc_title.lower())[:40].strip("_") or "webpage"
    filename = f"web_{safe_slug}.html"

    ingestor = IngestionService()
    doc = ingestor.ingest_document(
        tenant_id=user.tenant_id,
        uploaded_by=user.user_id,
        title=doc_title,
        filename=filename,
        source_type="web_url",
        department=req.department,
        confidentiality=req.confidentiality,
        tags=req.tags,
        text_sections=[(None, clean_text)],
        extra_metadata={"source_url": req.url.strip()},
    )
    latency = (time.perf_counter() - t0) * 1000.0
    _record_audit(
        user,
        "URL_INGESTED",
        f"document:{doc['id']}",
        {"url": req.url.strip(), "title": doc_title, "chunks": doc["chunk_count"]},
        latency,
    )
    return DocumentSummary(**doc)


@router.post("/{document_id}/resync", response_model=DocumentSummary)
def resync_url_document(
    document_id: str,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin", "member")),
) -> DocumentSummary:
    """Re-fetches and re-indexes a `web_url` document in place so tenant knowledge stays fresh."""
    t0 = time.perf_counter()
    with get_db_connection() as conn:
        doc_row = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND tenant_id = ?",
            (document_id, user.tenant_id),
        ).fetchone()
        if not doc_row:
            raise HTTPException(status_code=404, detail="Document not found in your organization.")
        if doc_row["source_type"] != "web_url":
            raise HTTPException(status_code=400, detail="Only web_url documents support live re-sync.")
        first_chunk = conn.execute(
            "SELECT metadata_json FROM document_chunks WHERE document_id = ? AND tenant_id = ? LIMIT 1",
            (document_id, user.tenant_id),
        ).fetchone()

    source_url = None
    if first_chunk:
        source_url = json.loads(first_chunk["metadata_json"]).get("source_url")
    if not source_url:
        raise HTTPException(status_code=400, detail="Document is missing stored source_url metadata.")

    try:
        _, clean_text = fetch_url_content(source_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to re-fetch URL: {exc}") from exc

    tags = json.loads(doc_row["tags_json"])
    with get_db_connection() as conn:
        conn.execute("DELETE FROM documents WHERE id = ? AND tenant_id = ?", (document_id, user.tenant_id))
    get_vector_store().delete_document(user.tenant_id, document_id)

    ingestor = IngestionService()
    new_doc = ingestor.ingest_document(
        tenant_id=user.tenant_id,
        uploaded_by=user.user_id,
        title=doc_row["title"],
        filename=doc_row["filename"],
        source_type="web_url",
        department=doc_row["department"],
        confidentiality=doc_row["confidentiality"],
        tags=tags,
        text_sections=[(None, clean_text)],
        extra_metadata={"source_url": source_url},
    )
    latency = (time.perf_counter() - t0) * 1000.0
    _record_audit(
        user,
        "URL_RESYNCED",
        f"document:{new_doc['id']}",
        {"source_url": source_url, "previous_doc_id": document_id, "chunks": new_doc["chunk_count"]},
        latency,
    )
    return DocumentSummary(**new_doc)


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkOut])
def get_document_chunks(
    document_id: str,
    response: Response,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    q: Optional[str] = Query(default=None, max_length=200),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[DocumentChunkOut]:
    """Returns paginated indexed chunks for a document, strictly verifying tenant ownership."""
    search_term = q.strip() if q else ""

    with get_db_connection() as conn:
        doc = conn.execute(
            "SELECT id FROM documents WHERE id = ? AND tenant_id = ?",
            (document_id, user.tenant_id),
        ).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found in your organization.")

        where_sql = "WHERE document_id = ? AND tenant_id = ?"
        params: list[object] = [document_id, user.tenant_id]
        if search_term:
            where_sql += " AND LOWER(content) LIKE ?"
            params.append(f"%{search_term.lower()}%")

        total_count = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM document_chunks {where_sql}",
            params,
        ).fetchone()["cnt"]

        rows = conn.execute(
            f"""
            SELECT id, document_id, chunk_index, content, metadata_json, token_count
            FROM document_chunks
            {where_sql}
            ORDER BY chunk_index ASC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()

    response.headers["X-Total-Count"] = str(total_count)

    return [
        DocumentChunkOut(
            id=r["id"],
            document_id=r["document_id"],
            chunk_index=r["chunk_index"],
            content=r["content"],
            metadata=json.loads(r["metadata_json"]),
            token_count=r["token_count"],
        )
        for r in rows
    ]


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(
    document_id: str,
    user: AuthenticatedUser = Depends(require_roles("owner", "admin")),
) -> dict[str, str]:
    """Deletes a document and its vectors strictly within the authenticated tenant's scope."""
    with get_db_connection() as conn:
        doc = conn.execute(
            "SELECT id, title FROM documents WHERE id = ? AND tenant_id = ?",
            (document_id, user.tenant_id),
        ).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found in your organization.")

        conn.execute(
            "DELETE FROM documents WHERE id = ? AND tenant_id = ?",
            (document_id, user.tenant_id),
        )

    get_vector_store().delete_document(user.tenant_id, document_id)
    _record_audit(
        user,
        "DOCUMENT_DELETED",
        f"document:{document_id}",
        {"title": doc["title"]},
        0.0,
    )
    return {"status": "deleted", "document_id": document_id}

