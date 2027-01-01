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
    language: str = "en"


class TenantUserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["admin", "member", "viewer"] = "viewer"


class TenantUserOut(BaseModel):
    user_id: str
    tenant_id: str
    email: str
    full_name: str
    role: str
    created_at: str


# --- Documents & Ingestion ---

class MetadataFilter(BaseModel):
    source_type: Optional[Literal["pdf", "notion", "db_dump", "web_url"]] = None
    department: Optional[str] = None
    confidentiality: Optional[Literal["Public", "Internal", "Confidential", "Restricted"]] = None
    document_id: Optional[str] = None


class UrlImportRequest(BaseModel):
    url: str = Field(..., min_length=10, max_length=2000)
    title: Optional[str] = Field(default=None, max_length=200)
    department: str = "Engineering"
    confidentiality: Literal["Public", "Internal", "Confidential", "Restricted"] = "Public"
    tags: list[str] = Field(default_factory=list)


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


class ClaimVerification(BaseModel):
    text: str
    cited_ids: list[int] = Field(default_factory=list)
    support_score: float
    status: Literal["supported", "partial", "unsupported"]
    unverified_literals: list[str] = Field(default_factory=list)


class FaithfulnessReport(BaseModel):
    faithfulness_score: float
    citation_coverage: float
    answer_relevance: float
    context_precision: float
    overall_score: float
    hallucination_risk: Literal["low", "medium", "high"]
    supported_claims: int
    total_claims: int
    invalid_citations: list[int] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    claims: list[ClaimVerification] = Field(default_factory=list)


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
    evaluation: Optional[FaithfulnessReport] = None
    fallback_warning: Optional[str] = None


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
    total_eval_runs: int = 0
    avg_eval_faithfulness: float = 0.0
    avg_eval_pass_rate: float = 0.0
    data_residency: str = "Local Offline (Zero External Data Transfer)"
    pii_redaction_enabled: bool = True
    audit_retention_days: int = 90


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
    evaluation: Optional[FaithfulnessReport] = None
    latency_ms: float = 0.0
    created_at: str


class ChatTurnResponse(BaseModel):
    session_id: str
    session_title: str
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    effective_query: str


# --- Automated RAG Evaluation Suite ---

class EvalTestCaseCreate(BaseModel):
    question: str = Field(..., min_length=4, max_length=1000)
    expected_answer: str = Field(..., min_length=4, max_length=2000)
    expected_keywords: list[str] = Field(default_factory=list)
    expected_source_type: Optional[Literal["pdf", "notion", "db_dump", "web_url"]] = None
    expected_document_title: Optional[str] = Field(default=None, max_length=200)


class EvalTestCaseBulkImport(BaseModel):
    cases: list[EvalTestCaseCreate] = Field(..., min_length=1, max_length=50)


class EvalTestCaseOut(BaseModel):
    id: str
    tenant_id: str
    question: str
    expected_answer: str
    expected_keywords: list[str]
    expected_source_type: Optional[str] = None
    expected_document_title: Optional[str] = None
    created_by: str
    created_at: str


class EvalRunRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=160)
    search_mode: Literal["hybrid", "dense", "bm25"] = "hybrid"
    hybrid_alpha: float = Field(default=0.6, ge=0.0, le=1.0)
    top_k: int = Field(default=4, ge=1, le=12)
    case_ids: Optional[list[str]] = None


class EvalCaseResult(BaseModel):
    case_id: str
    question: str
    expected_answer: str
    generated_answer: str
    passed: bool
    keyword_recall: float
    context_recall: float
    expected_answer_similarity: float
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    latency_ms: float
    evaluation: FaithfulnessReport
    citations: list[RetrievedChunk] = Field(default_factory=list)


class EvalRunSummary(BaseModel):
    id: str
    tenant_id: str
    user_email: str
    name: str
    search_mode: str
    hybrid_alpha: float
    top_k: int
    total_cases: int
    passed_cases: int
    pass_rate: float
    avg_faithfulness: float
    avg_citation_coverage: float
    avg_answer_relevance: float
    avg_context_recall: float
    avg_keyword_recall: float
    avg_latency_ms: float
    created_at: str


class EvalRunDetail(EvalRunSummary):
    results: list[EvalCaseResult] = Field(default_factory=list)


class EvalModeComparisonRequest(BaseModel):
    hybrid_alpha: float = Field(default=0.6, ge=0.0, le=1.0)
    top_k: int = Field(default=4, ge=1, le=12)
    case_ids: Optional[list[str]] = None


class EvalModeComparisonRow(BaseModel):
    search_mode: Literal["bm25", "dense", "hybrid"]
    run_id: str
    total_cases: int
    passed_cases: int
    pass_rate: float
    avg_faithfulness: float
    avg_citation_coverage: float
    avg_answer_relevance: float
    avg_context_recall: float
    avg_keyword_recall: float
    avg_latency_ms: float


class EvalModeComparisonResponse(BaseModel):
    tenant_id: str
    hybrid_alpha: float
    top_k: int
    total_cases: int
    modes: list[EvalModeComparisonRow]
    winner_mode: str



