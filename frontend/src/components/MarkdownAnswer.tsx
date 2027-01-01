import React from 'react'
import type { RetrievedChunk } from '../types'

interface MarkdownAnswerProps {
  content: string
  citations?: RetrievedChunk[]
  onCitationClick?: (citationId: number) => void
  compact?: boolean
}

// Matches **bold**, `code`, *italic*, or bracketed citations like [1] or [1, 2]
const INLINE_TOKEN_RE = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*|\[\d+(?:\s*,\s*\d+)*\])/g

function renderInline(
  text: string,
  citationMap: Map<number, RetrievedChunk>,
  onCitationClick?: (citationId: number) => void,
  compact?: boolean
): React.ReactNode[] {
  const parts = text.split(INLINE_TOKEN_RE)
  const nodes: React.ReactNode[] = []

  parts.forEach((part, idx) => {
    if (!part) return

    // **bold**
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      nodes.push(
        <strong key={`b-${idx}`} className="font-semibold text-white">
          {renderInline(part.slice(2, -2), citationMap, onCitationClick, compact)}
        </strong>
      )
      return
    }

    // `inline code`
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      nodes.push(
        <code
          key={`c-${idx}`}
          className="px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/70 text-indigo-200 font-mono text-[0.86em]"
        >
          {part.slice(1, -1)}
        </code>
      )
      return
    }

    // *italic*
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      nodes.push(
        <em key={`i-${idx}`} className="italic text-slate-200">
          {part.slice(1, -1)}
        </em>
      )
      return
    }

    // [1] or [1, 2] citation pills
    if (/^\[\d+(?:\s*,\s*\d+)*\]$/.test(part)) {
      const ids = part
        .slice(1, -1)
        .split(',')
        .map((s) => parseInt(s.trim(), 10))
        .filter((n) => !Number.isNaN(n))

      ids.forEach((cid, subIdx) => {
        const chunk = citationMap.get(cid)
        const tooltip = chunk
          ? `[${cid}] ${chunk.document_title} (${chunk.source_type.toUpperCase()} • ${chunk.department})`
          : `Source [${cid}]`

        const pillClass = compact
          ? 'inline-flex items-center justify-center mx-0.5 px-1 py-0 rounded bg-indigo-500/20 border border-indigo-400/40 text-indigo-200 font-mono text-[10px] font-semibold leading-tight align-baseline hover:bg-indigo-500/35 transition-colors'
          : 'inline-flex items-center justify-center mx-0.5 px-1.5 py-0.5 rounded-md bg-indigo-500/20 border border-indigo-400/40 text-indigo-200 font-mono text-[11px] font-semibold leading-none align-baseline hover:bg-indigo-500/35 transition-colors'

        if (onCitationClick) {
          nodes.push(
            <button
              key={`cit-${idx}-${subIdx}`}
              type="button"
              title={tooltip}
              onClick={() => onCitationClick(cid)}
              className={`${pillClass} cursor-pointer`}
            >
              {cid}
            </button>
          )
        } else {
          nodes.push(
            <span key={`cit-${idx}-${subIdx}`} title={tooltip} className={pillClass}>
              {cid}
            </span>
          )
        }
      })
      return
    }

    nodes.push(<React.Fragment key={`t-${idx}`}>{part}</React.Fragment>)
  })

  return nodes
}

export const MarkdownAnswer: React.FC<MarkdownAnswerProps> = ({
  content,
  citations,
  onCitationClick,
  compact = false,
}) => {
  const citationMap = new Map<number, RetrievedChunk>()
  if (citations) {
    for (const c of citations) {
      citationMap.set(c.citation_id, c)
    }
  }

  const normalized = content.replace(/\r\n?/g, '\n').trim()
  if (!normalized) return null

  const lines = normalized.split('\n')
  const blocks: React.ReactNode[] = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i]
    const trimmed = line.trim()

    if (!trimmed) {
      i++
      continue
    }

    // Fenced code block
    if (trimmed.startsWith('```')) {
      const codeLines: string[] = []
      i++
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i])
        i++
      }
      if (i < lines.length) i++ // skip closing fence
      blocks.push(
        <pre
          key={`code-${i}`}
          className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 text-indigo-200 font-mono text-xs overflow-x-auto leading-relaxed"
        >
          <code>{codeLines.join('\n')}</code>
        </pre>
      )
      continue
    }

    // Heading (#, ##, ###)
    const headingMatch = trimmed.match(/^(#{1,3})\s+(.+)$/)
    if (headingMatch) {
      const level = headingMatch[1].length
      const headingClass =
        level === 1
          ? compact
            ? 'text-xs font-bold text-white'
            : 'text-base font-bold text-white'
          : compact
            ? 'text-xs font-semibold text-white'
            : 'text-sm font-semibold text-white'
      blocks.push(
        <div key={`h-${i}`} className={`${headingClass} pt-1`}>
          {renderInline(headingMatch[2], citationMap, onCitationClick, compact)}
        </div>
      )
      i++
      continue
    }

    // Unordered list (-, *, •)
    if (/^[-*•]\s+/.test(trimmed)) {
      const items: string[] = []
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*•]\s+/, ''))
        i++
      }
      blocks.push(
        <ul key={`ul-${i}`} className={compact ? 'space-y-1 pl-0.5' : 'space-y-1.5 pl-0.5'}>
          {items.map((item, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="mt-2 w-1.5 h-1.5 rounded-full bg-indigo-400 shrink-0" />
              <span className="flex-1">
                {renderInline(item, citationMap, onCitationClick, compact)}
              </span>
            </li>
          ))}
        </ul>
      )
      continue
    }

    // Ordered list (1. , 2. )
    if (/^\d+\.\s+/.test(trimmed)) {
      const items: { num: string; text: string }[] = []
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        const m = lines[i].trim().match(/^(\d+)\.\s+(.+)$/)
        if (m) items.push({ num: m[1], text: m[2] })
        i++
      }
      blocks.push(
        <ol key={`ol-${i}`} className={compact ? 'space-y-1 pl-0.5' : 'space-y-1.5 pl-0.5'}>
          {items.map((item, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="font-mono text-indigo-300 font-semibold shrink-0 text-[0.9em] mt-0.5">
                {item.num}.
              </span>
              <span className="flex-1">
                {renderInline(item.text, citationMap, onCitationClick, compact)}
              </span>
            </li>
          ))}
        </ol>
      )
      continue
    }

    // Paragraph (coalesce consecutive plain lines)
    const paraLines: string[] = [trimmed]
    i++
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !lines[i].trim().startsWith('```') &&
      !/^#{1,3}\s+/.test(lines[i].trim()) &&
      !/^[-*•]\s+/.test(lines[i].trim()) &&
      !/^\d+\.\s+/.test(lines[i].trim())
    ) {
      paraLines.push(lines[i].trim())
      i++
    }

    blocks.push(
      <p key={`p-${i}`} className="leading-relaxed">
        {renderInline(paraLines.join(' '), citationMap, onCitationClick, compact)}
      </p>
    )
  }

  return <div className={compact ? 'space-y-2' : 'space-y-2.5'}>{blocks}</div>
}
