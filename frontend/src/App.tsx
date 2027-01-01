import React, { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  Bot,
  Building2,
  Database,
  FlaskConical,
  GitCompare,
  Layers,
  LogOut,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { api } from './api'
import { AuthScreen } from './components/AuthScreen'
import { DocumentHub } from './components/DocumentHub'
import { EvalSuite } from './components/EvalSuite'
import { FloatingChatWidget } from './components/FloatingChatWidget'
import { HybridBenchmark } from './components/HybridBenchmark'
import { ProductionChatbot } from './components/ProductionChatbot'
import { QueryConsole } from './components/QueryConsole'
import { SecurityTelemetry } from './components/SecurityTelemetry'
import type {
  AnalyticsOverview,
  AuditLogItem,
  DocumentSummary,
  TokenResponse,
  UserProfile,
} from './types'

type NavTab = 'chat' | 'query' | 'documents' | 'benchmark' | 'eval' | 'security'

const BRAND_NAME = import.meta.env.VITE_BRAND_NAME || 'AegisRAG'
const BRAND_SUBTITLE = import.meta.env.VITE_BRAND_SUBTITLE || 'Enterprise Intelligence'

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null)
  const [checkingAuth, setCheckingAuth] = useState(true)
  const [activeTab, setActiveTab] = useState<NavTab>('chat')

  const [documents, setDocuments] = useState<DocumentSummary[]>([])
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null)
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([])

  const loadWorkspaceData = useCallback(async () => {
    try {
      const [docs, ov, logs] = await Promise.all([
        api.listDocuments(),
        api.getAnalyticsOverview(),
        api.getAuditLogs(30),
      ])
      setDocuments(docs)
      setOverview(ov)
      setAuditLogs(logs)
    } catch {
      // ignore transient errors
    }
  }, [])

  useEffect(() => {
    const token = api.getToken()
    if (!token) {
      setCheckingAuth(false)
      return
    }
    api
      .getMe()
      .then((profile) => {
        setUser(profile)
      })
      .catch(() => {
        api.clearSession()
        setUser(null)
      })
      .finally(() => setCheckingAuth(false))
  }, [])

  useEffect(() => {
    if (user) {
      loadWorkspaceData()
    }
  }, [user, loadWorkspaceData])

  const handleAuthenticated = (auth: TokenResponse) => {
    setUser(auth.user)
    setActiveTab('chat')
  }

  const handleLogout = () => {
    api.clearSession()
    setUser(null)
    setDocuments([])
    setOverview(null)
    setAuditLogs([])
  }

  if (checkingAuth) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-300 flex items-center justify-center text-sm">
        Verifying JWT session...
      </div>
    )
  }

  if (!user) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />
  }

  const navItems: { id: NavTab; label: string; icon: React.ReactNode }[] = [
    { id: 'chat', label: 'Production Chatbot', icon: <Bot className="w-4 h-4" /> },
    { id: 'query', label: 'RAG Query Console', icon: <Sparkles className="w-4 h-4" /> },
    { id: 'documents', label: 'Knowledge Base', icon: <Database className="w-4 h-4" /> },
    { id: 'benchmark', label: 'Hybrid Benchmark', icon: <GitCompare className="w-4 h-4" /> },
    { id: 'eval', label: 'Eval & Faithfulness', icon: <FlaskConical className="w-4 h-4" /> },
    { id: 'security', label: 'Security & Audit', icon: <Activity className="w-4 h-4" /> },
  ]

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      {/* Sidebar */}
      <aside className="md:w-64 bg-slate-900/90 border-b md:border-b-0 md:border-r border-slate-800 flex flex-col justify-between p-4 shrink-0">
        <div>
          <div className="flex items-center gap-2.5 px-2 py-1.5 mb-5">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-emerald-500 flex items-center justify-center">
              <Layers className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold text-white leading-none">{BRAND_NAME}</div>
              <div className="text-[10px] text-slate-400 mt-0.5">{BRAND_SUBTITLE}</div>
            </div>
          </div>

          {/* Active Tenant Isolation Card */}
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 mb-5">
            <div className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
              <ShieldCheck className="w-3.5 h-3.5" /> Active Tenant Vault
            </div>
            <div className="text-sm font-semibold text-white mt-1 flex items-center gap-1.5 truncate">
              <Building2 className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
              <span className="truncate">{user.tenant_name}</span>
            </div>
            <div className="text-[11px] font-mono text-slate-400 mt-1 truncate">
              {overview?.vector_namespace || `ns_${user.tenant_slug}`}
            </div>
          </div>

          <nav className="space-y-1">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs font-medium transition-colors cursor-pointer ${
                  activeTab === item.id
                    ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/20'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/70'
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="pt-4 mt-6 border-t border-slate-800">
          <div className="px-2 mb-3">
            <div className="text-xs font-medium text-white truncate">{user.full_name}</div>
            <div className="text-[11px] text-slate-400 truncate">{user.email}</div>
            <span className="inline-block mt-1 px-2 py-0.5 rounded bg-slate-800 text-[10px] uppercase tracking-wider text-indigo-300">
              Role: {user.role}
            </span>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 transition-colors cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" /> Switch Tenant / Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-slate-800 bg-slate-950/80 backdrop-blur px-6 flex items-center justify-between sticky top-0 z-20">
          <div className="text-sm font-semibold text-white">
            {navItems.find((n) => n.id === activeTab)?.label}
          </div>
          <div className="flex items-center gap-2.5 text-xs">
            {overview?.data_residency && (
              <span className="hidden lg:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-emerald-300 text-[11px] font-medium">
                <ShieldCheck className="w-3 h-3 text-emerald-400" />
                {overview.data_residency.split('(')[0].trim()}
              </span>
            )}
            <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-slate-300 font-mono text-[11px]">
              <Database className="w-3 h-3 text-indigo-400" />
              {overview?.vector_provider || 'local-sqlite-vector'}
            </span>
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-[11px] font-medium">
              JWT Verified
            </span>
          </div>
        </header>

        <div className="p-6 max-w-7xl w-full mx-auto">
          {activeTab === 'chat' && (
            <ProductionChatbot user={user} onActivity={loadWorkspaceData} />
          )}
          {activeTab === 'query' && (
            <QueryConsole user={user} onQueryComplete={loadWorkspaceData} />
          )}
          {activeTab === 'documents' && (
            <DocumentHub documents={documents} onRefresh={loadWorkspaceData} />
          )}
          {activeTab === 'benchmark' && <HybridBenchmark />}
          {activeTab === 'eval' && <EvalSuite user={user} onActivity={loadWorkspaceData} />}
          {activeTab === 'security' && (
            <SecurityTelemetry overview={overview} auditLogs={auditLogs} />
          )}
        </div>
      </main>

      {activeTab !== 'chat' && (
        <FloatingChatWidget user={user} onActivity={loadWorkspaceData} />
      )}
    </div>
  )
}

export default App

