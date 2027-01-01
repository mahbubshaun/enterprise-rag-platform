from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from app.core.config import get_settings


def _ensure_db_dir(db_path: str) -> None:
    if db_path != ":memory:":
        parent = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(parent, exist_ok=True)


@contextmanager
def get_db_connection() -> Iterator[sqlite3.Connection]:
    settings = get_settings()
    _ensure_db_dir(settings.DATABASE_PATH)
    conn = sqlite3.connect(settings.DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_db_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tenants (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                plan TEXT NOT NULL DEFAULT 'enterprise',
                vector_namespace TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin',
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id);

            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                uploaded_by TEXT NOT NULL,
                title TEXT NOT NULL,
                filename TEXT NOT NULL,
                source_type TEXT NOT NULL,
                department TEXT NOT NULL DEFAULT 'General',
                confidentiality TEXT NOT NULL DEFAULT 'Internal',
                tags_json TEXT NOT NULL DEFAULT '[]',
                chunk_count INTEGER NOT NULL DEFAULT 0,
                char_count INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'indexed',
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_documents_tenant ON documents(tenant_id);
            CREATE INDEX IF NOT EXISTS idx_documents_filters ON documents(tenant_id, source_type, department, confidentiality);

            CREATE TABLE IF NOT EXISTS document_chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                token_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chunks_tenant ON document_chunks(tenant_id);
            CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(document_id);
            CREATE INDEX IF NOT EXISTS idx_chunks_doc_order ON document_chunks(document_id, tenant_id, chunk_index);

            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                user_email TEXT NOT NULL,
                action TEXT NOT NULL,
                resource TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                latency_ms REAL NOT NULL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_audit_tenant ON audit_logs(tenant_id, created_at DESC);

            CREATE TABLE IF NOT EXISTS chat_sessions (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chat_sessions_tenant ON chat_sessions(tenant_id, updated_at DESC);

            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                citations_json TEXT NOT NULL DEFAULT '[]',
                metadata_json TEXT NOT NULL DEFAULT '{}',
                latency_ms REAL NOT NULL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id, created_at ASC);

            CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
                chunk_id UNINDEXED,
                tenant_id UNINDEXED,
                content
            );

            CREATE TRIGGER IF NOT EXISTS trg_chunks_ai AFTER INSERT ON document_chunks BEGIN
                INSERT INTO document_chunks_fts (chunk_id, tenant_id, content)
                VALUES (new.id, new.tenant_id, new.content);
            END;

            CREATE TRIGGER IF NOT EXISTS trg_chunks_ad AFTER DELETE ON document_chunks BEGIN
                DELETE FROM document_chunks_fts WHERE chunk_id = old.id;
            END;

            CREATE TABLE IF NOT EXISTS eval_test_cases (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                question TEXT NOT NULL,
                expected_answer TEXT NOT NULL,
                expected_keywords_json TEXT NOT NULL DEFAULT '[]',
                expected_source_type TEXT,
                expected_document_title TEXT,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_eval_cases_tenant ON eval_test_cases(tenant_id, created_at DESC);

            CREATE TABLE IF NOT EXISTS eval_runs (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                user_email TEXT NOT NULL,
                name TEXT NOT NULL,
                search_mode TEXT NOT NULL,
                hybrid_alpha REAL NOT NULL DEFAULT 0.6,
                top_k INTEGER NOT NULL DEFAULT 4,
                total_cases INTEGER NOT NULL DEFAULT 0,
                passed_cases INTEGER NOT NULL DEFAULT 0,
                pass_rate REAL NOT NULL DEFAULT 0.0,
                avg_faithfulness REAL NOT NULL DEFAULT 0.0,
                avg_citation_coverage REAL NOT NULL DEFAULT 0.0,
                avg_answer_relevance REAL NOT NULL DEFAULT 0.0,
                avg_context_recall REAL NOT NULL DEFAULT 0.0,
                avg_keyword_recall REAL NOT NULL DEFAULT 0.0,
                avg_latency_ms REAL NOT NULL DEFAULT 0.0,
                results_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_eval_runs_tenant ON eval_runs(tenant_id, created_at DESC);
            """
        )

        # One-time backfill if existing chunks predate the FTS5 index
        chunk_cnt = conn.execute("SELECT COUNT(*) AS cnt FROM document_chunks").fetchone()["cnt"]
        fts_cnt = conn.execute("SELECT COUNT(*) AS cnt FROM document_chunks_fts").fetchone()["cnt"]
        if chunk_cnt > 0 and fts_cnt == 0:
            conn.execute(
                """
                INSERT INTO document_chunks_fts (chunk_id, tenant_id, content)
                SELECT id, tenant_id, content FROM document_chunks
                """
            )

