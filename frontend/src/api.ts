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
  RetrievedChunk,
  TenantUserOut,
  TokenResponse,
  UserProfile,
} from './types'

const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/+$/, '')

export interface StreamChatMetaEvent {
  effective_query: string
  retrieval_latency_ms: number
  provider: string
  llm_model: string
  citations: RetrievedChunk[]
}

export interface StreamChatCallbacks {
  onMeta?: (meta: StreamChatMetaEvent) => void
  onToken?: (delta: string) => void
  onDone?: (turn: ChatTurnResponse) => void
}

class ApiClient {
  private accessToken: string | null = localStorage.getItem('aegis_access_token')
  private refreshToken: string | null = localStorage.getItem('aegis_refresh_token')
  private refreshPromise: Promise<boolean> | null = null

  setToken(token: string | null) {
    this.accessToken = token
    if (token) {
      localStorage.setItem('aegis_access_token', token)
    } else {
      localStorage.removeItem('aegis_access_token')
    }
  }

  setTokens(accessToken: string | null, refreshToken: string | null) {
    this.setToken(accessToken)
    this.refreshToken = refreshToken
    if (refreshToken) {
      localStorage.setItem('aegis_refresh_token', refreshToken)
    } else {
      localStorage.removeItem('aegis_refresh_token')
    }
  }

  clearSession() {
    this.setTokens(null, null)
  }

  getToken(): string | null {
    return this.accessToken
  }

  private async tryRefreshTokens(): Promise<boolean> {
    if (!this.refreshToken) return false
    if (this.refreshPromise) return this.refreshPromise

    this.refreshPromise = (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: this.refreshToken }),
        })
        if (!res.ok) {
          this.clearSession()
          return false
        }
        const data = (await res.json()) as TokenResponse
        this.setTokens(data.access_token, data.refresh_token)
        return true
      } catch {
        return false
      } finally {
        this.refreshPromise = null
      }
    })()

    return this.refreshPromise
  }

  private async fetchWithAuth(
    path: string,
    options: RequestInit = {},
    allowRefresh = true
  ): Promise<Response> {
    const headers: Record<string, string> = {
      ...(options.headers as Record<string, string>),
    }
    if (this.accessToken) {
      headers['Authorization'] = `Bearer ${this.accessToken}`
    }
    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json'
    }

    let res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    })

    if (
      res.status === 401 &&
      allowRefresh &&
      this.refreshToken &&
      !path.startsWith('/api/auth/login') &&
      !path.startsWith('/api/auth/refresh')
    ) {
      const refreshed = await this.tryRefreshTokens()
      if (refreshed && this.accessToken) {
        headers['Authorization'] = `Bearer ${this.accessToken}`
        res = await fetch(`${API_BASE}${path}`, {
          ...options,
          headers,
        })
      }
    }

    return res
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const res = await this.fetchWithAuth(path, options)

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

  listTenantUsers(): Promise<TenantUserOut[]> {
    return this.request('/api/auth/users')
  }

  createTenantUser(payload: {
    full_name: string
    email: string
    password: string
    role: 'admin' | 'member' | 'viewer'
  }): Promise<TenantUserOut> {
    return this.request('/api/auth/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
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

  importWebUrl(payload: {
    url: string
    title?: string
    department: string
    confidentiality: string
    tags: string[]
  }): Promise<DocumentSummary> {
    return this.request('/api/documents/url', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  }

  resyncDocument(documentId: string): Promise<DocumentSummary> {
    return this.request(`/api/documents/${documentId}/resync`, {
      method: 'POST',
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

    const res = await this.fetchWithAuth(`/api/documents/${documentId}/chunks${qs}`)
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

  async exportGdprBundle(): Promise<void> {
    const res = await this.fetchWithAuth('/api/analytics/gdpr-export')
    if (!res.ok) {
      let detail = `GDPR export failed (${res.status})`
      try {
        const err = await res.json()
        detail = err.detail || detail
      } catch {
        // ignore
      }
      throw new Error(detail)
    }
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `aegisrag_gdpr_export_${new Date().toISOString().slice(0, 10)}.json`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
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

  async streamChatMessage(
    sessionId: string,
    payload: {
      message: string
      search_mode?: 'hybrid' | 'dense' | 'bm25'
      hybrid_alpha?: number
      top_k?: number
      filters?: MetadataFilter
    },
    callbacks: StreamChatCallbacks
  ): Promise<ChatTurnResponse> {
    const res = await this.fetchWithAuth(`/api/chat/sessions/${sessionId}/messages/stream`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })

    if (!res.ok || !res.body) {
      let detail = `Stream request failed (${res.status})`
      try {
        const err = await res.json()
        detail = err.detail || detail
      } catch {
        // ignore
      }
      throw new Error(detail)
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let finalTurn: ChatTurnResponse | null = null

    const processBlock = (block: string) => {
      const lines = block.split(/\r?\n/)
      let eventType = 'message'
      const dataLines: string[] = []
      for (const ln of lines) {
        if (ln.startsWith('event:')) {
          eventType = ln.slice(6).trim()
        } else if (ln.startsWith('data:')) {
          dataLines.push(ln.slice(5).trim())
        }
      }
      if (dataLines.length === 0) return
      const rawData = dataLines.join('\n')
      try {
        const parsed = JSON.parse(rawData)
        if (eventType === 'meta') {
          callbacks.onMeta?.(parsed as StreamChatMetaEvent)
        } else if (eventType === 'token' && typeof parsed.delta === 'string') {
          callbacks.onToken?.(parsed.delta)
        } else if (eventType === 'done') {
          finalTurn = parsed as ChatTurnResponse
          callbacks.onDone?.(finalTurn)
        }
      } catch {
        // ignore malformed chunk
      }
    }

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const blocks = buffer.split(/\r?\n\r?\n/)
      buffer = blocks.pop() || ''
      for (const blk of blocks) {
        if (blk.trim()) processBlock(blk)
      }
    }
    if (buffer.trim()) {
      processBlock(buffer)
    }

    if (!finalTurn) {
      throw new Error('Stream terminated without final response payload.')
    }
    return finalTurn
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
    expected_source_type?: 'pdf' | 'notion' | 'db_dump' | 'web_url'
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
      expected_source_type?: 'pdf' | 'notion' | 'db_dump' | 'web_url'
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

  async exportEvalRun(runId: string, format: 'csv' | 'markdown' | 'json'): Promise<void> {
    const res = await this.fetchWithAuth(`/api/evaluations/runs/${runId}/export?format=${format}`)
    if (!res.ok) {
      throw new Error(`Export failed (${res.status})`)
    }
    const blob = await res.blob()
    const ext = format === 'markdown' ? 'md' : format
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `aegisrag_eval_${runId}.${ext}`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  }

  deleteEvalRun(runId: string): Promise<{ status: string; run_id: string }> {
    return this.request(`/api/evaluations/runs/${runId}`, {
      method: 'DELETE',
    })
  }
}

export const api = new ApiClient()
