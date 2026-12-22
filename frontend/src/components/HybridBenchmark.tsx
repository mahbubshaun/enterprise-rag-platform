import React, { useState } from 'react'
import { GitCompare, Search, Zap } from 'lucide-react'
import { api } from '../api'
import type { CompareSearchResponse, RetrievedChunk } from '../types'

const ResultColumn: React.FC<{
  title: string
  subtitle: string
  accent: string
  items: RetrievedChunk[]
  metricKey: 'bm25_score' | 'dense_score' | 'rrf_score'
}> = ({ title, subtitle, accent, items, metricKey }) => (
  <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-4 flex flex-col">
    <div className="pb-3 mb-3 border-b border-slate-800">
      <div className={`text-sm font-semibold ${accent}`}>{title}</div>
      <div className="text-[11px] text-slate-400 mt-0.5">{subtitle}</div>
    </div>
    <div className="space-y-3 flex-1">
      {items.length === 0 ? (
        <div className="text-xs text-slate-500">No matches</div>
      ) : (
        items.map((item, idx) => (
          <div key={item.chunk_id} className="p-3 rounded-lg bg-slate-900 border border-slate-800">
            <div className="flex items-center justify-between gap-2 mb-1.5">
              <span className="text-[11px] font-semibold text-white truncate">
                #{idx + 1} {item.document_title}
              </span>
              <span className="font-mono text-[11px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-200 shrink-0">
                {item[metricKey].toFixed(3)}
              </span>
            </div>
            <p className="text-[11px] text-slate-400 line-clamp-3 leading-relaxed">{item.content}</p>
          </div>
        ))
      )}
    </div>
  </div>
)

export const HybridBenchmark: React.FC = () => {
  const [query, setQuery] = useState('CB-409 failover SLA latency and AES-256 encryption')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<CompareSearchResponse | null>(null)

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    setLoading(true)
    try {
      const res = await api.compareSearch({ query, hybrid_alpha: 0.6, top_k: 3 })
      setResult(res)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 p-6">
        <div className="flex items-center justify-between flex-wrap gap-3 mb-4">
          <div>
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <GitCompare className="w-5 h-5 text-emerald-400" />
              Hybrid Retrieval Diagnostic (BM25 vs. Dense vs. RRF)
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Demonstrates how Reciprocal Rank Fusion combines exact lexical codes (e.g. CB-409, VB-774)
              with semantic vector similarity for enterprise-grade retrieval precision.
            </p>
          </div>
          {result && (
            <span className="px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-mono flex items-center gap-1">
              <Zap className="w-3.5 h-3.5" /> {result.latency_ms}ms (3 engines)
            </span>
          )}
        </div>

        <form onSubmit={handleCompare} className="flex gap-2.5">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-sm text-white focus:outline-none focus:border-emerald-500"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-sm font-semibold cursor-pointer"
          >
            {loading ? 'Benchmarking...' : 'Compare Engines'}
          </button>
        </form>
      </div>

      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <ResultColumn
            title="BM25 Lexical Only"
            subtitle="Exact keyword, SKU, error code & identifier recall"
            accent="text-sky-400"
            items={result.bm25_top}
            metricKey="bm25_score"
          />
          <ResultColumn
            title="Dense Vector Only"
            subtitle="Semantic cosine similarity across embedded concepts"
            accent="text-purple-400"
            items={result.dense_top}
            metricKey="dense_score"
          />
          <ResultColumn
            title="Hybrid (BM25 + Dense RRF)"
            subtitle="Weighted Reciprocal Rank Fusion (α = 0.60)"
            accent="text-emerald-400"
            items={result.hybrid_top}
            metricKey="rrf_score"
          />
        </div>
      )}
    </div>
  )
}

