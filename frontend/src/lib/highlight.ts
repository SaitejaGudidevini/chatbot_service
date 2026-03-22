const HTML_ENTITIES: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#039;',
}

export function escHtml(text: string): string {
  return text.replace(/[&<>"']/g, (ch) => HTML_ENTITIES[ch] ?? ch)
}

interface SemanticGroup {
  words: string[]
  patterns: RegExp[]
}

const semanticGroups: Record<string, SemanticGroup> = {
  contact: {
    words: ['phone', 'email', 'tel', 'call', 'reach', 'address', 'fax', 'mobile', 'cell'],
    patterns: [/[\w.-]+@[\w.-]+\.\w{2,}/gi, /\+?[\d\s().-]{7,20}/g, /\(\d{3}\)\s*\d{3}[-.]\d{4}/g],
  },
  email: {
    words: ['email', 'mail', 'e-mail'],
    patterns: [/[\w.-]+@[\w.-]+\.\w{2,}/gi],
  },
  phone: {
    words: ['phone', 'tel', 'call', 'mobile', 'cell', 'fax'],
    patterns: [/\+?[\d\s().-]{7,20}/g, /\(\d{3}\)\s*\d{3}[-.]\d{4}/g],
  },
  website: {
    words: ['website', 'url', 'link', 'site', 'web'],
    patterns: [/https?:\/\/[^\s<]+/gi],
  },
  price: {
    words: ['price', 'cost', 'fee', 'charge', 'rate', 'salary', 'pay', 'amount'],
    patterns: [/\$[\d,]+(?:\.\d{2})?/g, /\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:dollars|USD)/gi],
  },
  date: {
    words: ['date', 'when', 'deadline', 'schedule', 'time'],
    patterns: [
      /\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t)?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:,?\s*\d{4})?\b/gi,
      /\b\d{1,2}\/\d{1,2}\/\d{2,4}\b/g,
    ],
  },
  number: {
    words: ['number', 'count', 'total', 'quantity', 'how many'],
    patterns: [/\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\b/g],
  },
}

interface HighlightRange {
  start: number
  end: number
  type: 'word' | 'pattern'
}

export function smartHighlight(
  text: string,
  query: string,
  highlightTerms: string[],
): string {
  if (!query || !text) return escHtml(text)

  const safe = escHtml(text)

  const queryWords =
    highlightTerms.length > 0
      ? highlightTerms.map((w) => w.toLowerCase())
      : query
          .toLowerCase()
          .split(/\s+/)
          .filter((w) => w.length >= 2)

  const ranges: HighlightRange[] = []

  // 1. Highlight query/discovered words
  for (const word of queryWords) {
    const escaped = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const re = new RegExp('(?<![\\w])(' + escaped + ')(?![\\w])', 'gi')
    let match: RegExpExecArray | null
    while ((match = re.exec(safe)) !== null) {
      ranges.push({ start: match.index, end: match.index + match[0].length, type: 'word' })
    }
  }

  // 2. Detect semantic patterns based on query words
  for (const [key, group] of Object.entries(semanticGroups)) {
    const triggered = queryWords.some(
      (w) =>
        key.includes(w) ||
        w.includes(key) ||
        group.words.some((gw) => gw.includes(w) || w.includes(gw)),
    )
    if (triggered) {
      for (const pattern of group.patterns) {
        const re = new RegExp(pattern.source, pattern.flags)
        let match: RegExpExecArray | null
        while ((match = re.exec(safe)) !== null) {
          if (match[0].trim().length >= 3) {
            ranges.push({ start: match.index, end: match.index + match[0].length, type: 'pattern' })
          }
        }
      }
    }
  }

  if (ranges.length === 0) return safe

  // Merge overlapping ranges
  ranges.sort((a, b) => a.start - b.start || b.end - a.end)
  const merged: HighlightRange[] = [{ ...ranges[0]! }]
  for (let i = 1; i < ranges.length; i++) {
    const last = merged[merged.length - 1]!
    const cur = ranges[i]!
    if (cur.start <= last.end) {
      last.end = Math.max(last.end, cur.end)
      if (cur.type === 'pattern') last.type = 'pattern'
    } else {
      merged.push({ ...cur })
    }
  }

  // Build highlighted string
  let result = ''
  let pos = 0
  for (const r of merged) {
    result += safe.substring(pos, r.start)
    const cls =
      r.type === 'pattern'
        ? 'bg-purple-200/60 dark:bg-purple-800/40 rounded px-0.5'
        : 'bg-yellow-200/80 dark:bg-yellow-700/50 rounded px-0.5'
    result += '<span class="' + cls + '">' + safe.substring(r.start, r.end) + '</span>'
    pos = r.end
  }
  result += safe.substring(pos)
  return result
}
