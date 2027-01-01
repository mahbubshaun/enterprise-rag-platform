import React, { useState } from 'react'
import {
  Clock,
  Database,
  FileText,
  Filter,
  Search,
  Shield,
  Sliders,
  Sparkles,
  BookOpen,
} from 'lucide-react'
import { api } from '../api'
import type { MetadataFilter, QueryResponse, UserProfile } from '../types'
import { FaithfulnessBadge } from './FaithfulnessBadge'
import { MarkdownAnswer } from './MarkdownAnswer'

interface QueryConsoleProps {
  user: UserProfile
  onQueryComplete: () => void
}

const SUGGESTED_QUERIES: Record<string, string[]> = {
  'acme-fintech': [
    'What triggers circuit breaker error code CB-409 and how fast does failover occur?',
    'What was the root cause and fix for incident INC-2026-041 in EU SEPA clearing?',
    'When does AML-TIER-3 trigger and what are our API v3.4 rate limits?',
    'Summarize enterprise ARR and Net Revenue Retention from our PostgreSQL contracts dump.',
    'What exposure threshold triggers FX hedging rule FX-882?',
  ],
  'vanguard-biolabs': [
    'What is the dosage regimen and biomarker response rate for Compound VB-774?',
    'What caused CAPA-418 during GMP-LOT-2026-19 HPLC testing and what changed?',
    'Under SOP-LAB-309, what temperature excursion triggers a cold-chain alarm?',
    'What is the minimum ctDNA coverage depth and turnaround time for NGS-PIPE-v4?',
    'Which compound in batch 42 has the lowest IC50 and when does US-11842901-B2 expire?',
  ],
  'alpenwerk-gmbh': [
    'Wann wird der Störungscode AW-404 ausgelöst und welches Ersatzteil muss geprüft werden?',
    'Wo werden Kundendaten gemäß DSGVO-Richtlinie verarbeitet und wie lange beträgt die Aufbewahrungsfrist?',
    'Wie hoch ist die Jahresgebühr und Reaktionszeit für Wartungsvertrag WV-2026-01?',
    'Innerhalb welcher Frist wird ein 8D-Report erstellt und wie lange gilt die Gewährleistung?',
  ],
}

export const QueryConsole: React.FC<QueryConsoleProps> = ({ user, onQueryComplete }) => {
  const [query, setQuery] = useState('')
  const [searchMode, setSearchMode] = useState<'hybrid' | 'dense' | 'bm25'>('hybrid')
  const [hybridAlpha, setHybridAlpha] = useState(0.6)
  const [topK, setTopK] = useState(4)
  const [filters, setFilters] = useState<MetadataFilter>({})
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [response, setResponse] = useState<QueryResponse | null>(null)

  const suggestions = SUGGESTED_QUERIES[user.tenant_slug] || [
    'Summarize key policies and metrics across our uploaded documents.',
  ]

  const runQuery = async (qText?: string) => {
    const finalQuery = (qText ?? query).trim()
    if (!finalQuery) return
    if (qText) setQuery(qText)
    setLoading(true)
    setError(null)
    try {
      const cleanFilters: MetadataFilter = {}
      if (filters.source_type) cleanFilters.source_type = filters.source_type
      if (filters.department) cleanFilters.department = filters.department
      if (filters.confidentiality) cleanFilters.confidentiality = filters.confidentiality

      const res = await api.queryRag({
        query: finalQuery,
        search_mode: searchMode,
        hybrid_alpha: hybridAlpha,
        top_k: topK,
        filters: Object.keys(cleanFilters).length > 0 ? cleanFilters : undefined,
      })
      setResponse(res)
      onQueryComplete()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Query failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Query Input + Controls Card */}
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 p-5 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-indigo-400" />
              Context-Aware Hybrid RAG Console
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Strictly scoped to <span className="text-indigo-300 font-medium">{user.tenant_name}</span>{' '}
              with BM25 + Dense Reciprocal Rank Fusion and metadata pre-filtering.
            </p>
          </div>
          <div className="flex items-center gap-1.5 rounded-lg bg-slate-950 p-1 border border-slate-800">
            {(['hybrid', 'dense', 'bm25'] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setSearchMode(m)}
                className={`px-3 py-1 rounded-md text-xs font-medium uppercase tracking-wide transition-colors cursor-pointer ${
                  searchMode === m
                    ? 'bg-indigo-600 text-white'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {m === 'hybrid' ? 'Hybrid (RRF)' : m}
              </button>
            ))}
          </div>
        </div>

        {/* Search Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            runQuery()
          }}
          className="flex gap-2.5"
        >
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask anything across your tenant's PDFs, Notion runbooks, and SQL/CSV dumps..."
              className="w-full pl-10 pr-4 py-3 rounded-xl bg-slate-950 border border-slate-800 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
          </div>
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="px-5 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-semibold transition-colors cursor-pointer shadow-lg shadow-indigo-600/20 shrink-0"
          >
            {loading ? 'Retrieving...' : 'Run RAG Query'}
          </button>
        </form>

        {/* Metadata Filters & Hybrid Alpha */}
        <div className="mt-4 pt-4 border-t border-slate-800/80 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="text-[11px] font-medium text-slate-400 flex items-center gap-1 mb-1">
              <Filter className="w-3 h-3" /> Source Type Filter
            </label>
            <select
              value={filters.source_type || ''}
              onChange={(e) => setFilters({ ...filters, source_type: e.target.value || undefined })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
            >
              <option value="">All Sources (PDF + Notion + DB + Web)</option>
              <option value="pdf">PDF Documents</option>
              <option value="notion">Notion Pages</option>
              <option value="db_dump">Database Dumps (SQL/CSV/JSON)</option>
              <option value="web_url">Web / Docs URLs</option>
            </select>
          </div>

          <div>
            <label className="text-[11px] font-medium text-slate-400 mb-1 block">
              Confidentiality Tier
            </label>
            <select
              value={filters.confidentiality || ''}
              onChange={(e) =>
                setFilters({ ...filters, confidentiality: e.target.value || undefined })
              }
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
            >
              <option value="">All Clearance Levels</option>
              <option value="Public">Public</option>
              <option value="Internal">Internal</option>
              <option value="Confidential">Confidential</option>
              <option value="Restricted">Restricted</option>
            </select>
          </div>

          <div>
            <label className="text-[11px] font-medium text-slate-400 flex items-center justify-between mb-1">
              <span className="flex items-center gap-1">
                <Sliders className="w-3 h-3" /> Hybrid Alpha (Dense Weight)
              </span>
              <span className="font-mono text-indigo-300">{hybridAlpha.toFixed(2)}</span>
            </label>
            <input
              type="range"
              min={0}
              max={1}
              step={0.1}
              disabled={searchMode !== 'hybrid'}
              value={hybridAlpha}
              onChange={(e) => setHybridAlpha(parseFloat(e.target.value))}
              className="w-full accent-indigo-500 disabled:opacity-40"
            />
          </div>

          <div>
            <label className="text-[11px] font-medium text-slate-400 flex items-center justify-between mb-1">
              <span>Top-K Chunks</span>
              <span className="font-mono text-indigo-300">{topK}</span>
            </label>
            <input
              type="range"
              min={1}
              max={10}
              step={1}
              value={topK}
              onChange={(e) => setTopK(parseInt(e.target.value, 10))}
              className="w-full accent-indigo-500"
            />
          </div>
        </div>

        {/* Suggested Enterprise Queries */}
        <div className="mt-4 flex flex-wrap gap-2">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => runQuery(s)}
              className="text-left text-xs px-3 py-1.5 rounded-full bg-slate-950 hover:bg-indigo-950/60 border border-slate-800 hover:border-indigo-500/40 text-slate-300 hover:text-indigo-200 transition-colors cursor-pointer"
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm">
          {error}
        </div>
      )}

      {/* Grounded RAG Answer + Retrieval Inspector */}
      {response && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Answer Panel */}
          <div className="lg:col-span-7 rounded-2xl bg-slate-900/80 border border-slate-800 p-6 flex flex-col justify-between">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-slate-800">
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4 text-emerald-400" />
                  <span className="text-sm font-semibold text-white">Grounded RAG Response</span>
                </div>
                <div className="flex items-center gap-3 text-[11px] text-slate-400 font-mono">
                  <span className="flex items-center gap-1 text-emerald-400">
                    <Clock className="w-3 h-3" /> {response.latency_ms}ms total
                  </span>
                  <span>retrieval: {response.retrieval_latency_ms}ms</span>
                </div>
              </div>

              {response.fallback_warning && (
                <div className="mt-4 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs">
                  <strong>Provider Notice:</strong> {response.fallback_warning}
                </div>
              )}

              <div className="mt-5 text-sm text-slate-200 leading-relaxed">
                <MarkdownAnswer content={response.answer} citations={response.citations} />
              </div>

              {response.evaluation && (
                <FaithfulnessBadge report={response.evaluation} variant="detailed" />
              )}
            </div>

            <div className="mt-6 pt-4 border-t border-slate-800 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
              <span>
                Vector Engine: <strong className="text-indigo-300">{response.provider}</strong>
              </span>
              <span>
                Generator: <strong className="text-slate-200">{response.llm_model}</strong>
              </span>
              <span>
                Tenant Scope: <code className="text-emerald-300">{response.tenant_id}</code>
              </span>
            </div>
          </div>

          {/* Citation & Hybrid Score Inspector */}
          <div className="lg:col-span-5 space-y-3">
            <div className="flex items-center justify-between px-1">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Retrieved Chunks &amp; RRF Score Breakdown ({response.citations.length})
              </h3>
            </div>

            {response.citations.length === 0 ? (
              <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 text-xs text-slate-400">
                No chunks matched the active metadata filters.
              </div>
            ) : (
              response.citations.map((cite) => (
                <div
                  key={cite.chunk_id}
                  className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 hover:border-indigo-500/40 transition-colors"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="w-6 h-6 rounded-md bg-indigo-500/20 border border-indigo-500/40 text-indigo-300 text-xs font-bold flex items-center justify-center shrink-0">
                        {cite.citation_id}
                      </span>
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-white truncate">
                          {cite.document_title}
                        </div>
                        <div className="flex items-center gap-2 text-[11px] text-slate-400 mt-0.5">
                          <span className="inline-flex items-center gap-1 uppercase text-indigo-300">
                            {cite.source_type === 'pdf' ? (
                              <FileText className="w-3 h-3" />
                            ) : cite.source_type === 'notion' ? (
                              <BookOpen className="w-3 h-3" />
                            ) : (
                              <Database className="w-3 h-3" />
                            )}
                            {cite.source_type}
                          </span>
                          <span>•</span>
                          <span>{cite.department}</span>
                          <span>•</span>
                          <span className="text-amber-300">{cite.confidentiality}</span>
                        </div>
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[11px] font-mono shrink-0">
                      RRF {cite.rrf_score.toFixed(3)}
                    </span>
                  </div>

                  <p className="mt-3 text-xs text-slate-300 leading-relaxed line-clamp-4 bg-slate-950/70 p-2.5 rounded-lg border border-slate-800/80">
                    {cite.content}
                  </p>

                  <div className="mt-2.5 flex items-center justify-between text-[11px] font-mono text-slate-400">
                    <span>
                      BM25: <strong className="text-sky-300">{cite.bm25_score.toFixed(3)}</strong>
                      {cite.bm25_rank ? ` (#${cite.bm25_rank})` : ''}
                    </span>
                    <span>
                      Dense: <strong className="text-purple-300">{cite.dense_score.toFixed(3)}</strong>
                      {cite.dense_rank ? ` (#${cite.dense_rank})` : ''}
                    </span>
                    <span>Chunk #{cite.chunk_index}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  )
}

