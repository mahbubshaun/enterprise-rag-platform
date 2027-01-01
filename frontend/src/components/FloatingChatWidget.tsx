import React, { useEffect, useRef, useState } from 'react'
import { Bot, MessageCircle, Send, ShieldCheck, X } from 'lucide-react'
import { api } from '../api'
import type { ChatMessageOut, UserProfile } from '../types'
import { MarkdownAnswer } from './MarkdownAnswer'

interface FloatingChatWidgetProps {
  user: UserProfile
  onActivity: () => void
}

export const FloatingChatWidget: React.FC<FloatingChatWidgetProps> = ({ user, onActivity }) => {
  const [open, setOpen] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessageOut[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const endRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, open])

  // Reset widget session if user switches tenant
  useEffect(() => {
    setSessionId(null)
    setMessages([])
  }, [user.tenant_id])

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault()
    const text = input.trim()
    if (!text || sending) return
    setInput('')
    setSending(true)

    try {
      let sid = sessionId
      if (!sid) {
        const created = await api.createChatSession('Widget Preview Session')
        sid = created.id
        setSessionId(sid)
      }
      const turn = await api.sendChatMessage(sid, {
        message: text,
        search_mode: 'hybrid',
        hybrid_alpha: 0.6,
        top_k: 3,
      })
      setMessages((prev) => [...prev, turn.user_message, turn.assistant_message])
      onActivity()
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="fixed bottom-5 right-5 z-40">
      {open ? (
        <div className="w-[360px] max-w-[calc(100vw-2.5rem)] h-[490px] rounded-2xl bg-slate-900 border border-slate-700 shadow-2xl shadow-black/60 flex flex-col overflow-hidden">
          <div className="px-4 py-3 bg-gradient-to-r from-indigo-600 to-indigo-700 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-white/15 flex items-center justify-center">
                <Bot className="w-4 h-4 text-white" />
              </div>
              <div>
                <div className="text-xs font-bold text-white">Embeddable Widget Preview</div>
                <div className="text-[10px] text-indigo-100 flex items-center gap-1">
                  <ShieldCheck className="w-3 h-3" /> {user.tenant_name}
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="p-1 rounded-lg hover:bg-white/15 text-white cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-slate-950/70">
            {messages.length === 0 && (
              <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-300 leading-relaxed">
                Hi {user.full_name.split(' ')[0]}! This floating widget shows how{' '}
                <strong>AegisRAG</strong> embeds inside your production SaaS or internal portal with
                strict tenant isolation. Ask me anything!
              </div>
            )}
            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-xl px-3 py-2 text-xs leading-relaxed ${
                    m.role === 'user'
                      ? 'bg-indigo-600 text-white whitespace-pre-line'
                      : 'bg-slate-900 border border-slate-800 text-slate-200'
                  }`}
                >
                  {m.role === 'user' ? (
                    m.content
                  ) : (
                    <MarkdownAnswer content={m.content} citations={m.citations} compact />
                  )}
                  {m.role === 'assistant' && m.citations.length > 0 && (
                    <div className="mt-2 pt-1.5 border-t border-slate-800 text-[10px] text-indigo-300">
                      Sources: {m.citations.map((c) => `[${c.citation_id}] ${c.document_title}`).join(' • ')}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {sending && (
              <div className="text-[11px] text-slate-400 italic">Searching tenant vault...</div>
            )}
            <div ref={endRef} />
          </div>

          <form onSubmit={handleSend} className="p-2.5 bg-slate-900 border-t border-slate-800 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a quick question..."
              className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white cursor-pointer"
            >
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="flex items-center gap-2 px-4 py-3 rounded-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-xl shadow-indigo-600/30 transition-transform hover:scale-105 cursor-pointer"
        >
          <MessageCircle className="w-4 h-4" />
          Live Widget Preview
        </button>
      )}
    </div>
  )
}

