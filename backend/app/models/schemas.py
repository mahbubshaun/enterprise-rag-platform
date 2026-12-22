from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


# --- Auth & Multi-Tenancy ---

class RegisterRequest(BaseModel):
    organization_name: str = Field(..., min_length=2, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UserProfile(BaseModel):
    user_id: str
    tenant_id: str
    tenant_name: str
    tenant_slug: str
    email: str
    full_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfile


class DemoTenantInfo(BaseModel):
    tenant_name: str
    tenant_slug: str
    industry: str
    email: str
    password: str
    role: str
    document_count: int


# --- Documents & Ingestion ---

class MetadataFilter(BaseModel):
    source_type: Optional[Literal["pdf", "notion", "db_dump"]] = None
    department: Optional[str] = None
    confidentiality: Optional[Literal["Public", "Internal", "Confidential", "Restricted"]] = None
    document_id: Optional[str] = None


class NotionImportRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=10)
    notion_url: Optional[str] = None
    department: str = "Engineering"
    confidentiality: Literal["Public", "Internal", "Confidential", "Restricted"] = "Internal"
    tags: list[str] = Field(default_factory=list)


class DbDumpImportRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    format: Literal["sql", "csv", "json"] = "sql"
    content: str = Field(..., min_length=10)
    department: str = "Data & Analytics"
    confidentiality: Literal["Public", "Internal", "Confidential", "Restricted"] = "Confidential"
    tags: list[str] = Field(default_factory=list)


class DocumentSummary(BaseModel):
    id: str
    tenant_id: str
    title: str
    filename: str
    source_type: str
    department: str
    confidentiality: str
    tags: list[str]
    chunk_count: int
    char_count: int
    status: str
    created_at: str


class DocumentChunkOut(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    content: str
    metadata: dict[str, Any]
    token_count: int


# --- Hybrid Search & RAG ---

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)
    search_mode: Literal["hybrid", "dense", "bm25"] = "hybrid"
    hybrid_alpha: float = Field(default=0.6, ge=0.0, le=1.0)
    top_k: int = Field(default=5, ge=1, le=20)
    filters: Optional[MetadataFilter] = None


class RetrievedChunk(BaseModel):
    citation_id: int
    chunk_id: str
    document_id: str
    document_title: str
    filename: str
    source_type: str
    department: str
    confidentiality: str
    chunk_index: int
    content: str
    bm25_score: float
    dense_score: float
    rrf_score: float
    bm25_rank: Optional[int] = None
    dense_rank: Optional[int] = None
    metadata: dict[str, Any]


class QueryResponse(BaseModel):
    query: str
    answer: str
    search_mode: str
    hybrid_alpha: float
    provider: str
    llm_model: str
    latency_ms: float
    retrieval_latency_ms: float
    generation_latency_ms: float
    tenant_id: str
    filters_applied: dict[str, Any]
    citations: list[RetrievedChunk]


class CompareSearchResponse(BaseModel):
    query: str
    latency_ms: float
    bm25_top: list[RetrievedChunk]
    dense_top: list[RetrievedChunk]
    hybrid_top: list[RetrievedChunk]


# --- Analytics & Telemetry ---

class AnalyticsOverview(BaseModel):
    tenant_id: str
    tenant_name: str
    vector_namespace: str
    vector_provider: str
    embedding_model: str
    llm_model: str
    total_documents: int
    total_chunks: int
    total_queries: int
    avg_latency_ms: float
    source_breakdown: dict[str, int]
    department_breakdown: dict[str, int]
    confidentiality_breakdown: dict[str, int]


class AuditLogItem(BaseModel):
    id: str
    user_email: str
    action: str
    resource: str
    metadata: dict[str, Any]
    latency_ms: float
    created_at: str


# --- Multi-Turn Production Chatbot ---

class ChatSessionCreate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)


class ChatSessionSummary(BaseModel):
    id: str
    tenant_id: str
    title: str
    message_count: int
    created_at: str
    updated_at: str


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    search_mode: Literal["hybrid", "dense", "bm25"] = "hybrid"
    hybrid_alpha: float = Field(default=0.6, ge=0.0, le=1.0)
    top_k: int = Field(default=4, ge=1, le=12)
    filters: Optional[MetadataFilter] = None


class ChatMessageOut(BaseModel):
    id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    citations: list[RetrievedChunk] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    latency_ms: float = 0.0
    created_at: str


class ChatTurnResponse(BaseModel):
    session_id: str
    session_title: str
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    effective_query: str


