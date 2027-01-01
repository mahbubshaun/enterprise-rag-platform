import React, { useCallback, useEffect, useState } from 'react'
import {
  Award,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Download,
  FlaskConical,
  GitCompare,
  History,
  Play,
  Plus,
  Sliders,
  Trash2,
  Upload,
  XCircle,
} from 'lucide-react'
import { api } from '../api'
import type {
  EvalModeComparisonResponse,
  EvalRunDetail,
  EvalRunSummary,
  EvalTestCase,
  UserProfile,
} from '../types'
import { FaithfulnessBadge } from './FaithfulnessBadge'

interface EvalSuiteProps {
  user: UserProfile
  onActivity: () => void
}

const pct = (v: number) => `${Math.round(v * 100)}%`

export const EvalSuite: React.FC<EvalSuiteProps> = ({ user, onActivity }) => {
  const [cases, setCases] = useState<EvalTestCase[]>([])
  const [runs, setRuns] = useState<EvalRunSummary[]>([])
  const [activeRun, setActiveRun] = useState<EvalRunDetail | null>(null)
  const [comparison, setComparison] = useState<EvalModeComparisonResponse | null>(null)

  const [searchMode, setSearchMode] = useState<'hybrid' | 'dense' | 'bm25'>('hybrid')
  const [hybridAlpha, setHybridAlpha] = useState(0.6)
  const [topK, setTopK] = useState(4)
  const [running, setRunning] = useState(false)
  const [comparing, setComparing] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Expanded per-case breakdown rows
  const [expandedCaseIds, setExpandedCaseIds] = useState<Record<string, boolean>>({})

  // Add Golden QA Test Case form
  const [showAddForm, setShowAddForm] = useState(false)
  const [showBulkForm, setShowBulkForm] = useState(false)
  const [newQuestion, setNewQuestion] = useState('')
  const [newExpectedAnswer, setNewExpectedAnswer] = useState('')
  const [newKeywords, setNewKeywords] = useState('')
  const [newSourceType, setNewSourceType] = useState<'' | 'pdf' | 'notion' | 'db_dump' | 'web_url'>('')
  const [newDocTitle, setNewDocTitle] = useState('')
  const [bulkJson, setBulkJson] = useState(
    JSON.stringify(
      [
        {
          question: 'What is the encryption standard for data at rest?',
          expected_answer: 'Data at rest uses AES-256-GCM with 90-day KMS key rotation.',
          expected_keywords: ['AES-256-GCM', '90 days'],
          expected_source_type: 'pdf',
        },
      ],
      null,
      2
    )
  )

  const loadData = useCallback(async () => {
    try {
      const [caseList, runList] = await Promise.all([api.listEvalCases(), api.listEvalRuns(15)])
      setCases(caseList)
      setRuns(runList)
      if (runList.length > 0 && !activeRun) {
        const detail = await api.getEvalRunDetail(runList[0].id)
        setActiveRun(detail)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load evaluation suite')
    }
  }, [activeRun])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleRunSuite = async () => {
    if (cases.length === 0) return
    setRunning(true)
    setError(null)
    try {
      const detail = await api.runEvalSuite({
        search_mode: searchMode,
        hybrid_alpha: hybridAlpha,
        top_k: topK,
      })
      setActiveRun(detail)
      const updatedRuns = await api.listEvalRuns(15)
      setRuns(updatedRuns)
      onActivity()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Evaluation run failed')
    } finally {
      setRunning(false)
    }
  }

  const handleCompareAllModes = async () => {
    if (cases.length === 0) return
    setComparing(true)
    setError(null)
    try {
      const res = await api.compareEvalModes({
        hybrid_alpha: hybridAlpha,
        top_k: topK,
      })
      setComparison(res)
      const hybridRow = res.modes.find((m) => m.search_mode === 'hybrid') || res.modes[0]
      if (hybridRow) {
        const detail = await api.getEvalRunDetail(hybridRow.run_id)
        setActiveRun(detail)
      }
      const updatedRuns = await api.listEvalRuns(15)
      setRuns(updatedRuns)
      onActivity()
    } catch (err) {
      setError(err instanceof Error ? err.message : '3-mode benchmark failed')
    } finally {
      setComparing(false)
    }
  }

  const handleInspectRun = async (runId: string) => {
    setError(null)
    try {
      const detail = await api.getEvalRunDetail(runId)
      setActiveRun(detail)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load run details')
    }
  }

  const handleAddCase = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newQuestion.trim() || !newExpectedAnswer.trim()) return
    setError(null)
    try {
      const created = await api.createEvalCase({
        question: newQuestion.trim(),
        expected_answer: newExpectedAnswer.trim(),
        expected_keywords: newKeywords
          .split(',')
          .map((k) => k.trim())
          .filter(Boolean),
        expected_source_type: newSourceType || undefined,
        expected_document_title: newDocTitle.trim() || undefined,
      })
      setCases((prev) => [...prev, created])
      setNewQuestion('')
      setNewExpectedAnswer('')
      setNewKeywords('')
      setNewSourceType('')
      setNewDocTitle('')
      setShowAddForm(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create test case')
    }
  }

  const handleBulkImport = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      const parsed = JSON.parse(bulkJson)
      if (!Array.isArray(parsed) || parsed.length === 0) {
        throw new Error('JSON must be a non-empty array of test cases.')
      }
      const created = await api.bulkImportEvalCases(parsed)
      setCases((prev) => [...prev, ...created])
      setShowBulkForm(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Invalid JSON bulk import payload')
    }
  }

  const handleDeleteCase = async (caseId: string) => {
    try {
      await api.deleteEvalCase(caseId)
      setCases((prev) => prev.filter((c) => c.id !== caseId))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete test case')
    }
  }

  const toggleCaseExpand = (id: string) => {
    setExpandedCaseIds((prev) => ({ ...prev, [id]: !prev[id] }))
  }

  return (
    <div className="space-y-6">
      {/* Header & Run Controls */}
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 p-6 shadow-xl space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <FlaskConical className="w-5 h-5 text-emerald-400" />
              Automated RAG Evaluation Suite &amp; Faithfulness Benchmark
            </h2>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl">
              Run tenant-isolated Golden QA regression suites against{' '}
              <span className="text-indigo-300 font-medium">{user.tenant_name}</span> to measure
              claim-level <strong className="text-slate-200">Faithfulness</strong>,{' '}
              <strong className="text-slate-200">Citation Coverage</strong>,{' '}
              <strong className="text-slate-200">Context Recall@K</strong>, and{' '}
              <strong className="text-slate-200">Keyword Accuracy</strong> across retrieval modes.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleRunSuite}
              disabled={running || comparing || cases.length === 0}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-semibold transition-colors cursor-pointer shadow-lg shadow-indigo-600/20"
            >
              <Play className="w-3.5 h-3.5" />
              {running ? 'Running Eval...' : `Run ${searchMode.toUpperCase()} Eval (${cases.length})`}
            </button>
            <button
              type="button"
              onClick={handleCompareAllModes}
              disabled={running || comparing || cases.length === 0}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold transition-colors cursor-pointer shadow-lg shadow-emerald-600/20"
            >
              <GitCompare className="w-3.5 h-3.5" />
              {comparing ? 'Benchmarking 3 Modes...' : 'Benchmark BM25 vs Dense vs Hybrid'}
            </button>
          </div>
        </div>

        {/* Mode + Hyperparameter Controls */}
        <div className="pt-4 border-t border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="text-[11px] font-medium text-slate-400 block mb-1.5">
              Target Retrieval Mode
            </label>
            <div className="flex items-center gap-1 rounded-lg bg-slate-950 p-1 border border-slate-800">
              {(['hybrid', 'dense', 'bm25'] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setSearchMode(m)}
                  className={`flex-1 px-2.5 py-1.5 rounded-md text-xs font-medium uppercase tracking-wide transition-colors cursor-pointer ${
                    searchMode === m
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {m === 'hybrid' ? 'Hybrid RRF' : m}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="text-[11px] font-medium text-slate-400 flex items-center justify-between mb-1.5">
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
              value={hybridAlpha}
              onChange={(e) => setHybridAlpha(parseFloat(e.target.value))}
              className="w-full accent-indigo-500"
            />
          </div>

          <div>
            <label className="text-[11px] font-medium text-slate-400 flex items-center justify-between mb-1.5">
              <span>Top-K Retrieved Chunks</span>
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
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
          {error}
        </div>
      )}

      {/* 3-Mode Comparison Matrix */}
      {comparison && (
        <div className="rounded-2xl bg-slate-900/80 border border-emerald-500/30 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Award className="w-4 h-4 text-emerald-400" />
                3-Engine Retrieval Benchmark ({comparison.total_cases} Golden QA Cases)
              </h3>
              <p className="text-[11px] text-slate-400 mt-0.5">
                Controlled side-by-side comparison at α={comparison.hybrid_alpha.toFixed(2)}, Top-K=
                {comparison.top_k}
              </p>
            </div>
            <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-semibold uppercase">
              Winner: {comparison.winner_mode}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {comparison.modes.map((m) => {
              const isWinner = m.search_mode === comparison.winner_mode
              return (
                <div
                  key={m.search_mode}
                  onClick={() => handleInspectRun(m.run_id)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer ${
                    isWinner
                      ? 'bg-emerald-950/25 border-emerald-500/50 shadow-lg shadow-emerald-950/30'
                      : 'bg-slate-950/70 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-bold uppercase tracking-wider text-white">
                      {m.search_mode === 'hybrid' ? 'Hybrid (RRF)' : m.search_mode}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-mono font-semibold ${
                        isWinner
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : 'bg-slate-800 text-slate-300'
                      }`}
                    >
                      {m.passed_cases}/{m.total_cases} Passed ({pct(m.pass_rate)})
                    </span>
                  </div>

                  <div className="space-y-2 text-[11px]">
                    {[
                      { label: 'Faithfulness', val: m.avg_faithfulness, bar: 'bg-emerald-500' },
                      { label: 'Context Recall@K', val: m.avg_context_recall, bar: 'bg-indigo-500' },
                      { label: 'Keyword Accuracy', val: m.avg_keyword_recall, bar: 'bg-sky-500' },
                      { label: 'Citation Coverage', val: m.avg_citation_coverage, bar: 'bg-purple-500' },
                    ].map((row) => (
                      <div key={row.label}>
                        <div className="flex justify-between text-slate-400 mb-0.5">
                          <span>{row.label}</span>
                          <span className="font-mono text-slate-200">{pct(row.val)}</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                          <div
                            className={`h-full rounded-full ${row.bar}`}
                            style={{ width: `${Math.max(4, Math.round(row.val * 100))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="mt-3 pt-2.5 border-t border-slate-800 flex items-center justify-between text-[10px] font-mono text-slate-400">
                    <span>Avg Latency: {m.avg_latency_ms}ms</span>
                    <span className="text-indigo-300">Click to inspect →</span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Active Run Telemetry & Per-Case Breakdown */}
      {activeRun && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              {
                label: 'Pass Rate',
                value: `${pct(activeRun.pass_rate)}`,
                sub: `${activeRun.passed_cases}/${activeRun.total_cases} cases`,
                accent: activeRun.pass_rate >= 0.75 ? 'text-emerald-400' : 'text-amber-300',
              },
              {
                label: 'Avg Faithfulness',
                value: pct(activeRun.avg_faithfulness),
                sub: 'Claim entailment',
                accent: 'text-emerald-400',
              },
              {
                label: 'Citation Coverage',
                value: pct(activeRun.avg_citation_coverage),
                sub: 'Inline [n] markers',
                accent: 'text-indigo-400',
              },
              {
                label: 'Context Recall@K',
                value: pct(activeRun.avg_context_recall),
                sub: `Top-${activeRun.top_k} retrieval`,
                accent: 'text-sky-400',
              },
              {
                label: 'Keyword Recall',
                value: pct(activeRun.avg_keyword_recall),
                sub: 'Exact facts & codes',
                accent: 'text-purple-400',
              },
              {
                label: 'Avg Latency',
                value: `${activeRun.avg_latency_ms}ms`,
                sub: activeRun.search_mode.toUpperCase(),
                accent: 'text-slate-200',
              },
            ].map((card) => (
              <div
                key={card.label}
                className="p-4 rounded-xl bg-slate-900/80 border border-slate-800"
              >
                <div className="text-[11px] text-slate-400">{card.label}</div>
                <div className={`text-xl font-bold font-mono mt-1 ${card.accent}`}>
                  {card.value}
                </div>
                <div className="text-[10px] text-slate-500 mt-0.5">{card.sub}</div>
              </div>
            ))}
          </div>

          <div className="rounded-2xl bg-slate-900/80 border border-slate-800 overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-white">{activeRun.name}</h3>
                <p className="text-[11px] text-slate-400">
                  Run ID: <code className="text-indigo-300">{activeRun.id}</code> • Mode:{' '}
                  <strong className="uppercase text-slate-200">{activeRun.search_mode}</strong> •{' '}
                  {new Date(activeRun.created_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => api.exportEvalRun(activeRun.id, 'csv').catch((err) => setError(err.message))}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-[11px] font-medium cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5 text-emerald-400" /> Export CSV
                </button>
                <button
                  type="button"
                  onClick={() => api.exportEvalRun(activeRun.id, 'markdown').catch((err) => setError(err.message))}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-[11px] font-medium cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5 text-indigo-400" /> Export Report (.md)
                </button>
              </div>
            </div>

            <div className="divide-y divide-slate-800/80">
              {activeRun.results.map((res) => {
                const isOpen = !!expandedCaseIds[res.case_id]
                return (
                  <div key={res.case_id} className="p-4 hover:bg-slate-950/40 transition-colors">
                    <div
                      onClick={() => toggleCaseExpand(res.case_id)}
                      className="flex flex-wrap items-center justify-between gap-3 cursor-pointer"
                    >
                      <div className="flex items-start gap-2.5 min-w-0 flex-1">
                        {res.passed ? (
                          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                        ) : (
                          <XCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                        )}
                        <div className="min-w-0">
                          <div className="text-xs font-semibold text-white">{res.question}</div>
                          <div className="flex flex-wrap items-center gap-2 mt-1.5">
                            {res.matched_keywords.map((kw) => (
                              <span
                                key={kw}
                                className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[10px] font-mono"
                              >
                                ✓ {kw}
                              </span>
                            ))}
                            {res.missing_keywords.map((kw) => (
                              <span
                                key={kw}
                                className="px-2 py-0.5 rounded bg-rose-500/15 border border-rose-500/30 text-rose-300 text-[10px] font-mono"
                              >
                                ✗ {kw}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-3 text-[11px] font-mono shrink-0">
                        <span className="text-emerald-300">
                          Faith: {pct(res.evaluation.faithfulness_score)}
                        </span>
                        <span className="text-sky-300">CtxRec: {pct(res.context_recall)}</span>
                        <span className="text-slate-400 flex items-center gap-1">
                          <Clock className="w-3 h-3" /> {res.latency_ms}ms
                        </span>
                        {isOpen ? (
                          <ChevronUp className="w-4 h-4 text-slate-400" />
                        ) : (
                          <ChevronDown className="w-4 h-4 text-slate-400" />
                        )}
                      </div>
                    </div>

                    {isOpen && (
                      <div className="mt-4 pt-4 border-t border-slate-800 space-y-4">
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                          <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800">
                            <div className="text-[10px] font-semibold uppercase tracking-wider text-indigo-300 mb-1.5">
                              Generated RAG Answer
                            </div>
                            <p className="text-xs text-slate-200 whitespace-pre-line leading-relaxed">
                              {res.generated_answer}
                            </p>
                          </div>
                          <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800">
                            <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-300 mb-1.5">
                              Golden Expected Answer (Sim: {pct(res.expected_answer_similarity)})
                            </div>
                            <p className="text-xs text-slate-300 leading-relaxed">
                              {res.expected_answer}
                            </p>
                            {res.citations.length > 0 && (
                              <div className="mt-3 pt-2.5 border-t border-slate-800">
                                <div className="text-[10px] uppercase tracking-wider text-slate-400 mb-1">
                                  Top Retrieved Sources
                                </div>
                                <div className="space-y-1">
                                  {res.citations.slice(0, 3).map((c) => (
                                    <div
                                      key={c.chunk_id}
                                      className="flex items-center justify-between text-[11px] text-slate-300"
                                    >
                                      <span className="truncate">
                                        [{c.citation_id}] {c.document_title}
                                      </span>
                                      <span className="font-mono text-emerald-300 shrink-0 ml-2">
                                        RRF {c.rrf_score.toFixed(3)}
                                      </span>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        </div>

                        <FaithfulnessBadge report={res.evaluation} variant="detailed" />
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      )}

      {/* Bottom Grid: Golden QA Test Cases + Run History */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Golden QA Dataset Manager */}
        <div className="lg:col-span-8 rounded-2xl bg-slate-900/80 border border-slate-800 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Golden QA Evaluation Dataset ({cases.length} cases)
              </h3>
              <p className="text-[11px] text-slate-400">
                Ground-truth questions, expected facts/codes, and source expectations for regression testing.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setShowBulkForm((v) => !v)
                  setShowAddForm(false)
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium cursor-pointer"
              >
                <Upload className="w-3.5 h-3.5" /> Bulk JSON
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowAddForm((v) => !v)
                  setShowBulkForm(false)
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" /> Add Test Case
              </button>
            </div>
          </div>

          {showAddForm && (
            <form
              onSubmit={handleAddCase}
              className="p-4 rounded-xl bg-slate-950 border border-indigo-500/30 space-y-3"
            >
              <div>
                <label className="text-[11px] text-slate-400 block mb-1">Question</label>
                <input
                  type="text"
                  required
                  value={newQuestion}
                  onChange={(e) => setNewQuestion(e.target.value)}
                  placeholder="e.g. What is the P99 authorization latency for Acme's settlement gateway?"
                  className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-indigo-500"
                />
              </div>
              <div>
                <label className="text-[11px] text-slate-400 block mb-1">Expected Ground-Truth Answer</label>
                <textarea
                  required
                  rows={2}
                  value={newExpectedAnswer}
                  onChange={(e) => setNewExpectedAnswer(e.target.value)}
                  placeholder="Expected factual answer..."
                  className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-indigo-500"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">
                    Expected Keywords / Codes (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={newKeywords}
                    onChange={(e) => setNewKeywords(e.target.value)}
                    placeholder="42ms, 99.995%, CB-409"
                    className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">Expected Source Type</label>
                  <select
                    value={newSourceType}
                    onChange={(e) =>
                      setNewSourceType(e.target.value as '' | 'pdf' | 'notion' | 'db_dump' | 'web_url')
                    }
                    className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-indigo-500"
                  >
                    <option value="">Any Source</option>
                    <option value="pdf">PDF</option>
                    <option value="notion">Notion</option>
                    <option value="db_dump">DB Dump</option>
                    <option value="web_url">Web URL</option>
                  </select>
                </div>
                <div>
                  <label className="text-[11px] text-slate-400 block mb-1">
                    Expected Document Title (optional)
                  </label>
                  <input
                    type="text"
                    value={newDocTitle}
                    onChange={(e) => setNewDocTitle(e.target.value)}
                    placeholder="SOC2 Type II"
                    className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddForm(false)}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-300 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white cursor-pointer"
                >
                  Save Test Case
                </button>
              </div>
            </form>
          )}

          {showBulkForm && (
            <form
              onSubmit={handleBulkImport}
              className="p-4 rounded-xl bg-slate-950 border border-indigo-500/30 space-y-3"
            >
              <label className="text-[11px] text-slate-400 block">
                Paste JSON Array of Golden QA Cases
              </label>
              <textarea
                rows={6}
                value={bulkJson}
                onChange={(e) => setBulkJson(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 font-mono text-[11px] text-slate-200 focus:outline-none focus:border-indigo-500"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowBulkForm(false)}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-300 cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white cursor-pointer"
                >
                  Import Cases
                </button>
              </div>
            </form>
          )}

          <div className="space-y-2.5">
            {cases.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-500 rounded-xl bg-slate-950/60 border border-slate-800">
                No evaluation test cases yet. Add a Golden QA pair above to begin benchmarking.
              </div>
            ) : (
              cases.map((tc) => (
                <div
                  key={tc.id}
                  className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 flex items-start justify-between gap-3"
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="text-xs font-semibold text-white">{tc.question}</div>
                    <p className="text-[11px] text-slate-400 leading-relaxed">
                      {tc.expected_answer}
                    </p>
                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      {tc.expected_source_type && (
                        <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 text-[10px] uppercase font-mono">
                          {tc.expected_source_type}
                        </span>
                      )}
                      {tc.expected_keywords.map((kw) => (
                        <span
                          key={kw}
                          className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px] font-mono"
                        >
                          {kw}
                        </span>
                      ))}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteCase(tc.id)}
                    className="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 transition-colors cursor-pointer shrink-0"
                    title="Delete test case"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Regression Run History */}
        <div className="lg:col-span-4 rounded-2xl bg-slate-900/80 border border-slate-800 p-5 space-y-3">
          <div className="flex items-center gap-2">
            <History className="w-4 h-4 text-indigo-400" />
            <h3 className="text-sm font-semibold text-white">Regression Run History</h3>
          </div>

          {runs.length === 0 ? (
            <div className="p-5 text-center text-xs text-slate-500 rounded-xl bg-slate-950/60 border border-slate-800">
              No evaluation runs yet. Click <strong>Run Eval</strong> above to record your first
              baseline.
            </div>
          ) : (
            <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
              {runs.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => handleInspectRun(r.id)}
                  className={`w-full text-left p-3 rounded-xl border transition-all cursor-pointer ${
                    activeRun?.id === r.id
                      ? 'bg-indigo-600/15 border-indigo-500/50'
                      : 'bg-slate-950/70 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-white truncate">{r.name}</span>
                    <span
                      className={`text-[10px] font-mono px-1.5 py-0.5 rounded shrink-0 ${
                        r.pass_rate >= 0.75
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : 'bg-amber-500/20 text-amber-300'
                      }`}
                    >
                      {pct(r.pass_rate)}
                    </span>
                  </div>
                  <div className="mt-1.5 flex items-center justify-between text-[10px] font-mono text-slate-400">
                    <span>Faith {pct(r.avg_faithfulness)}</span>
                    <span>CtxRec {pct(r.avg_context_recall)}</span>
                    <span>{r.avg_latency_ms}ms</span>
                  </div>
                  <div className="mt-1 text-[10px] text-slate-500">
                    {new Date(r.created_at).toLocaleString()}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

