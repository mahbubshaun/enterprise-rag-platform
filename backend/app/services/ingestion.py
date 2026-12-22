from __future__ import annotations

import csv
import io
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from pypdf import PdfReader

from app.core.config import get_settings
from app.core.database import get_db_connection
from app.services.embeddings import EmbeddingService, tokenize
from app.services.vector_store import VectorChunkRecord, get_vector_store


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def extract_text_from_pdf(file_bytes: bytes) -> list[tuple[int, str]]:
    """Returns list of (page_number, page_text) tuples."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages: list[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((idx, text))
    return pages


def parse_notion_content(content: str) -> str:
    """Normalizes Notion Markdown, HTML, or JSON exports into clean structured text."""
    stripped = content.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            data = json.loads(stripped)
            return json.dumps(data, indent=2)
        except json.JSONDecodeError:
            pass
    # Strip basic HTML tags if HTML export
    if "<html" in stripped.lower() or "<div" in stripped.lower() or "<p>" in stripped.lower():
        text = re.sub(r"<script[^>]*>.*?</script>", " ", stripped, flags=re.S | re.I)
        text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", "\n", text)
        return re.sub(r"\n{3,}", "\n\n", text).strip()
    return stripped


def parse_db_dump(content: str, fmt: str) -> str:
    """Converts SQL, CSV, or JSON database dumps into retrieval-optimized semantic blocks."""
    fmt_lower = fmt.lower()
    if fmt_lower == "csv":
        reader = csv.DictReader(io.StringIO(content))
        lines = []
        for idx, row in enumerate(reader, start=1):
            kv = " | ".join(f"{k}: {v}" for k, v in row.items() if k and v is not None)
            lines.append(f"Record #{idx} — {kv}")
        return "\n".join(lines) if lines else content

    if fmt_lower == "json":
        try:
            parsed = json.loads(content)
            if isinstance(parsed, list):
                blocks = []
                for idx, item in enumerate(parsed, start=1):
                    if isinstance(item, dict):
                        kv = " | ".join(f"{k}: {v}" for k, v in item.items())
                        blocks.append(f"Row #{idx} — {kv}")
                    else:
                        blocks.append(f"Item #{idx} — {item}")
                return "\n".join(blocks)
            return json.dumps(parsed, indent=2)
        except json.JSONDecodeError:
            return content

    # SQL dump: preserve CREATE TABLE & INSERT statements cleanly
    cleaned = re.sub(r"/\*.*?\*/", "", content, flags=re.S)
    statements = [s.strip() for s in cleaned.split(";") if s.strip()]
    return "\n\n".join(statements)


def recursive_chunk_text(
    text: str,
    chunk_size: int = 700,
    chunk_overlap: int = 120,
) -> list[str]:
    """Paragraph- and sentence-aware recursive text splitter with configurable overlap."""
    text = re.sub(r"\r\n?", "\n", text).strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(para) > chunk_size:
            # Split oversized paragraph on sentence boundaries or newlines
            sentences = re.split(r"(?<=[.!?])\s+|\n", para)
            for sent in sentences:
                sent = sent.strip()
                if not sent:
                    continue
                if len(current) + len(sent) + 1 <= chunk_size:
                    current = f"{current} {sent}".strip()
                else:
                    if current:
                        chunks.append(current)
                    overlap_prefix = current[-chunk_overlap:].strip() if current and chunk_overlap > 0 else ""
                    current = f"{overlap_prefix} {sent}".strip() if overlap_prefix else sent
        else:
            if len(current) + len(para) + 2 <= chunk_size:
                current = f"{current}\n\n{para}".strip()
            else:
                if current:
                    chunks.append(current)
                overlap_prefix = current[-chunk_overlap:].strip() if current and chunk_overlap > 0 else ""
                current = f"{overlap_prefix}\n\n{para}".strip() if overlap_prefix else para

    if current:
        chunks.append(current)
    return chunks


class IngestionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedder = EmbeddingService()
        self.vector_store = get_vector_store()

    def ingest_document(
        self,
        *,
        tenant_id: str,
        uploaded_by: str,
        title: str,
        filename: str,
        source_type: str,
        department: str,
        confidentiality: str,
        tags: list[str],
        text_sections: list[tuple[int | None, str]],
        extra_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        doc_id = f"doc_{uuid.uuid4().hex[:12]}"
        now = _utc_now()

        chunk_payloads: list[tuple[str, dict[str, Any]]] = []
        total_chars = 0

        for page_num, section_text in text_sections:
            total_chars += len(section_text)
            sub_chunks = recursive_chunk_text(
                section_text,
                chunk_size=self.settings.CHUNK_SIZE,
                chunk_overlap=self.settings.CHUNK_OVERLAP,
            )
            for sc in sub_chunks:
                meta: dict[str, Any] = {
                    "tenant_id": tenant_id,
                    "document_id": doc_id,
                    "title": title,
                    "filename": filename,
                    "source_type": source_type,
                    "department": department,
                    "confidentiality": confidentiality,
                    "tags": tags,
                }
                if page_num is not None:
                    meta["page_number"] = page_num
                if extra_metadata:
                    meta.update(extra_metadata)
                chunk_payloads.append((sc, meta))

        if not chunk_payloads:
            raise ValueError("No extractable text found in the uploaded document.")

        embeddings = self.embedder.embed_texts([c[0] for c in chunk_payloads])

        # Persist parent document record
        with get_db_connection() as conn:
            conn.execute(
                """
                INSERT INTO documents
                (id, tenant_id, uploaded_by, title, filename, source_type, department, confidentiality,
                 tags_json, chunk_count, char_count, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_id,
                    tenant_id,
                    uploaded_by,
                    title,
                    filename,
                    source_type,
                    department,
                    confidentiality,
                    json.dumps(tags),
                    len(chunk_payloads),
                    total_chars,
                    "indexed",
                    now,
                ),
            )

        records: list[VectorChunkRecord] = []
        for idx, ((content, meta), emb) in enumerate(zip(chunk_payloads, embeddings)):
            chunk_id = f"{doc_id}_chk_{idx:03d}"
            records.append(
                VectorChunkRecord(
                    chunk_id=chunk_id,
                    document_id=doc_id,
                    tenant_id=tenant_id,
                    chunk_index=idx,
                    content=content,
                    metadata=meta,
                    embedding=emb,
                    token_count=len(tokenize(content)),
                    created_at=now,
                )
            )

        self.vector_store.upsert_chunks(tenant_id, records)

        return {
            "id": doc_id,
            "tenant_id": tenant_id,
            "title": title,
            "filename": filename,
            "source_type": source_type,
            "department": department,
            "confidentiality": confidentiality,
            "tags": tags,
            "chunk_count": len(records),
            "char_count": total_chars,
            "status": "indexed",
            "created_at": now,
        }

