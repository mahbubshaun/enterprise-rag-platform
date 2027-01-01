import type {
  AnalyticsOverview,
  AuditLogItem,
  ChatMessageOut,
  ChatSessionSummary,
  ChatTurnResponse,
  CompareSearchResponse,
  DemoTenantInfo,
  DocumentChunk,
  DocumentSummary,
  EvalModeComparisonResponse,
  EvalRunDetail,
  EvalRunSummary,
  EvalTestCase,
  MetadataFilter,
  QueryResponse,
  TokenResponse,
  UserProfile,
} from './types'

const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/+$/, '')

class ApiClient {
  private accessToken: string | null = localStorage.getItem('aegis_access_token')

  setToken(token: string | null) {
    this.accessToken = token
    if (token) {
      localStorage.setItem('aegis_access_token', token)
    } else {
      localStorage.removeItem('aegis_access_token')
    }
  }

  getToken(): string | null {
    return this.accessToken
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      ...(options.headers as Record<string, string>),
    }
    if (this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`
    }
    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json'
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    })

    if (!res.ok) {
      let detail = `Request failed (${res.status})`
      try {
        const err = await res.json()
        detail = err.detail || detail
      } catch {
        // ignore JSON parse error
      }
      throw new Error(detail)
    }
    return res.json() as Promise<T>
  }

  getDemoTenants(): Promise<DemoTenantInfo[]> {
    return this.request('/api/auth/demo-tenants')
  }

  login(email: string, password: string): Promise<TokenResponse> {
    return this.request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  }

  register(payload: {
    organization_name: string
    full_name: string
    email: string
    password: string
  }): Promise<TokenResponse> {
    return this.request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  getMe(): Promise<UserProfile> {
    return this.request('/api/auth/me')
  }

  listDocuments(filters?: MetadataFilter): Promise<DocumentSummary[]> {
    const params = new URLSearchParams()
    if (filters?.source_type) params.set('source_type', filters.source_type)
    if (filters?.department) params.set('department', filters.department)
    if (filters?.confidentiality) params.set('confidentiality', filters.confidentiality)
    const qs = params.toString() ? `?${params.toString()}` : ''
    return this.request(`/api/documents${qs}`)
  }

  uploadDocument(formData: FormData): Promise<DocumentSummary> {
    return this.request('/api/documents/upload', {
      method: 'POST',
      body: formData,
    })
  }

  importNotion(payload: {
    title: string
    content: string
    notion_url?: string
    department: string
    confidentiality: string
    tags: string[]
  }): Promise<DocumentSummary> {
    return this.request('/api/documents/notion', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  importDbDump(payload: {
    title: string
    format: 'sql' | 'csv' | 'json'
    content: string
    department: string
    confidentiality: string
    tags: string[]
  }): Promise<DocumentSummary> {
    return this.request('/api/documents/db-dump', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  async getDocumentChunks(
    documentId: string,
    options?: { limit?: number; offset?: number; q?: string }
  ): Promise<{ items: DocumentChunk[]; total: number | null }> {
    const params = new URLSearchParams()
    if (options?.limit !== undefined) params.set('limit', String(options.limit))
    if (options?.offset !== undefined) params.set('offset', String(options.offset))
    if (options?.q?.trim()) params.set('q', options.q.trim())
    const qs = params.toString() ? `?${params.toString()}` : ''

    const headers: Record<string, string> = {}
    if (this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`
    }

    const res = await fetch(`${API_BASE}/api/documents/${documentId}/chunks${qs}`, { headers })
    if (!res.ok) {
      let detail = `Request failed (${res.status})`
      try {
        const err = await res.json()
        detail = err.detail || detail
      } catch {
        // ignore JSON parse error
      }
      throw new Error(detail)
    }

    const totalHeader = res.headers.get('X-Total-Count')
    const parsedTotal = totalHeader !== null ? parseInt(totalHeader, 10) : NaN
    const items = (await res.json()) as DocumentChunk[]
    return {
      items,
      total: Number.isNaN(parsedTotal) ? null : parsedTotal,
    }
  }

  deleteDocument(documentId: string): Promise<{ status: string; document_id: string }> {
    return this.request(`/api/documents/${documentId}`, {
      method: 'DELETE',
    })
  }

  queryRag(payload: {
    query: string
    search_mode: 'hybrid' | 'dense' | 'bm25'
    hybrid_alpha: number
    top_k: number
    filters?: MetadataFilter
  }): Promise<QueryResponse> {
    return this.request('/api/query', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  compareSearch(payload: {
    query: string
    hybrid_alpha: number
    top_k: number
    filters?: MetadataFilter
  }): Promise<CompareSearchResponse> {
    return this.request('/api/query/compare', {
      method: 'POST',
      body: JSON.stringify({ ...payload, search_mode: 'hybrid' }),
    })
  }

  getAnalyticsOverview(): Promise<AnalyticsOverview> {
    return this.request('/api/analytics/overview')
  }

  getAuditLogs(limit = 30): Promise<AuditLogItem[]> {
    return this.request(`/api/analytics/audit-logs?limit=${limit}`)
  }

  listChatSessions(): Promise<ChatSessionSummary[]> {
    return this.request('/api/chat/sessions')
  }

  createChatSession(title?: string): Promise<ChatSessionSummary> {
    return this.request('/api/chat/sessions', {
      method: 'POST',
      body: JSON.stringify(title ? { title } : {}),
    })
  }

  getChatMessages(sessionId: string): Promise<ChatMessageOut[]> {
    return this.request(`/api/chat/sessions/${sessionId}/messages`)
  }

  sendChatMessage(
    sessionId: string,
    payload: {
      message: string
      search_mode?: 'hybrid' | 'dense' | 'bm25'
      hybrid_alpha?: number
      top_k?: number
      filters?: MetadataFilter
    }
  ): Promise<ChatTurnResponse> {
    return this.request(`/api/chat/sessions/${sessionId}/messages`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  deleteChatSession(sessionId: string): Promise<{ status: string; session_id: string }> {
    return this.request(`/api/chat/sessions/${sessionId}`, {
      method: 'DELETE',
    })
  }

  // --- RAG Faithfulness & Eval Suite ---

  listEvalCases(): Promise<EvalTestCase[]> {
    return this.request('/api/evaluations/cases')
  }

  createEvalCase(payload: {
    question: string
    expected_answer: string
    expected_keywords: string[]
    expected_source_type?: 'pdf' | 'notion' | 'db_dump'
    expected_document_title?: string
  }): Promise<EvalTestCase> {
    return this.request('/api/evaluations/cases', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  bulkImportEvalCases(
    cases: {
      question: string
      expected_answer: string
      expected_keywords: string[]
      expected_source_type?: 'pdf' | 'notion' | 'db_dump'
      expected_document_title?: string
    }[]
  ): Promise<EvalTestCase[]> {
    return this.request('/api/evaluations/cases/bulk', {
      method: 'POST',
      body: JSON.stringify({ cases }),
    })
  }

  deleteEvalCase(caseId: string): Promise<{ status: string; case_id: string }> {
    return this.request(`/api/evaluations/cases/${caseId}`, {
      method: 'DELETE',
    })
  }

  runEvalSuite(payload: {
    name?: string
    search_mode: 'hybrid' | 'dense' | 'bm25'
    hybrid_alpha: number
    top_k: number
    case_ids?: string[]
  }): Promise<EvalRunDetail> {
    return this.request('/api/evaluations/runs', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  compareEvalModes(payload: {
    hybrid_alpha: number
    top_k: number
    case_ids?: string[]
  }): Promise<EvalModeComparisonResponse> {
    return this.request('/api/evaluations/compare-modes', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  listEvalRuns(limit = 20): Promise<EvalRunSummary[]> {
    return this.request(`/api/evaluations/runs?limit=${limit}`)
  }

  getEvalRunDetail(runId: string): Promise<EvalRunDetail> {
    return this.request(`/api/evaluations/runs/${runId}`)
  }

  deleteEvalRun(runId: string): Promise<{ status: string; run_id: string }> {
    return this.request(`/api/evaluations/runs/${runId}`, {
      method: 'DELETE',
    })
  }
}

export const api = new ApiClient()

