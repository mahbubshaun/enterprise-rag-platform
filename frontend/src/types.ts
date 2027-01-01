export interface UserProfile {
  user_id: string
  tenant_id: string
  tenant_name: string
  tenant_slug: string
  email: string
  full_name: string
  role: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: UserProfile
}

export interface DemoTenantInfo {
  tenant_name: string
  tenant_slug: string
  industry: string
  email: string
  password: string
  role: string
  document_count: number
  language?: string
}

export interface TenantUserOut {
  user_id: string
  tenant_id: string
  email: string
  full_name: string
  role: string
  created_at: string
}

export interface DocumentSummary {
  id: string
  tenant_id: string
  title: string
  filename: string
  source_type: 'pdf' | 'notion' | 'db_dump' | 'web_url' | string
  department: string
  confidentiality: 'Public' | 'Internal' | 'Confidential' | 'Restricted' | string
  tags: string[]
  chunk_count: number
  char_count: number
  status: string
  created_at: string
}

export interface DocumentChunk {
  id: string
  document_id: string
  chunk_index: number
  content: string
  metadata: Record<string, unknown>
  token_count: number
}

export interface MetadataFilter {
  source_type?: string
  department?: string
  confidentiality?: string
  document_id?: string
}

export interface RetrievedChunk {
  citation_id: number
  chunk_id: string
  document_id: string
  document_title: string
  filename: string
  source_type: string
  department: string
  confidentiality: string
  chunk_index: number
  content: string
  bm25_score: number
  dense_score: number
  rrf_score: number
  bm25_rank: number | null
  dense_rank: number | null
  metadata: Record<string, unknown>
}

export interface ClaimVerification {
  text: string
  cited_ids: number[]
  support_score: number
  status: 'supported' | 'partial' | 'unsupported'
  unverified_literals: string[]
}

export interface FaithfulnessReport {
  faithfulness_score: number
  citation_coverage: number
  answer_relevance: number
  context_precision: number
  overall_score: number
  hallucination_risk: 'low' | 'medium' | 'high'
  supported_claims: number
  total_claims: number
  invalid_citations: number[]
  warnings: string[]
  claims: ClaimVerification[]
}

export interface QueryResponse {
  query: string
  answer: string
  search_mode: 'hybrid' | 'dense' | 'bm25'
  hybrid_alpha: number
  provider: string
  llm_model: string
  latency_ms: number
  retrieval_latency_ms: number
  generation_latency_ms: number
  tenant_id: string
  filters_applied: Record<string, unknown>
  citations: RetrievedChunk[]
  evaluation?: FaithfulnessReport | null
  fallback_warning?: string | null
}

export interface CompareSearchResponse {
  query: string
  latency_ms: number
  bm25_top: RetrievedChunk[]
  dense_top: RetrievedChunk[]
  hybrid_top: RetrievedChunk[]
}

export interface AnalyticsOverview {
  tenant_id: string
  tenant_name: string
  vector_namespace: string
  vector_provider: string
  embedding_model: string
  llm_model: string
  total_documents: number
  total_chunks: number
  total_queries: number
  avg_latency_ms: number
  source_breakdown: Record<string, number>
  department_breakdown: Record<string, number>
  confidentiality_breakdown: Record<string, number>
  total_eval_runs?: number
  avg_eval_faithfulness?: number
  avg_eval_pass_rate?: number
  data_residency?: string
  pii_redaction_enabled?: boolean
  audit_retention_days?: number
}

export interface AuditLogItem {
  id: string
  user_email: string
  action: string
  resource: string
  metadata: Record<string, unknown>
  latency_ms: number
  created_at: string
}

export interface ChatSessionSummary {
  id: string
  tenant_id: string
  title: string
  message_count: number
  created_at: string
  updated_at: string
}

export interface ChatMessageOut {
  id: string
  session_id: string
  role: 'user' | 'assistant'
  content: string
  citations: RetrievedChunk[]
  metadata: Record<string, unknown>
  evaluation?: FaithfulnessReport | null
  latency_ms: number
  created_at: string
}

export interface ChatTurnResponse {
  session_id: string
  session_title: string
  user_message: ChatMessageOut
  assistant_message: ChatMessageOut
  effective_query: string
}

export interface EvalTestCase {
  id: string
  tenant_id: string
  question: string
  expected_answer: string
  expected_keywords: string[]
  expected_source_type: string | null
  expected_document_title: string | null
  created_by: string
  created_at: string
}

export interface EvalCaseResult {
  case_id: string
  question: string
  expected_answer: string
  generated_answer: string
  passed: boolean
  keyword_recall: number
  context_recall: number
  expected_answer_similarity: number
  matched_keywords: string[]
  missing_keywords: string[]
  latency_ms: number
  evaluation: FaithfulnessReport
  citations: RetrievedChunk[]
}

export interface EvalRunSummary {
  id: string
  tenant_id: string
  user_email: string
  name: string
  search_mode: 'hybrid' | 'dense' | 'bm25' | string
  hybrid_alpha: number
  top_k: number
  total_cases: number
  passed_cases: number
  pass_rate: number
  avg_faithfulness: number
  avg_citation_coverage: number
  avg_answer_relevance: number
  avg_context_recall: number
  avg_keyword_recall: number
  avg_latency_ms: number
  created_at: string
}

export interface EvalRunDetail extends EvalRunSummary {
  results: EvalCaseResult[]
}

export interface EvalModeComparisonRow {
  search_mode: 'bm25' | 'dense' | 'hybrid'
  run_id: string
  total_cases: number
  passed_cases: number
  pass_rate: number
  avg_faithfulness: number
  avg_citation_coverage: number
  avg_answer_relevance: number
  avg_context_recall: number
  avg_keyword_recall: number
  avg_latency_ms: number
}

export interface EvalModeComparisonResponse {
  tenant_id: string
  hybrid_alpha: number
  top_k: number
  total_cases: number
  modes: EvalModeComparisonRow[]
  winner_mode: string
}

