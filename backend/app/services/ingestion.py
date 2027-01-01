from __future__ import annotations

import csv
import html
import io
import ipaddress
import json
import re
import socket
import uuid
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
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


def _validate_public_url(raw_url: str) -> str:
    """Validates HTTP(S) URL and blocks private/loopback/link-local hosts (SSRF protection)."""
    parsed = urlparse(raw_url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http:// and https:// URLs are permitted.")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("URL must include a valid hostname.")
    if hostname.lower() in ("localhost", "localhost.localdomain") or hostname.lower().endswith(".local"):
        raise ValueError("Private or localhost URLs are blocked for security.")

    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Unable to resolve hostname '{hostname}'.") from exc

    for info in infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise ValueError("Target URL resolves to a restricted internal/private IP address.")

    return raw_url.strip()


def extract_readable_html(raw_html: str) -> tuple[str | None, str]:
    """Extracts page <title> and clean text blocks from HTML or plain/Markdown responses."""
    title_match = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.I | re.S)
    extracted_title = html.unescape(re.sub(r"\s+", " ", title_match.group(1))).strip() if title_match else None

    if "<html" not in raw_html.lower() and "<body" not in raw_html.lower() and "<p" not in raw_html.lower():
        return extracted_title, raw_html.strip()

    cleaned = re.sub(
        r"<(script|style|noscript|svg|nav|footer|header|iframe)[^>]*>.*?</\1>",
        " ",
        raw_html,
        flags=re.I | re.S,
    )
    cleaned = re.sub(r"<(br|hr|/p|/div|/li|/h[1-6]|/tr|/section|/article)[^>]*>", "\n", cleaned, flags=re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html.unescape(cleaned)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in cleaned.splitlines()]
    non_empty = [ln for ln in lines if len(ln) >= 2]
    return extracted_title, re.sub(r"\n{3,}", "\n\n", "\n".join(non_empty)).strip()


def fetch_url_content(url: str, max_bytes: int = 2_000_000) -> tuple[str, str]:
    """
    SSRF-safe public web/documentation page fetcher with redirect validation and size cap.
    Returns (derived_title, extracted_text).
    """
    current_url = _validate_public_url(url)
    headers = {
        "User-Agent": "AegisRAG-DocConnector/1.2 (+https://github.com/mahbubshaun/enterprise-rag-platform)",
        "Accept": "text/html,text/plain,text/markdown,application/json;q=0.9,*/*;q=0.8",
    }

    with httpx.Client(timeout=15.0, follow_redirects=False) as client:
        resp = None
        for _ in range(4):
            resp = client.get(current_url, headers=headers)
            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                next_url = urljoin(current_url, resp.headers["location"])
                current_url = _validate_public_url(next_url)
                continue
            break

        assert resp is not None
        resp.raise_for_status()
        content_bytes = resp.content[: max_bytes + 1]
        if len(content_bytes) > max_bytes:
            content_bytes = content_bytes[:max_bytes]

    decoded = content_bytes.decode(resp.encoding or "utf-8", errors="replace")
    page_title, clean_text = extract_readable_html(decoded)
    if not clean_text or len(clean_text) < 20:
        raise ValueError("Fetched URL contained no extractable textual content.")

    fallback_title = urlparse(current_url).netloc + urlparse(current_url).path.rstrip("/")
    return (page_title or fallback_title or "Imported Web Document")[:200], clean_text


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

