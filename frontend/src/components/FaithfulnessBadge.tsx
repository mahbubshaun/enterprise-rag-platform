import React, { useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import type { FaithfulnessReport } from '../types'

interface FaithfulnessBadgeProps {
  report: FaithfulnessReport
  variant?: 'compact' | 'detailed'
}

const pct = (val: number) => `${Math.round(val * 100)}%`

const RISK_STYLES = {
  low: {
    pill: 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300',
    label: 'Low Hallucination Risk',
    shortLabel: 'Grounded',
  },
  medium: {
    pill: 'bg-amber-500/15 border-amber-500/30 text-amber-300',
    label: 'Medium Hallucination Risk',
    shortLabel: 'Partial',
  },
  high: {
    pill: 'bg-rose-500/15 border-rose-500/30 text-rose-300',
    label: 'High Hallucination Risk',
    shortLabel: 'Unverified',
  },
}

const MetricBar: React.FC<{ label: string; value: number; color: string }> = ({
  label,
  value,
  color,
}) => (
  <div className="space-y-1">
    <div className="flex items-center justify-between text-[11px]">
      <span className="text-slate-400">{label}</span>
      <span className="font-mono font-semibold text-slate-200">{pct(value)}</span>
    </div>
    <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
      <div
        className={`h-full rounded-full ${color}`}
        style={{ width: `${Math.max(4, Math.round(value * 100))}%` }}
      />
    </div>
  </div>
)

export const FaithfulnessBadge: React.FC<FaithfulnessBadgeProps> = ({
  report,
  variant = 'detailed',
}) => {
  const [expanded, setExpanded] = useState(false)
  const style = RISK_STYLES[report.hallucination_risk]

  if (variant === 'compact') {
    return (
      <div className="space-y-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-medium transition-colors cursor-pointer ${style.pill}`}
            title="Inspect RAG faithfulness and claim verification"
          >
            {report.hallucination_risk === 'low' ? (
              <ShieldCheck className="w-3 h-3" />
            ) : (
              <ShieldAlert className="w-3 h-3" />
            )}
            <span>Faithfulness {pct(report.faithfulness_score)}</span>
            <span className="opacity-70">•</span>
            <span>
              {report.supported_claims}/{report.total_claims} claims
            </span>
            {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>
        </div>

        {expanded && (
          <div className="p-3.5 rounded-xl bg-slate-900/95 border border-slate-800 space-y-3 text-xs">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <MetricBar label="Faithfulness" value={report.faithfulness_score} color="bg-emerald-500" />
              <MetricBar label="Citations" value={report.citation_coverage} color="bg-indigo-500" />
              <MetricBar label="Relevance" value={report.answer_relevance} color="bg-sky-500" />
              <MetricBar label="Ctx Precision" value={report.context_precision} color="bg-purple-500" />
            </div>

            {report.warnings.length > 0 && (
              <div className="space-y-1">
                {report.warnings.map((w, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-1.5 text-[11px] text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded-lg px-2.5 py-1.5"
                  >
                    <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>{w}</span>
                  </div>
                ))}
              </div>
            )}

            {report.claims.length > 0 && (
              <div className="space-y-1.5">
                <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Claim-Level Grounding Audit
                </div>
                {report.claims.map((claim, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-2 p-2 rounded-lg bg-slate-950/80 border border-slate-800/80"
                  >
                    {claim.status === 'supported' ? (
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                    ) : claim.status === 'partial' ? (
                      <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0 mt-0.5" />
                    )}
                    <div className="min-w-0 flex-1">
                      <p className="text-[11px] text-slate-300 leading-relaxed">{claim.text}</p>
                      <div className="flex flex-wrap items-center gap-2 mt-1 text-[10px] font-mono text-slate-400">
                        <span>Support: {pct(claim.support_score)}</span>
                        {claim.cited_ids.length > 0 && (
                          <span className="text-indigo-300">
                            Cited: {claim.cited_ids.map((c) => `[${c}]`).join(', ')}
                          </span>
                        )}
                        {claim.unverified_literals.length > 0 && (
                          <span className="text-rose-300">
                            Unverified: {claim.unverified_literals.join(', ')}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="mt-5 rounded-xl bg-slate-950/80 border border-slate-800 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-semibold ${style.pill}`}
          >
            {report.hallucination_risk === 'low' ? (
              <ShieldCheck className="w-3.5 h-3.5" />
            ) : (
              <ShieldAlert className="w-3.5 h-3.5" />
            )}
            {style.label}
          </span>
          <span className="text-xs font-mono text-slate-400">
            Overall: <strong className="text-white">{pct(report.overall_score)}</strong>
          </span>
        </div>

        {report.claims.length > 0 && (
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="inline-flex items-center gap-1 text-[11px] font-medium text-indigo-300 hover:text-indigo-200 cursor-pointer"
          >
            Claim Verifier ({report.supported_claims}/{report.total_claims} verified)
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        )}
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <MetricBar label="Faithfulness" value={report.faithfulness_score} color="bg-emerald-500" />
        <MetricBar label="Citation Coverage" value={report.citation_coverage} color="bg-indigo-500" />
        <MetricBar label="Answer Relevance" value={report.answer_relevance} color="bg-sky-500" />
        <MetricBar label="Context Precision" value={report.context_precision} color="bg-purple-500" />
      </div>

      {report.warnings.length > 0 && (
        <div className="space-y-1.5 pt-1">
          {report.warnings.map((w, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2 text-xs text-amber-300 bg-amber-500/10 border border-amber-500/25 rounded-lg px-3 py-2"
            >
              <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}

      {expanded && report.claims.length > 0 && (
        <div className="pt-2 border-t border-slate-800 space-y-2">
          {report.claims.map((claim, idx) => (
            <div
              key={idx}
              className="flex items-start gap-2.5 p-2.5 rounded-lg bg-slate-900/80 border border-slate-800"
            >
              {claim.status === 'supported' ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              ) : claim.status === 'partial' ? (
                <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              ) : (
                <XCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              )}
              <div className="min-w-0 flex-1">
                <p className="text-xs text-slate-200 leading-relaxed">{claim.text}</p>
                <div className="flex flex-wrap items-center gap-3 mt-1 text-[11px] font-mono text-slate-400">
                  <span>
                    Entailment: <strong className="text-slate-200">{pct(claim.support_score)}</strong>
                  </span>
                  <span>
                    Status:{' '}
                    <strong
                      className={
                        claim.status === 'supported'
                          ? 'text-emerald-300'
                          : claim.status === 'partial'
                          ? 'text-amber-300'
                          : 'text-rose-300'
                      }
                    >
                      {claim.status.toUpperCase()}
                    </strong>
                  </span>
                  {claim.cited_ids.length > 0 && (
                    <span className="text-indigo-300">
                      Sources: {claim.cited_ids.map((c) => `[${c}]`).join(', ')}
                    </span>
                  )}
                  {claim.unverified_literals.length > 0 && (
                    <span className="text-rose-300">
                      Unverified literals: {claim.unverified_literals.join(', ')}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

