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
}

export interface DocumentSummary {
  id: string
  tenant_id: string
  title: string
  filename: string
  source_type: 'pdf' | 'notion' | 'db_dump' | string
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

