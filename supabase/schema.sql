-- AegisRAG Enterprise — PostgreSQL / Supabase pgvector Schema with Row-Level Security (RLS)
-- Works both with local Docker (`docker compose --profile pgvector up`) and Supabase SQL Editor.
--
-- Vector dimension note:
--   * Default EMBEDDING_DIMENSION is 384 (matches `local-dense-semantic-384d` and `gemini-embedding-001`
--     configured with outputDimensionality=384).
--   * If switching exclusively to OpenAI `text-embedding-3-small` (1536d), alter VECTOR(384) -> VECTOR(1536)
--     and rebuild the HNSW index before ingesting.
--
-- RLS enforcement note:
--   * Service-role keys in Supabase bypass PostgreSQL RLS by design. For database-enforced RLS in
--     production, connect with a restricted non-superuser application role and set
--     `SET LOCAL app.current_tenant_id = '<tenant_id>';` inside each transaction (or pass a tenant JWT).

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS public.document_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    embedding VECTOR(384),
    token_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Fast HNSW cosine similarity index + tenant/metadata B-Tree & GIN indexes
CREATE INDEX IF NOT EXISTS idx_chunks_tenant_id ON public.document_chunks (tenant_id);
CREATE INDEX IF NOT EXISTS idx_chunks_document_id ON public.document_chunks (tenant_id, document_id);
CREATE INDEX IF NOT EXISTS idx_chunks_metadata_gin ON public.document_chunks USING GIN (metadata);
CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw
    ON public.document_chunks USING hnsw (embedding vector_cosine_ops);

-- Full-text tsvector index supporting both German and English lexical search
CREATE INDEX IF NOT EXISTS idx_chunks_content_fts_simple
    ON public.document_chunks USING GIN (to_tsvector('simple', content));

-- Enforce Row-Level Security (RLS) for non-superuser application roles
ALTER TABLE public.document_chunks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation_policy ON public.document_chunks;
CREATE POLICY tenant_isolation_policy ON public.document_chunks
    USING (tenant_id = current_setting('app.current_tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true));

-- Metadata-filtered vector search RPC called by SupabaseVectorStore
CREATE OR REPLACE FUNCTION public.match_document_chunks(
    query_embedding VECTOR(384),
    filter_tenant_id TEXT,
    match_count INT DEFAULT 10,
    filter_source_type TEXT DEFAULT NULL,
    filter_department TEXT DEFAULT NULL,
    filter_confidentiality TEXT DEFAULT NULL
)
RETURNS TABLE (
    id TEXT,
    document_id TEXT,
    chunk_index INTEGER,
    content TEXT,
    metadata JSONB,
    similarity FLOAT
)
LANGUAGE SQL STABLE
SECURITY INVOKER
AS $$
    SELECT
        dc.id,
        dc.document_id,
        dc.chunk_index,
        dc.content,
        dc.metadata,
        1 - (dc.embedding <=> query_embedding) AS similarity
    FROM public.document_chunks dc
    WHERE dc.tenant_id = filter_tenant_id
      AND (filter_source_type IS NULL OR dc.metadata->>'source_type' = filter_source_type)
      AND (filter_department IS NULL OR dc.metadata->>'department' = filter_department)
      AND (filter_confidentiality IS NULL OR dc.metadata->>'confidentiality' = filter_confidentiality)
    ORDER BY dc.embedding <=> query_embedding
    LIMIT match_count;
$$;
