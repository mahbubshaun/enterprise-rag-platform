import React, { useState } from 'react'
import { Activity, Cpu, Database, Download, FileText, Globe, Lock, ShieldCheck } from 'lucide-react'
import { api } from '../api'
import type { AnalyticsOverview, AuditLogItem } from '../types'

interface SecurityTelemetryProps {
  overview: AnalyticsOverview | null
  auditLogs: AuditLogItem[]
}

export const SecurityTelemetry: React.FC<SecurityTelemetryProps> = ({ overview, auditLogs }) => {
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState<string | null>(null)

  if (!overview) {
    return <div className="text-sm text-slate-400">Loading security telemetry...</div>
  }

  const handleGdprExport = async () => {
    setExporting(true)
    setExportError(null)
    try {
      await api.exportGdprBundle()
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'GDPR export failed')
    } finally {
      setExporting(false)
    }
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

      {/* DSGVO / GDPR Data Sovereignty & Tenant Isolation Governance Banner */}
      <div className="p-5 rounded-2xl bg-gradient-to-r from-emerald-950/50 via-slate-900 to-indigo-950/50 border border-emerald-500/30 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <ShieldCheck className="w-6 h-6 text-emerald-400 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-semibold text-white">
              Tenant Isolation &amp; DSGVO / GDPR Controls — {overview.tenant_name}
            </h3>
            <p className="text-xs text-slate-300 mt-1 max-w-2xl leading-relaxed">
              Every retrieval query, chat turn, and document mutation is scoped to JWT claim{' '}
              <code className="text-emerald-300">{overview.tenant_id}</code> and namespace{' '}
              <code className="text-indigo-300">{overview.vector_namespace}</code>.{' '}
              <span className="text-slate-200 font-medium">Data Residency:</span>{' '}
              <span className="text-emerald-300">{overview.data_residency || 'Local Offline'}</span>.
            </p>
            <div className="flex flex-wrap items-center gap-2 mt-2.5 text-[11px]">
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-200">
                <Globe className="w-3 h-3 text-emerald-400" />
                PII Audit Redaction: {overview.pii_redaction_enabled ? 'Enabled' : 'Disabled'}
              </span>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-200">
                <Lock className="w-3 h-3 text-indigo-400" />
                Audit Retention Policy: {overview.audit_retention_days ?? 90} days
              </span>
            </div>
          </div>
        </div>
        <button
          type="button"
          disabled={exporting}
          onClick={handleGdprExport}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold transition-colors cursor-pointer shrink-0"
        >
          <Download className="w-3.5 h-3.5" />
          {exporting ? 'Preparing Export...' : 'Export DSGVO Bundle (Art. 20)'}
        </button>
      </div>

      {exportError && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
          {exportError}
        </div>
      )}

      {/* Tenant Audit Trail */}
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 overflow-hidden">
        <div className="p-5 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Tenant Security &amp; Query Audit Log
            </h3>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Emails, IBANs, and phone numbers in query telemetry are automatically redacted prior to storage.
            </p>
          </div>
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
