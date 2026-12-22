import React from 'react'
import { Activity, Database, FileText, Lock, ShieldCheck, Cpu } from 'lucide-react'
import type { AnalyticsOverview, AuditLogItem } from '../types'

interface SecurityTelemetryProps {
  overview: AnalyticsOverview | null
  auditLogs: AuditLogItem[]
}

export const SecurityTelemetry: React.FC<SecurityTelemetryProps> = ({ overview, auditLogs }) => {
  if (!overview) {
    return <div className="text-sm text-slate-400">Loading security telemetry...</div>
  }

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Indexed Documents</span>
            <FileText className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2">{overview.total_documents}</div>
          <div className="text-[11px] text-slate-500 mt-1">{overview.total_chunks} vector chunks</div>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Audited RAG Queries</span>
            <Activity className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2">{overview.total_queries}</div>
          <div className="text-[11px] text-emerald-400 mt-1">
            Avg latency: {overview.avg_latency_ms}ms
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Vector Provider</span>
            <Database className="w-4 h-4 text-sky-400" />
          </div>
          <div className="text-base font-bold text-white mt-2 font-mono truncate">
            {overview.vector_provider}
          </div>
          <div className="text-[11px] text-slate-400 mt-1 font-mono truncate">
            NS: {overview.vector_namespace}
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Embedding / LLM</span>
            <Cpu className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-xs font-semibold text-white mt-2 font-mono truncate">
            {overview.embedding_model}
          </div>
          <div className="text-[11px] text-slate-400 mt-1 font-mono truncate">
            {overview.llm_model}
          </div>
        </div>
      </div>

      {/* Zero-Trust Isolation Guarantee Banner */}
      <div className="p-5 rounded-2xl bg-gradient-to-r from-emerald-950/50 via-slate-900 to-indigo-950/50 border border-emerald-500/30 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <ShieldCheck className="w-6 h-6 text-emerald-400 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-semibold text-white">
              Tenant Namespace Isolation Active — {overview.tenant_name}
            </h3>
            <p className="text-xs text-slate-300 mt-1 max-w-2xl">
              All BM25 lexical scans, dense vector similarity queries, and document mutations are
              cryptographically bound to JWT claim <code className="text-emerald-300">{overview.tenant_id}</code>{' '}
              and vector namespace <code className="text-indigo-300">{overview.vector_namespace}</code>.
            </p>
          </div>
        </div>
        <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-semibold">
          <Lock className="w-3.5 h-3.5" /> RLS &amp; Namespace Enforced
        </span>
      </div>

      {/* Immutable Audit Trail */}
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 overflow-hidden">
        <div className="p-5 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">
            Immutable Security &amp; Query Audit Trail
          </h3>
          <span className="text-xs text-slate-400">Latest {auditLogs.length} tenant events</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-950/60 border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                <th className="py-3 px-4">Timestamp (UTC)</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Action</th>
                <th className="py-3 px-4">Resource</th>
                <th className="py-3 px-4 text-right">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {auditLogs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-500">
                    No audit events recorded yet.
                  </td>
                </tr>
              ) : (
                auditLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-800/30">
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-slate-200">{log.user_email}</td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded bg-indigo-500/15 border border-indigo-500/30 text-indigo-300 font-mono text-[11px]">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-300">
                      {log.resource}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-slate-400">
                      {log.latency_ms > 0 ? `${log.latency_ms}ms` : '—'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

