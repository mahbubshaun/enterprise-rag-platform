import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  BookOpen,
  Bot,
  ChevronDown,
  ChevronUp,
  Clock,
  Database,
  FileText,
  Filter,
  MessageSquare,
  Plus,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
  User as UserIcon,
} from 'lucide-react'
import { api } from '../api'
import type {
  ChatMessageOut,
  ChatSessionSummary,
  MetadataFilter,
  UserProfile,
} from '../types'
import { FaithfulnessBadge } from './FaithfulnessBadge'
import { MarkdownAnswer } from './MarkdownAnswer'

interface ProductionChatbotProps {
  user: UserProfile
  onActivity: () => void
}

const STARTER_PROMPTS: Record<string, { label: string; prompt: string }[]> = {
  'acme-fintech': [
    {
      label: 'Failover & CB-409',
      prompt: 'What triggers circuit breaker error code CB-409 and how fast is failover?',
    },
    {
      label: 'SOC2 Encryption & RTO',
      prompt: 'Explain our AES-256-GCM encryption policy and incident response RTO/RPO.',
    },
    {
      label: 'SEPA Postmortem',
      prompt: 'What caused incident INC-2026-041 in EU SEPA clearing and how was it fixed?',
    },
    {
      label: 'AML-TIER-3 & FX-882',
      prompt: 'When does AML-TIER-3 Enhanced Due Diligence trigger and what is hedging rule FX-882?',
    },
    {
      label: 'Enterprise ARR Dump',
      prompt: 'Break down our top enterprise contracts and Net Revenue Retention from SQL.',
    },
  ],
  'vanguard-biolabs': [
    {
      label: 'Compound VB-774 Trial',
      prompt: 'What is the Phase II dosage regimen and biomarker response rate for VB-774?',
    },
    {
      label: 'CAPA-418 HPLC Drift',
      prompt: 'What caused CAPA-418 during GMP-LOT-2026-19 testing and what was the corrective action?',
    },
    {
      label: 'Cold-Chain SOP-LAB-309',
      prompt: 'Under SOP-LAB-309, what temperature excursion triggers a biorepository freezer alarm?',
    },
    {
      label: 'NGS-PIPE-v4 Pipeline',
      prompt: 'What is the minimum ctDNA sequencing coverage depth and turnaround time for NGS-PIPE-v4?',
    },
    {
      label: 'Assay Screening & Patents',
      prompt: 'Which compound has the lowest IC50 in batch 42 and when does patent US-11842901-B2 expire?',
    },
  ],
  'alpenwerk-gmbh': [
    {
      label: 'Störungscode AW-404',
      prompt: 'Wann wird der Störungscode AW-404 ausgelöst und welches Ersatzteil muss geprüft werden?',
    },
    {
      label: 'DSGVO & Frankfurt',
      prompt: 'Wo werden Kundendaten gemäß DSGVO-Richtlinie verarbeitet und wie lange beträgt die Aufbewahrungsfrist für Audit-Logs?',
    },
    {
      label: 'Wartungsvertrag WV-2026-01',
      prompt: 'Wie hoch ist die Jahresgebühr und Reaktionszeit für den Wartungsvertrag WV-2026-01 von Bavaria Präzisionstechnik AG?',
    },
    {
      label: 'ISO 9001 & 8D-Report',
      prompt: 'Innerhalb welcher Frist wird ein 8D-Report erstellt und wie lange gilt die Gewährleistung für Neumaschinen?',
    },
  ],
}

export const ProductionChatbot: React.FC<ProductionChatbotProps> = ({ user, onActivity }) => {
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([])
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessageOut[]>([])
  const [input, setInput] = useState('')
  const [sourceFilter, setSourceFilter] = useState<string>('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [expandedCitations, setExpandedCitations] = useState<Record<string, boolean>>({})
  const [highlightedCitation, setHighlightedCitation] = useState<{
    msgId: string
    citationId: number
  } | null>(null)

  const scrollEndRef = useRef<HTMLDivElement | null>(null)

  const loadSessions = useCallback(async () => {
    try {
      const list = await api.listChatSessions()
      setSessions(list)
      if (list.length > 0 && !activeSessionId) {
        setActiveSessionId(list[0].id)
      }
    } catch {
      // ignore
    }
  }, [activeSessionId])

  useEffect(() => {
    loadSessions()
  }, [loadSessions])

  useEffect(() => {
    if (!activeSessionId) {
      setMessages([])
      return
    }
    api
      .getChatMessages(activeSessionId)
      .then(setMessages)
      .catch(() => setMessages([]))
  }, [activeSessionId])

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const handleNewChat = async () => {
    setError(null)
    try {
      const created = await api.createChatSession()
      setSessions((prev) => [created, ...prev])
      setActiveSessionId(created.id)
      setMessages([])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create chat session')
    }
  }

  const handleDeleteSession = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    try {
      await api.deleteChatSession(id)
      setSessions((prev) => {
        const next = prev.filter((s) => s.id !== id)
        if (activeSessionId === id) {
          setActiveSessionId(next[0]?.id ?? null)
        }
        return next
      })
    } catch {
      // ignore
    }
  }

  const handleSend = async (customPrompt?: string) => {
    const text = (customPrompt ?? input).trim()
    if (!text || sending) return
    setError(null)
    setSending(true)
    if (!customPrompt) setInput('')

    try {
      let sid = activeSessionId
      if (!sid) {
        const created = await api.createChatSession()
        setSessions((prev) => [created, ...prev])
        sid = created.id
        setActiveSessionId(sid)
      }

      // Optimistically render user bubble + streaming assistant placeholder
      const tempUserId = `temp_user_${Date.now()}`
      const tempAsstId = `temp_asst_${Date.now()}`
      const tempUserMsg: ChatMessageOut = {
        id: tempUserId,
        session_id: sid,
        role: 'user',
        content: text,
        citations: [],
        metadata: {},
        latency_ms: 0,
        created_at: new Date().toISOString(),
      }
      const tempAsstMsg: ChatMessageOut = {
        id: tempAsstId,
        session_id: sid,
        role: 'assistant',
        content: '',
        citations: [],
        metadata: { streaming: true },
        latency_ms: 0,
        created_at: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, tempUserMsg, tempAsstMsg])

      const filters: MetadataFilter | undefined = sourceFilter
        ? { source_type: sourceFilter }
        : undefined

      const payload = {
        message: text,
        search_mode: 'hybrid' as const,
        hybrid_alpha: 0.6,
        top_k: 4,
        filters,
      }

      let turn
      try {
        turn = await api.streamChatMessage(sid, payload, {
          onMeta: (meta) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === tempAsstId
                  ? { ...m, citations: meta.citations, metadata: { ...m.metadata, llm_model: meta.llm_model } }
                  : m
              )
            )
          },
          onToken: (delta) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === tempAsstId ? { ...m, content: m.content + delta } : m
              )
            )
          },
        })
      } catch {
        // Fallback cleanly to non-streaming endpoint if proxy buffers SSE
        turn = await api.sendChatMessage(sid, payload)
      }

      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempUserId && m.id !== tempAsstId),
        turn.user_message,
        turn.assistant_message,
      ])

      setSessions((prev) =>
        prev.map((s) =>
          s.id === sid
            ? {
                ...s,
                title: turn.session_title,
                message_count: s.message_count + 2,
                updated_at: turn.assistant_message.created_at,
              }
            : s
        )
      )
      onActivity()
    } catch (err) {
      setMessages((prev) => prev.filter((m) => !m.id.startsWith('temp_asst_')))
      setError(err instanceof Error ? err.message : 'Failed to send message')
    } finally {
      setSending(false)
    }
  }

  const toggleCitations = (msgId: string) => {
    setExpandedCitations((prev) => ({ ...prev, [msgId]: !prev[msgId] }))
  }

  const handleCitationPillClick = (msgId: string, citationId: number) => {
    setExpandedCitations((prev) => ({ ...prev, [msgId]: true }))
    setHighlightedCitation({ msgId, citationId })
  }

  const starters = STARTER_PROMPTS[user.tenant_slug] || [
    { label: 'Summarize Knowledge Base', prompt: 'Summarize the key policies and data in our uploaded files.' },
  ]

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 h-[calc(100vh-8.5rem)] min-h-[580px]">
      {/* Left Thread Sidebar */}
      <div className="lg:col-span-3 rounded-2xl bg-slate-900/80 border border-slate-800 flex flex-col overflow-hidden">
        <div className="p-3.5 border-b border-slate-800 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Conversations
          </span>
          <button
            type="button"
            onClick={handleNewChat}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" /> New Chat
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {sessions.length === 0 ? (
            <div className="p-4 text-center text-xs text-slate-500">
              Start a conversation to test multi-turn enterprise RAG.
            </div>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => setActiveSessionId(s.id)}
                className={`group flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl text-xs cursor-pointer transition-colors ${
                  activeSessionId === s.id
                    ? 'bg-indigo-600/20 border border-indigo-500/40 text-white'
                    : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-200 border border-transparent'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <MessageSquare className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                  <div className="min-w-0">
                    <div className="truncate font-medium">{s.title}</div>
                    <div className="text-[10px] text-slate-500">{s.message_count} messages</div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={(e) => handleDeleteSession(s.id, e)}
                  className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-rose-500/20 text-slate-500 hover:text-rose-400 transition-all cursor-pointer"
                  title="Delete conversation"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="p-3 border-t border-slate-800 bg-slate-950/60 text-[11px] text-slate-400">
          <div className="flex items-center gap-1.5 text-emerald-400 font-medium">
            <ShieldCheck className="w-3.5 h-3.5" /> Production Chat Preview
          </div>
          <p className="mt-1 text-[10px] text-slate-500 leading-relaxed">
            Multi-turn context memory + Hybrid RRF retrieval strictly isolated to{' '}
            <span className="text-slate-300">{user.tenant_name}</span>.
          </p>
        </div>
      </div>

      {/* Main Production Chat Window */}
      <div className="lg:col-span-9 rounded-2xl bg-slate-900/80 border border-slate-800 flex flex-col overflow-hidden">
        {/* Chat Top Header */}
        <div className="px-5 py-3.5 border-b border-slate-800 flex flex-wrap items-center justify-between gap-3 bg-slate-950/40">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-emerald-500 flex items-center justify-center shadow">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="text-sm font-semibold text-white flex items-center gap-2">
                AegisRAG Assistant
                <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[10px] font-medium">
                  LIVE PRODUCTION MODE
                </span>
              </div>
              <div className="text-[11px] text-slate-400">
                Grounded exclusively on {user.tenant_name}&apos;s indexed PDFs, Notion pages &amp; DB dumps
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
            >
              <option value="">All Sources</option>
              <option value="pdf">PDF Only</option>
              <option value="notion">Notion Only</option>
              <option value="db_dump">DB Dumps Only</option>
              <option value="web_url">Web Docs Only</option>
            </select>
          </div>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-xl mx-auto py-8">
              <div className="w-12 h-12 rounded-2xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center mb-4">
                <Sparkles className="w-6 h-6 text-indigo-400" />
              </div>
              <h3 className="text-base font-semibold text-white">
                Test {user.tenant_name}&apos;s Production AI Assistant
              </h3>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">
                Ask a question below, then try a follow-up question like{' '}
                <span className="text-indigo-300">&ldquo;What about its SLA or failover speed?&rdquo;</span>{' '}
                to see multi-turn context retention and inline citations in action.
              </p>

              <div className="grid sm:grid-cols-3 gap-2.5 mt-6 w-full">
                {starters.map((s) => (
                  <button
                    key={s.label}
                    type="button"
                    onClick={() => handleSend(s.prompt)}
                    className="text-left p-3 rounded-xl bg-slate-950 hover:bg-indigo-950/50 border border-slate-800 hover:border-indigo-500/40 transition-all cursor-pointer"
                  >
                    <div className="text-xs font-semibold text-indigo-300">{s.label}</div>
                    <div className="text-[11px] text-slate-400 mt-1 line-clamp-2">{s.prompt}</div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === 'user'
              const isExpanded = !!expandedCitations[msg.id]

              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="w-8 h-8 rounded-xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center shrink-0 mt-0.5">
                      <Bot className="w-4 h-4 text-indigo-300" />
                    </div>
                  )}

                  <div className={`max-w-[82%] space-y-2 ${isUser ? 'items-end' : 'items-start'}`}>
                    <div
                      className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                        isUser
                          ? 'bg-indigo-600 text-white rounded-tr-sm whitespace-pre-line'
                          : 'bg-slate-950 border border-slate-800 text-slate-200 rounded-tl-sm'
                      }`}
                    >
                      {isUser ? (
                        msg.content
                      ) : msg.content ? (
                        <MarkdownAnswer
                          content={msg.content}
                          citations={msg.citations}
                          onCitationClick={(cid) => handleCitationPillClick(msg.id, cid)}
                        />
                      ) : (
                        <span className="text-xs text-slate-400 animate-pulse">
                          Retrieving &amp; streaming grounded response...
                        </span>
                      )}
                    </div>

                    {/* Assistant Citations & Telemetry Bar */}
                    {!isUser && (
                      <div className="space-y-2">
                        <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                          {msg.citations.length > 0 && (
                            <button
                              type="button"
                              onClick={() => toggleCitations(msg.id)}
                              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 hover:bg-slate-800 border border-slate-700 text-indigo-300 font-medium cursor-pointer"
                            >
                              {msg.citations.length} Verified Citations
                              {isExpanded ? (
                                <ChevronUp className="w-3 h-3" />
                              ) : (
                                <ChevronDown className="w-3 h-3" />
                              )}
                            </button>
                          )}
                          {msg.latency_ms > 0 && (
                            <span className="inline-flex items-center gap-1 font-mono text-emerald-400">
                              <Clock className="w-3 h-3" /> {msg.latency_ms}ms
                            </span>
                          )}
                          <span className="font-mono text-slate-500">
                            Hybrid BM25+Dense RRF
                          </span>
                        </div>

                        {msg.evaluation && (
                          <FaithfulnessBadge report={msg.evaluation} variant="compact" />
                        )}

                        {isExpanded && msg.citations.length > 0 && (
                          <div className="grid sm:grid-cols-2 gap-2.5 pt-1">
                            {msg.citations.map((cite) => {
                              const isHighlighted =
                                highlightedCitation?.msgId === msg.id &&
                                highlightedCitation?.citationId === cite.citation_id
                              return (
                                <div
                                  key={cite.chunk_id}
                                  className={`p-3 rounded-xl border text-xs transition-colors ${
                                    isHighlighted
                                      ? 'bg-indigo-950/40 border-indigo-400/70 ring-1 ring-indigo-500/30'
                                      : 'bg-slate-900/90 border-slate-800'
                                  }`}
                                >
                                <div className="flex items-center justify-between gap-2 mb-1">
                                  <span className="font-semibold text-white truncate flex items-center gap-1.5">
                                    <span className="px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-300 font-mono text-[10px]">
                                      [{cite.citation_id}]
                                    </span>
                                    <span className="truncate">{cite.document_title}</span>
                                  </span>
                                  <span className="font-mono text-[10px] text-emerald-300 shrink-0">
                                    RRF {cite.rrf_score.toFixed(3)}
                                  </span>
                                </div>
                                <div className="flex items-center gap-1.5 text-[10px] text-slate-400 mb-1.5">
                                  {cite.source_type === 'pdf' ? (
                                    <FileText className="w-3 h-3 text-indigo-400" />
                                  ) : cite.source_type === 'notion' ? (
                                    <BookOpen className="w-3 h-3 text-indigo-400" />
                                  ) : (
                                    <Database className="w-3 h-3 text-indigo-400" />
                                  )}
                                  <span className="uppercase">{cite.source_type}</span>
                                  <span>•</span>
                                  <span>{cite.department}</span>
                                  <span>•</span>
                                  <span className="text-amber-300">{cite.confidentiality}</span>
                                </div>
                                <p className="text-[11px] text-slate-300 line-clamp-3 leading-relaxed">
                                  {cite.content}
                                </p>
                                </div>
                              )
                            })}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {isUser && (
                    <div className="w-8 h-8 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                      <UserIcon className="w-4 h-4 text-slate-300" />
                    </div>
                  )}
                </div>
              )
            })
          )}

          {sending && (
            <div className="flex gap-3 items-center">
              <div className="w-8 h-8 rounded-xl bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center">
                <Bot className="w-4 h-4 text-indigo-300 animate-pulse" />
              </div>
              <div className="px-4 py-2.5 rounded-2xl bg-slate-950 border border-slate-800 text-xs text-slate-400">
                Running tenant-isolated Hybrid Search (BM25 + Dense RRF)...
              </div>
            </div>
          )}

          <div ref={scrollEndRef} />
        </div>

        {error && (
          <div className="mx-5 mb-2 p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
            {error}
          </div>
        )}

        {/* Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            handleSend()
          }}
          className="p-4 border-t border-slate-800 bg-slate-950/60 flex gap-2.5"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask ${user.tenant_name}'s knowledge base anything...`}
            className="flex-1 px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <Send className="w-4 h-4" /> Send
          </button>
        </form>
      </div>
    </div>
  )
}

