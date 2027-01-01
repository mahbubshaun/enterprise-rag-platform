import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Database,
  Eye,
  FileText,
  FileUp,
  Globe,
  RefreshCw,
  Search,
  Trash2,
  X,
  CheckCircle2,
} from 'lucide-react'
import { api } from '../api'
import type { DocumentChunk, DocumentSummary } from '../types'

interface DocumentHubProps {
  documents: DocumentSummary[]
  onRefresh: () => void
}

export const DocumentHub: React.FC<DocumentHubProps> = ({ documents, onRefresh }) => {
  const [ingestTab, setIngestTab] = useState<'file' | 'notion' | 'db' | 'url'>('file')
  const [submitting, setSubmitting] = useState(false)
  const [resyncingId, setResyncingId] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; msg: string } | null>(null)

  // File upload state
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [fileTitle, setFileTitle] = useState('')
  const [department, setDepartment] = useState('Engineering')
  const [confidentiality, setConfidentiality] = useState<'Public' | 'Internal' | 'Confidential' | 'Restricted'>('Internal')
  const [tags, setTags] = useState('')

  // Notion import state
  const [notionTitle, setNotionTitle] = useState('')
  const [notionUrl, setNotionUrl] = useState('')
  const [notionContent, setNotionContent] = useState('')

  // DB dump state
  const [dbTitle, setDbTitle] = useState('')
  const [dbFormat, setDbFormat] = useState<'sql' | 'csv' | 'json'>('sql')
  const [dbContent, setDbContent] = useState('')

  // Web / Docs URL connector state
  const [webUrl, setWebUrl] = useState('')
  const [webTitle, setWebTitle] = useState('')

  // Chunk Inspector modal (paginated so large documents with thousands of chunks never freeze the UI)
  const CHUNKS_PER_PAGE = 25
  const [inspectDoc, setInspectDoc] = useState<DocumentSummary | null>(null)
  const [chunks, setChunks] = useState<DocumentChunk[]>([])
  const [chunkTotal, setChunkTotal] = useState<number>(0)
  const [chunkPage, setChunkPage] = useState<number>(0)
  const [chunkSearchInput, setChunkSearchInput] = useState<string>('')
  const [chunkSearchQuery, setChunkSearchQuery] = useState<string>('')
  const [jumpChunkInput, setJumpChunkInput] = useState<string>('')
  const [loadingChunks, setLoadingChunks] = useState(false)
  const [chunkError, setChunkError] = useState<string | null>(null)
  const [expandedLongChunks, setExpandedLongChunks] = useState<Record<string, boolean>>({})
  const chunkRequestSeqRef = useRef(0)
  const chunkListScrollRef = useRef<HTMLDivElement | null>(null)

  const fetchChunkPage = useCallback(
    async (doc: DocumentSummary, page: number, query: string) => {
      const seq = ++chunkRequestSeqRef.current
      setLoadingChunks(true)
      setChunkError(null)
      try {
        const offset = page * CHUNKS_PER_PAGE
        const res = await api.getDocumentChunks(doc.id, {
          limit: CHUNKS_PER_PAGE,
          offset,
          q: query || undefined,
        })
        if (seq !== chunkRequestSeqRef.current) return

        // Defensive client-side slicing in case an older backend ignores limit/offset
        if (res.total === null && res.items.length > CHUNKS_PER_PAGE) {
          const filtered = query
            ? res.items.filter((c) => c.content.toLowerCase().includes(query.toLowerCase()))
            : res.items
          setChunkTotal(filtered.length)
          setChunks(filtered.slice(offset, offset + CHUNKS_PER_PAGE))
        } else {
          setChunks(res.items.slice(0, CHUNKS_PER_PAGE))
          setChunkTotal(res.total ?? (query ? res.items.length : doc.chunk_count))
        }
        chunkListScrollRef.current?.scrollTo({ top: 0 })
      } catch (err) {
        if (seq !== chunkRequestSeqRef.current) return
        setChunks([])
        setChunkError(err instanceof Error ? err.message : 'Failed to load chunks')
      } finally {
        if (seq === chunkRequestSeqRef.current) {
          setLoadingChunks(false)
        }
      }
    },
    []
  )

  useEffect(() => {
    if (!inspectDoc) return
    const next = chunkSearchInput.trim()
    if (next === chunkSearchQuery) return
    const timer = window.setTimeout(() => {
      setChunkPage(0)
      setChunkSearchQuery(next)
    }, 250)
    return () => window.clearTimeout(timer)
  }, [chunkSearchInput, chunkSearchQuery, inspectDoc])

  useEffect(() => {
    if (!inspectDoc) return
    fetchChunkPage(inspectDoc, chunkPage, chunkSearchQuery)
  }, [inspectDoc, chunkPage, chunkSearchQuery, fetchChunkPage])

  useEffect(() => {
    if (!inspectDoc) return
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setInspectDoc(null)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [inspectDoc])

  const handleFileUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedFile) return
    setSubmitting(true)
    setFeedback(null)
    try {
      const form = new FormData()
      form.append('file', selectedFile)
      if (fileTitle.trim()) form.append('title', fileTitle.trim())
      form.append('department', department)
      form.append('confidentiality', confidentiality)
      form.append('tags', tags)

      const doc = await api.uploadDocument(form)
      setFeedback({
        type: 'success',
        msg: `Indexed "${doc.title}" into ${doc.chunk_count} vector chunks.`,
      })
      setSelectedFile(null)
      setFileTitle('')
      setTags('')
      onRefresh()
    } catch (err) {
      setFeedback({ type: 'error', msg: err instanceof Error ? err.message : 'Upload failed' })
    } finally {
      setSubmitting(false)
    }
  }

  const handleNotionImport = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    setFeedback(null)
    try {
      const doc = await api.importNotion({
        title: notionTitle,
        content: notionContent,
        notion_url: notionUrl || undefined,
        department,
        confidentiality,
        tags: tags
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
      })
      setFeedback({
        type: 'success',
        msg: `Notion page "${doc.title}" indexed (${doc.chunk_count} chunks).`,
      })
      setNotionTitle('')
      setNotionUrl('')
      setNotionContent('')
      setTags('')
      onRefresh()
    } catch (err) {
      setFeedback({ type: 'error', msg: err instanceof Error ? err.message : 'Import failed' })
    } finally {
      setSubmitting(false)
    }
  }

  const handleDbImport = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    setFeedback(null)
    try {
      const doc = await api.importDbDump({
        title: dbTitle,
        format: dbFormat,
        content: dbContent,
        department,
        confidentiality,
        tags: tags
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
      })
      setFeedback({
        type: 'success',
        msg: `Database dump "${doc.title}" parsed & indexed (${doc.chunk_count} chunks).`,
      })
      setDbTitle('')
      setDbContent('')
      setTags('')
      onRefresh()
    } catch (err) {
      setFeedback({ type: 'error', msg: err instanceof Error ? err.message : 'Import failed' })
    } finally {
      setSubmitting(false)
    }
  }

  const handleUrlImport = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!webUrl.trim()) return
    setSubmitting(true)
    setFeedback(null)
    try {
      const doc = await api.importWebUrl({
        url: webUrl.trim(),
        title: webTitle.trim() || undefined,
        department,
        confidentiality,
        tags: tags
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
      })
      setFeedback({
        type: 'success',
        msg: `Fetched & indexed "${doc.title}" (${doc.chunk_count} chunks) with live re-sync enabled.`,
      })
      setWebUrl('')
      setWebTitle('')
      setTags('')
      onRefresh()
    } catch (err) {
      setFeedback({ type: 'error', msg: err instanceof Error ? err.message : 'URL ingestion failed' })
    } finally {
      setSubmitting(false)
    }
  }

  const handleResync = async (doc: DocumentSummary) => {
    setResyncingId(doc.id)
    setFeedback(null)
    try {
      const updated = await api.resyncDocument(doc.id)
      setFeedback({
        type: 'success',
        msg: `Re-synced "${updated.title}" (${updated.chunk_count} fresh chunks indexed).`,
      })
      onRefresh()
    } catch (err) {
      setFeedback({ type: 'error', msg: err instanceof Error ? err.message : 'Re-sync failed' })
    } finally {
      setResyncingId(null)
    }
  }

  const handleInspect = (doc: DocumentSummary) => {
    setInspectDoc(doc)
    setChunks([])
    setChunkTotal(doc.chunk_count)
    setChunkPage(0)
    setChunkSearchInput('')
    setChunkSearchQuery('')
    setJumpChunkInput('')
    setChunkError(null)
    setExpandedLongChunks({})
  }

  const handleCloseInspect = () => {
    chunkRequestSeqRef.current++
    setInspectDoc(null)
    setChunks([])
    setChunkError(null)
  }

  const totalChunkPages = Math.max(1, Math.ceil(chunkTotal / CHUNKS_PER_PAGE))

  const handleJumpToChunk = (e: React.FormEvent) => {
    e.preventDefault()
    const targetIdx = parseInt(jumpChunkInput, 10)
    if (Number.isNaN(targetIdx) || targetIdx < 0) return
    const targetPage = Math.min(totalChunkPages - 1, Math.floor(targetIdx / CHUNKS_PER_PAGE))
    setChunkSearchInput('')
    setChunkSearchQuery('')
    setChunkPage(targetPage)
    setJumpChunkInput('')
  }

  const handleDelete = async (doc: DocumentSummary) => {
    if (!window.confirm(`Delete "${doc.title}" and purge its vectors from this tenant namespace?`)) {
      return
    }
    try {
      await api.deleteDocument(doc.id)
      onRefresh()
    } catch (err) {
      setFeedback({ type: 'error', msg: err instanceof Error ? err.message : 'Delete failed' })
    }
  }

  return (
    <div className="space-y-6">
      {/* Ingestion Pipeline Card */}
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
          <div>
            <h2 className="text-lg font-semibold text-white">Multi-Source Ingestion Pipeline</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Upload PDFs, sync Notion pages, or ingest SQL/CSV/JSON dumps with automatic metadata tagging.
            </p>
          </div>
          <div className="flex gap-1.5 rounded-lg bg-slate-950 p-1 border border-slate-800">
            <button
              type="button"
              onClick={() => setIngestTab('file')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
                ingestTab === 'file' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <FileUp className="w-3.5 h-3.5" /> PDF / File Upload
            </button>
            <button
              type="button"
              onClick={() => setIngestTab('notion')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
                ingestTab === 'notion' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <BookOpen className="w-3.5 h-3.5" /> Notion Page
            </button>
            <button
              type="button"
              onClick={() => setIngestTab('db')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
                ingestTab === 'db' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <Database className="w-3.5 h-3.5" /> DB Dump
            </button>
            <button
              type="button"
              onClick={() => setIngestTab('url')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
                ingestTab === 'url' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <Globe className="w-3.5 h-3.5" /> Web / Docs URL
            </button>
          </div>
        </div>

        {feedback && (
          <div
            className={`mb-4 p-3 rounded-lg text-xs flex items-center gap-2 ${
              feedback.type === 'success'
                ? 'bg-emerald-500/10 border border-emerald-500/30 text-emerald-300'
                : 'bg-rose-500/10 border border-rose-500/30 text-rose-300'
            }`}
          >
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            {feedback.msg}
          </div>
        )}

        {/* Shared Metadata Controls */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">Department</label>
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white"
            >
              <option value="Engineering">Engineering</option>
              <option value="Security & Compliance">Security &amp; Compliance</option>
              <option value="Finance">Finance</option>
              <option value="Data & Analytics">Data &amp; Analytics</option>
              <option value="Clinical Research">Clinical Research</option>
              <option value="Legal">Legal</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Confidentiality Level
            </label>
            <select
              value={confidentiality}
              onChange={(e) => setConfidentiality(e.target.value as typeof confidentiality)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white"
            >
              <option value="Public">Public</option>
              <option value="Internal">Internal</option>
              <option value="Confidential">Confidential</option>
              <option value="Restricted">Restricted</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Metadata Tags (comma-separated)
            </label>
            <input
              type="text"
              value={tags}
              onChange={(e) => setTags(e.target.value)}
              placeholder="soc2, q4-2026, runbook"
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
            />
          </div>
        </div>

        {ingestTab === 'file' && (
          <form onSubmit={handleFileUpload} className="space-y-4">
            <div className="grid md:grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-medium text-slate-400 mb-1">
                  Document Title (optional)
                </label>
                <input
                  type="text"
                  value={fileTitle}
                  onChange={(e) => setFileTitle(e.target.value)}
                  placeholder="Auto-derived from filename if blank"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-400 mb-1">
                  Select File (.pdf, .md, .txt, .sql, .csv, .json — max 15 MB)
                </label>
                <input
                  type="file"
                  required
                  accept=".pdf,.md,.txt,.html,.sql,.csv,.json"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                  className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-300 file:mr-3 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:bg-indigo-600 file:text-white cursor-pointer"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={submitting || !selectedFile}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            >
              {submitting ? 'Chunking & Embedding...' : 'Upload & Index Document'}
            </button>
          </form>
        )}

        {ingestTab === 'notion' && (
          <form onSubmit={handleNotionImport} className="space-y-3">
            <div className="grid md:grid-cols-2 gap-3">
              <input
                type="text"
                required
                value={notionTitle}
                onChange={(e) => setNotionTitle(e.target.value)}
                placeholder="Notion Page Title (e.g., Incident Response Playbook)"
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
              />
              <input
                type="url"
                value={notionUrl}
                onChange={(e) => setNotionUrl(e.target.value)}
                placeholder="Notion Page URL (optional)"
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
              />
            </div>
            <textarea
              required
              rows={4}
              value={notionContent}
              onChange={(e) => setNotionContent(e.target.value)}
              placeholder="Paste Notion Markdown, HTML, or JSON export content here..."
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500 font-mono"
            />
            <button
              type="submit"
              disabled={submitting}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            >
              {submitting ? 'Indexing Notion Page...' : 'Sync Notion Page to Vector Index'}
            </button>
          </form>
        )}

        {ingestTab === 'db' && (
          <form onSubmit={handleDbImport} className="space-y-3">
            <div className="grid md:grid-cols-2 gap-3">
              <input
                type="text"
                required
                value={dbTitle}
                onChange={(e) => setDbTitle(e.target.value)}
                placeholder="Dump Name (e.g., Q4 Billing Ledger Export)"
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
              />
              <select
                value={dbFormat}
                onChange={(e) => setDbFormat(e.target.value as 'sql' | 'csv' | 'json')}
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white"
              >
                <option value="sql">SQL Schema &amp; INSERT Dump (.sql)</option>
                <option value="csv">CSV Table Export (.csv)</option>
                <option value="json">JSON Records Dump (.json)</option>
              </select>
            </div>
            <textarea
              required
              rows={4}
              value={dbContent}
              onChange={(e) => setDbContent(e.target.value)}
              placeholder="Paste SQL CREATE/INSERT statements, CSV rows, or JSON array..."
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500 font-mono"
            />
            <button
              type="submit"
              disabled={submitting}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            >
              {submitting ? 'Parsing & Embedding...' : 'Ingest Database Dump'}
            </button>
          </form>
        )}

        {ingestTab === 'url' && (
          <form onSubmit={handleUrlImport} className="space-y-3">
            <div className="grid md:grid-cols-2 gap-3">
              <input
                type="url"
                required
                value={webUrl}
                onChange={(e) => setWebUrl(e.target.value)}
                placeholder="https://docs.yourcompany.com/api-guide (public HTTPS docs URL)"
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
              />
              <input
                type="text"
                value={webTitle}
                onChange={(e) => setWebTitle(e.target.value)}
                placeholder="Custom Title (optional — auto-extracted from page <title>)"
                className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white placeholder-slate-500"
              />
            </div>
            <p className="text-[11px] text-slate-400">
              SSRF-protected connector fetches public documentation/help pages, strips navigation chrome,
              indexes chunks, and enables 1-click re-sync when source docs change.
            </p>
            <button
              type="submit"
              disabled={submitting || !webUrl.trim()}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            >
              {submitting ? 'Fetching & Indexing URL...' : 'Fetch & Sync Web Page'}
            </button>
          </form>
        )}
      </div>

      {/* Indexed Documents Table */}
      <div className="rounded-2xl bg-slate-900/80 border border-slate-800 overflow-hidden">
        <div className="p-5 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">
            Tenant Knowledge Base ({documents.length} Documents)
          </h3>
          <span className="text-xs text-slate-400">
            Hard-isolated by <code className="text-emerald-400">tenant_id</code>
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-950/60 border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                <th className="py-3 px-4">Document</th>
                <th className="py-3 px-4">Source</th>
                <th className="py-3 px-4">Department</th>
                <th className="py-3 px-4">Clearance</th>
                <th className="py-3 px-4">Chunks</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70 text-xs">
              {documents.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-500">
                    No documents indexed yet in this tenant workspace. Upload a PDF, Notion page, or DB dump above.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-800/30 transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="font-medium text-white">{doc.title}</div>
                      <div className="text-[11px] text-slate-500 font-mono">{doc.filename}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 text-[11px] uppercase">
                        {doc.source_type === 'pdf' ? (
                          <FileText className="w-3 h-3" />
                        ) : doc.source_type === 'notion' ? (
                          <BookOpen className="w-3 h-3" />
                        ) : doc.source_type === 'web_url' ? (
                          <Globe className="w-3 h-3" />
                        ) : (
                          <Database className="w-3 h-3" />
                        )}
                        {doc.source_type}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">{doc.department}</td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2 py-0.5 rounded text-[11px] font-medium ${
                          doc.confidentiality === 'Restricted'
                            ? 'bg-rose-500/15 text-rose-300 border border-rose-500/30'
                            : doc.confidentiality === 'Confidential'
                              ? 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                              : 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                        }`}
                      >
                        {doc.confidentiality}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-mono text-slate-300">{doc.chunk_count}</td>
                    <td className="py-3.5 px-4 text-right">
                      <div className="inline-flex items-center gap-2">
                        {doc.source_type === 'web_url' && (
                          <button
                            type="button"
                            disabled={resyncingId === doc.id}
                            onClick={() => handleResync(doc)}
                            className="p-1.5 rounded-lg bg-slate-800 hover:bg-emerald-600 disabled:opacity-50 text-slate-300 hover:text-white transition-colors cursor-pointer"
                            title="Re-sync live web source"
                          >
                            <RefreshCw
                              className={`w-3.5 h-3.5 ${resyncingId === doc.id ? 'animate-spin' : ''}`}
                            />
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleInspect(doc)}
                          className="p-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600 text-slate-300 hover:text-white transition-colors cursor-pointer"
                          title="Inspect indexed chunks"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(doc)}
                          className="p-1.5 rounded-lg bg-slate-800 hover:bg-rose-600 text-slate-300 hover:text-white transition-colors cursor-pointer"
                          title="Delete document & vectors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Chunk Inspector Modal (Paginated for large documents) */}
      {inspectDoc && (
        <div
          className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4"
          onClick={handleCloseInspect}
        >
          <div
            className="bg-slate-900 border border-slate-700 rounded-2xl max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="p-5 border-b border-slate-800 flex items-center justify-between gap-3">
              <div className="min-w-0">
                <h4 className="text-sm font-semibold text-white truncate">{inspectDoc.title}</h4>
                <p className="text-xs text-slate-400 font-mono mt-0.5">
                  {inspectDoc.id} • {inspectDoc.chunk_count.toLocaleString()} chunks •{' '}
                  {inspectDoc.char_count.toLocaleString()} chars
                </p>
              </div>
              <button
                type="button"
                onClick={handleCloseInspect}
                className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white cursor-pointer shrink-0"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Search & Jump Controls */}
            <div className="px-5 py-3 border-b border-slate-800 bg-slate-950/60 flex flex-wrap items-center gap-2.5">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={chunkSearchInput}
                  onChange={(e) => setChunkSearchInput(e.target.value)}
                  placeholder="Search inside chunks..."
                  className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>
              {inspectDoc.chunk_count > CHUNKS_PER_PAGE && (
                <form onSubmit={handleJumpToChunk} className="flex items-center gap-1.5">
                  <input
                    type="number"
                    min={0}
                    max={Math.max(0, inspectDoc.chunk_count - 1)}
                    value={jumpChunkInput}
                    onChange={(e) => setJumpChunkInput(e.target.value)}
                    placeholder="Chunk #"
                    className="w-24 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 font-mono"
                  />
                  <button
                    type="submit"
                    className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600 text-xs font-medium text-slate-200 hover:text-white transition-colors cursor-pointer"
                  >
                    Jump
                  </button>
                </form>
              )}
              <span className="text-[11px] font-mono text-slate-400 ml-auto">
                {chunkTotal === 0
                  ? '0 matches'
                  : `Showing ${(chunkPage * CHUNKS_PER_PAGE + 1).toLocaleString()}–${Math.min(
                      (chunkPage + 1) * CHUNKS_PER_PAGE,
                      chunkTotal
                    ).toLocaleString()} of ${chunkTotal.toLocaleString()}`}
              </span>
            </div>

            <div ref={chunkListScrollRef} className="p-5 overflow-y-auto space-y-3 flex-1">
              {loadingChunks ? (
                <div className="py-10 text-center text-xs text-slate-400">
                  Loading chunks page {chunkPage + 1}...
                </div>
              ) : chunkError ? (
                <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-200 flex items-center justify-between gap-3">
                  <span>{chunkError}</span>
                  <button
                    type="button"
                    onClick={() => fetchChunkPage(inspectDoc, chunkPage, chunkSearchQuery)}
                    className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 text-white font-medium cursor-pointer shrink-0"
                  >
                    Retry
                  </button>
                </div>
              ) : chunks.length === 0 ? (
                <div className="py-10 text-center text-xs text-slate-500">
                  {chunkSearchQuery
                    ? `No chunks matched "${chunkSearchQuery}".`
                    : 'No chunks available for this document.'}
                </div>
              ) : (
                chunks.map((c) => {
                  const isLong = c.content.length > 2000
                  const isExpanded = !!expandedLongChunks[c.id]
                  const displayContent =
                    isLong && !isExpanded ? `${c.content.slice(0, 2000)}...` : c.content

                  return (
                    <div
                      key={c.id}
                      className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2 text-[11px] font-mono text-indigo-300 mb-2">
                        <span>
                          Chunk #{c.chunk_index} ({c.id})
                          {typeof c.metadata?.page_number === 'number' && (
                            <span className="ml-2 px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px]">
                              Page {c.metadata.page_number}
                            </span>
                          )}
                        </span>
                        <span className="shrink-0">{c.token_count} tokens</span>
                      </div>
                      <p className="text-slate-300 whitespace-pre-wrap break-words leading-relaxed">
                        {displayContent}
                      </p>
                      {isLong && (
                        <button
                          type="button"
                          onClick={() =>
                            setExpandedLongChunks((prev) => ({ ...prev, [c.id]: !isExpanded }))
                          }
                          className="mt-2 text-[11px] text-indigo-400 hover:text-indigo-300 font-medium cursor-pointer"
                        >
                          {isExpanded ? 'Show less' : `Show full chunk (${c.content.length.toLocaleString()} chars)`}
                        </button>
                      )}
                    </div>
                  )
                })
              )}
            </div>

            {/* Pagination Footer */}
            {totalChunkPages > 1 && (
              <div className="px-5 py-3 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between text-xs">
                <button
                  type="button"
                  disabled={chunkPage === 0 || loadingChunks}
                  onClick={() => setChunkPage((p) => Math.max(0, p - 1))}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 font-medium cursor-pointer"
                >
                  <ChevronLeft className="w-3.5 h-3.5" /> Previous
                </button>
                <span className="font-mono text-slate-400">
                  Page {(chunkPage + 1).toLocaleString()} / {totalChunkPages.toLocaleString()}
                </span>
                <button
                  type="button"
                  disabled={chunkPage >= totalChunkPages - 1 || loadingChunks}
                  onClick={() => setChunkPage((p) => Math.min(totalChunkPages - 1, p + 1))}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 font-medium cursor-pointer"
                >
                  Next <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

