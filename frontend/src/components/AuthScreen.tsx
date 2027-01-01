import React, { useEffect, useState } from 'react'
import {
  Building2,
  Database,
  FileText,
  KeyRound,
  Layers,
  Loader2,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  ArrowRight,
} from 'lucide-react'
import { api } from '../api'
import type { DemoTenantInfo, TokenResponse } from '../types'

interface AuthScreenProps {
  onAuthenticated: (auth: TokenResponse) => void
}

export const AuthScreen: React.FC<AuthScreenProps> = ({ onAuthenticated }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [demoTenants, setDemoTenants] = useState<DemoTenantInfo[]>([])
  const [demoLoading, setDemoLoading] = useState(true)
  const [demoError, setDemoError] = useState(false)
  const [retryTrigger, setRetryTrigger] = useState(0)
  const [orgName, setOrgName] = useState('')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    const maxAttempts = 10

    const fetchDemoTenants = async () => {
      setDemoLoading(true)
      setDemoError(false)
      for (let attempt = 1; attempt <= maxAttempts; attempt++) {
        try {
          const tenants = await api.getDemoTenants()
          if (!cancelled) {
            setDemoTenants(tenants)
            setDemoLoading(false)
            setDemoError(false)
          }
          return
        } catch {
          if (cancelled) return
          if (attempt < maxAttempts) {
            await new Promise((resolve) => setTimeout(resolve, 4000))
          }
        }
      }
      if (!cancelled) {
        setDemoLoading(false)
        setDemoError(true)
      }
    }

    fetchDemoTenants()
    return () => {
      cancelled = true
    }
  }, [retryTrigger])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register({
              organization_name: orgName,
              full_name: fullName,
              email,
              password,
            })
      api.setTokens(res.access_token, res.refresh_token)
      onAuthenticated(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  const handleDemoLogin = async (tenant: DemoTenantInfo) => {
    setError(null)
    setLoading(true)
    try {
      const res = await api.login(tenant.email, tenant.password)
      api.setTokens(res.access_token, res.refresh_token)
      onAuthenticated(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col lg:flex-row">
      {/* Left Enterprise Architecture Showcase */}
      <div className="lg:w-7/12 p-8 lg:p-14 flex flex-col justify-between bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950/60 border-b lg:border-b-0 lg:border-r border-slate-800/80">
        <div>
          <div className="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 text-xs font-medium tracking-wide mb-8">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            DSGVO / EU-READY MULTI-TENANT RAG PLATFORM
          </div>

          <div className="flex items-center gap-3 mb-4">
            <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-indigo-500 to-emerald-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white">
                {import.meta.env.VITE_BRAND_NAME || 'AegisRAG Enterprise'}
              </h1>
              <p className="text-xs text-slate-400">
                {import.meta.env.VITE_BRAND_SUBTITLE || 'Multi-Tenant Document Intelligence Platform'}
              </p>
            </div>
          </div>

          <h2 className="text-3xl lg:text-4xl font-bold tracking-tight text-white mt-6 leading-tight max-w-2xl">
            Tenant-isolated enterprise RAG across PDFs, Notion, web docs, and SQL dumps.
          </h2>
          <p className="text-slate-400 mt-4 text-base max-w-xl leading-relaxed">
            Built for European &amp; global teams requiring strict tenant isolation, EU/self-hosted LLM
            deployment (Ollama, vLLM, Mistral EU), bilingual EN/DE Hybrid Search (BM25 + Dense RRF),
            and verifiable claim-level faithfulness scoring.
          </p>

          <div className="grid sm:grid-cols-3 gap-4 mt-10">
            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <KeyRound className="w-5 h-5 text-indigo-400 mb-2.5" />
              <div className="text-sm font-semibold text-white">JWT + RBAC Isolation</div>
              <p className="text-xs text-slate-400 mt-1">
                Every request binds to an immutable <code className="text-indigo-300">tenant_id</code> claim and role policy.
              </p>
            </div>
            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <Database className="w-5 h-5 text-emerald-400 mb-2.5" />
              <div className="text-sm font-semibold text-white">Pinecone &amp; pgvector</div>
              <p className="text-xs text-slate-400 mt-1">
                Pluggable vector adapters with namespace isolation &amp; metadata filters.
              </p>
            </div>
            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800">
              <Sparkles className="w-5 h-5 text-amber-400 mb-2.5" />
              <div className="text-sm font-semibold text-white">Hybrid BM25 + Dense</div>
              <p className="text-xs text-slate-400 mt-1">
                Reciprocal Rank Fusion merges exact lexical IDs with semantic context.
              </p>
            </div>
          </div>
        </div>

        {/* Instant 1-Click Demo Tenant Switcher */}
        <div className="mt-10 pt-8 border-t border-slate-800/80">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Instant Demo Workspaces — Verify Multi-Tenant Isolation
            </span>
            {demoLoading ? (
              <span className="text-[11px] text-amber-300 flex items-center gap-1.5">
                <Loader2 className="w-3 h-3 animate-spin" /> Connecting to API...
              </span>
            ) : demoError ? (
              <span className="text-[11px] text-rose-400 flex items-center gap-1">
                API Unreachable
              </span>
            ) : (
              <span className="text-[11px] text-emerald-400 flex items-center gap-1">
                <Lock className="w-3 h-3" /> Isolated Namespaces
              </span>
            )}
          </div>
          {demoLoading && demoTenants.length === 0 ? (
            <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 text-xs text-slate-300 flex items-center gap-3">
              <Loader2 className="w-4 h-4 text-indigo-400 animate-spin shrink-0" />
              <div>
                <div className="font-medium text-white">Waking up live demo backend...</div>
                <p className="text-slate-400 mt-0.5">
                  Hosted on free-tier infrastructure — first load after idle may take 20–40 seconds. Demo workspaces will appear automatically.
                </p>
              </div>
            </div>
          ) : demoError && demoTenants.length === 0 ? (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-200 flex items-center justify-between gap-3">
              <span>Demo API is still starting up or unreachable. Click retry to reconnect.</span>
              <button
                type="button"
                onClick={() => setRetryTrigger((n) => n + 1)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 text-white font-medium shrink-0 cursor-pointer"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Retry
              </button>
            </div>
          ) : (
            <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">
              {demoTenants.map((tenant) => (
                <button
                  key={tenant.tenant_slug}
                  type="button"
                  disabled={loading}
                  onClick={() => handleDemoLogin(tenant)}
                  className="group text-left p-3.5 rounded-xl bg-slate-900/90 hover:bg-slate-800/90 border border-slate-800 hover:border-indigo-500/50 transition-all cursor-pointer flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 min-w-0">
                        <Building2 className="w-4 h-4 text-indigo-400 shrink-0" />
                        <span className="font-semibold text-xs text-white truncate">{tenant.tenant_name}</span>
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        <span
                          className={`px-1.5 py-0.5 rounded text-[9px] font-mono uppercase ${
                            tenant.language === 'de'
                              ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                              : 'bg-slate-800 text-slate-300'
                          }`}
                        >
                          {tenant.language || 'en'}
                        </span>
                        <ArrowRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-indigo-400 group-hover:translate-x-0.5 transition-all" />
                      </div>
                    </div>
                    <p className="text-[11px] text-slate-400 mt-1 line-clamp-2">{tenant.industry}</p>
                  </div>
                  <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-800/80 text-[10px] text-slate-400">
                    <span className="flex items-center gap-1">
                      <FileText className="w-3 h-3 text-emerald-400" />
                      {tenant.document_count} docs
                    </span>
                    <span className="font-mono text-indigo-300 truncate ml-2">
                      ns_{tenant.tenant_slug.replace(/-/g, '_')}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Right Auth Form */}
      <div className="lg:w-5/12 p-8 lg:p-14 flex items-center justify-center bg-slate-950">
        <div className="w-full max-w-md">
          <div className="flex rounded-lg bg-slate-900 p-1 border border-slate-800 mb-8">
            <button
              type="button"
              onClick={() => {
                setMode('login')
                setError(null)
              }}
              className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors cursor-pointer ${
                mode === 'login'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register')
                setError(null)
              }}
              className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors cursor-pointer ${
                mode === 'register'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Create Organization
            </button>
          </div>

          <h3 className="text-xl font-bold text-white">
            {mode === 'login' ? 'Access your enterprise vault' : 'Provision isolated tenant'}
          </h3>
          <p className="text-sm text-slate-400 mt-1 mb-6">
            {mode === 'login'
              ? 'Authenticate with JWT credentials or click a demo tenant on the left.'
              : 'Creates a dedicated tenant ID, vector namespace, and owner account.'}
          </p>

          {error && (
            <div className="mb-5 p-3.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Organization Name
                  </label>
                  <input
                    type="text"
                    required
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="e.g., Meridian Capital Group"
                    className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-800 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Full Name
                  </label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Alex Morgan"
                    className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-800 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Work Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="sarah.chen@acmefintech.io"
                className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-800 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-800 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-sm transition-colors cursor-pointer shadow-lg shadow-indigo-600/20"
            >
              {loading
                ? 'Authenticating...'
                : mode === 'login'
                  ? 'Sign In with JWT'
                  : 'Create Tenant Workspace'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}

