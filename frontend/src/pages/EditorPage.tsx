import { useState, useEffect, useCallback, useRef, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { motion, AnimatePresence } from 'motion/react'
import { Edit2, Trash2, Plus, Search, Archive, Tag, X, ChevronLeft } from 'lucide-react'
import { useTopics } from '../hooks/use-topics'
import { useTopicDetail } from '../hooks/use-topic-detail'
import { useSemanticSearch } from '../hooks/use-semantic-search'
import { useEditQA, useUpdateQAReview, useUpdateTopicStatus, useBulkArchive, useCreateQA, useMarkReviewed } from '../hooks/use-qa-mutations'
import { useSuggestTopic } from '../hooks/use-suggest-topic'
import { useArchived, useBulkRestore } from '../hooks/use-archived'
import { useEditorStore } from '../stores/editor-store'
import { ConfidenceBadge } from '../components/ui/Badge'
import { LoadingSpinner } from '../components/ui/LoadingSpinner'
import { toast } from '../components/ui/Toast'
import { smartHighlight, escHtml } from '../lib/highlight'
import { buildTreeFromTopics } from '../lib/tree-data'
import { MillerColumns } from '../components/browse/MillerColumns'
import type { TopicListItem, QAPairItem, SemanticSearchResponse, TopicSuggestionItem, ArchivedQAPairItem } from '../types/api'

// ── Preview item shape ──
interface PreviewItem {
  topicId: string
  topicName: string
  qaId: string
  question: string
  answerPreview: string
  similarity: number
}

// ── Topic color palette ──
const TOPIC_COLORS = ['#6366F1', '#22D3EE', '#2DD4BF', '#F59E0B', '#22C55E', '#EF4444', '#A78BFA', '#F472B6']
function topicColor(index: number) {
  return TOPIC_COLORS[index % TOPIC_COLORS.length]!
}

// ── Topic Sidebar Item ──
function TopicItem({ topic, isActive, index, onClick }: { topic: TopicListItem; isActive: boolean; index: number; onClick: () => void }) {
  const color = topicColor(index)
  const isUnsorted = topic.topic_name === '__unsorted__'

  return (
    <button
      onClick={onClick}
      className={`w-full text-left px-4 py-3 rounded-lg transition-all relative group ${
        isActive
          ? 'bg-[var(--elevated)] text-[var(--foreground)]'
          : 'text-[var(--foreground-secondary)] hover:bg-[var(--elevated)]/50 hover:text-[var(--foreground)]'
      }`}
    >
      {isActive && (
        <div
          className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-8 rounded-r"
          style={{ backgroundColor: color }}
        />
      )}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: color }} />
          <span className="text-sm font-medium truncate">{isUnsorted ? 'Unsorted' : topic.topic_name}</span>
        </div>
        <span className="text-xs text-[var(--foreground-muted)] flex-shrink-0">{topic.qa_count}</span>
      </div>
    </button>
  )
}

// ── QA Card ──
function QACard({
  qa,
  isSelected,
  isEditing,
  onToggleSelect,
  onStartEdit,
  onCancelEdit,
  onSaveEdit,
  onDelete,
  onApprove,
  highlightQuery,
  highlightTerms,
}: {
  qa: QAPairItem
  isSelected: boolean
  isEditing: boolean
  onToggleSelect: () => void
  onStartEdit: () => void
  onCancelEdit: () => void
  onSaveEdit: (q: string, a: string) => void
  onDelete: () => void
  onApprove: () => void
  highlightQuery: string
  highlightTerms: string[]
}) {
  const [editQ, setEditQ] = useState(qa.question)
  const [editA, setEditA] = useState(qa.answer)

  useEffect(() => {
    if (isEditing) { setEditQ(qa.question); setEditA(qa.answer) }
  }, [isEditing, qa.question, qa.answer])

  const cardRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (isEditing && cardRef.current) {
      cardRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [isEditing])

  return (
    <motion.div
      ref={cardRef}
      layout
      className={`rounded-lg transition-all ${
        isEditing
          ? 'bg-[#6366F1]/5 border-2 border-[#6366F1]/50 shadow-lg shadow-[#6366F1]/20 ring-2 ring-[#6366F1]/30'
          : isSelected
            ? 'bg-[var(--surface)] border border-[var(--border)]/50 ring-2 ring-[#6366F1]/50'
            : 'bg-[var(--surface)] border border-[var(--border)]/50'
      }`}
    >
      <div className="p-4">
        <div className="flex items-start gap-3">
          <input
            type="checkbox"
            checked={isSelected}
            onChange={onToggleSelect}
            className="mt-1 w-4 h-4 rounded border-[var(--border)] text-[#6366F1] focus:ring-[#6366F1] focus:ring-offset-0 cursor-pointer"
          />
          <div className="flex-1 min-w-0">
            {isEditing ? (
              <div className="space-y-3">
                <div>
                  <label className="text-xs font-medium text-[var(--foreground-secondary)] mb-1 block">Question</label>
                  <input
                    type="text"
                    value={editQ}
                    onChange={(e) => setEditQ(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--elevated)] rounded-lg border border-[var(--border)] text-sm text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-[var(--foreground-secondary)] mb-1 block">Answer</label>
                  <textarea
                    rows={3}
                    value={editA}
                    onChange={(e) => setEditA(e.target.value)}
                    className="w-full px-3 py-2 bg-[var(--elevated)] rounded-lg border border-[var(--border)] text-sm text-[var(--foreground)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all resize-y"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => onSaveEdit(editQ, editA)}
                    className="px-3 py-1.5 bg-[#22C55E] text-white rounded-lg text-xs font-medium hover:bg-[#22C55E]/90 transition-all"
                  >
                    Save
                  </button>
                  <button
                    onClick={onCancelEdit}
                    className="px-3 py-1.5 bg-[var(--elevated)] text-[var(--foreground-secondary)] rounded-lg text-xs font-medium hover:bg-[var(--border)] transition-all"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div className="flex items-start justify-between gap-2">
                  <div
                    className="text-sm font-medium text-[var(--foreground)]"
                    dangerouslySetInnerHTML={{ __html: highlightQuery ? smartHighlight(qa.question, highlightQuery, highlightTerms) : escHtml(qa.question) }}
                  />
                  {qa.review_status !== 'approved' && (
                    <button
                      onClick={(e) => { e.stopPropagation(); onApprove() }}
                      className="px-2.5 py-0.5 bg-[#22C55E]/10 text-[#22C55E] text-xs rounded-full border border-[#22C55E]/30 flex-shrink-0 hover:bg-[#22C55E]/20 transition-colors font-medium"
                    >
                      Approve
                    </button>
                  )}
                </div>
                <div
                  className="text-xs text-[var(--foreground-secondary)] mb-3 mt-1 leading-relaxed"
                  dangerouslySetInnerHTML={{ __html: highlightQuery ? smartHighlight(qa.answer, highlightQuery, highlightTerms) : escHtml(qa.answer) }}
                />
                <div className="flex items-center justify-end">
                  <div className="flex items-center gap-1">
                    <button
                      onClick={onStartEdit}
                      className="p-1.5 rounded hover:bg-[var(--elevated)] transition-colors group"
                    >
                      <Edit2 className="w-4 h-4 text-[var(--foreground-muted)] group-hover:text-[#6366F1]" />
                    </button>
                    <button
                      onClick={onDelete}
                      className="p-1.5 rounded hover:bg-[var(--elevated)] transition-colors group"
                    >
                      <Trash2 className="w-4 h-4 text-[var(--foreground-muted)] group-hover:text-[#EF4444]" />
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </motion.div>
  )
}

// ── Search Results ──
function SearchResults({
  data,
  onNavigateToTopic,
  onPreviewClick,
}: {
  data: SemanticSearchResponse
  onNavigateToTopic: (topicId: string, qaId?: string) => void
  onPreviewClick: (topicId: string, qaId: string, globalIndex: number) => void
}) {
  const [selectedQAs, setSelectedQAs] = useState<Set<string>>(new Set())
  const bulkArchive = useBulkArchive()

  const toggleQA = (id: string) => {
    setSelectedQAs((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id); else next.add(id)
      return next
    })
  }

  const toggleAll = (checked: boolean) => {
    if (checked) {
      const all = data.results.flatMap((g) => g.matches.map((m) => m.qa_id))
      setSelectedQAs(new Set(all))
    } else {
      setSelectedQAs(new Set())
    }
  }

  const archiveSelected = () => {
    if (selectedQAs.size === 0) return
    bulkArchive.mutate(
      { topic_ids: [], qa_pair_ids: Array.from(selectedQAs) },
      { onSuccess: (d) => { toast(d.message); setSelectedQAs(new Set()) } },
    )
  }

  return (
    <div>
      <div className="flex items-center gap-3 p-3 bg-[var(--elevated)] rounded-lg mb-3 sticky top-0 z-[5]">
        <label className="flex items-center gap-1.5 cursor-pointer text-sm text-[var(--foreground-secondary)]">
          <input
            type="checkbox"
            checked={selectedQAs.size > 0 && selectedQAs.size === data.results.reduce((a, g) => a + g.matches.length, 0)}
            onChange={(e) => toggleAll(e.target.checked)}
          />
          Select All
        </label>
        {selectedQAs.size > 0 && (
          <>
            <span className="text-xs text-[var(--foreground-muted)]">{selectedQAs.size} selected</span>
            <button onClick={archiveSelected} className="ml-auto px-3 py-1.5 text-xs bg-[#EF4444] text-white rounded-lg font-medium hover:bg-[#EF4444]/90 transition-all">
              Archive Selected
            </button>
          </>
        )}
      </div>

      {(() => {
        let globalIdx = 0
        return data.results.map((group) => (
          <div key={group.topic_id} className="mb-4">
            <div className="font-semibold px-4 py-2.5 bg-[var(--elevated)] rounded-lg flex justify-between items-center">
              <span className="flex items-center gap-2">
                <span className="cursor-pointer text-sm text-[var(--foreground)] hover:text-[#6366F1] transition-colors" onClick={() => onNavigateToTopic(group.topic_id)}>{group.topic_name}</span>
                <ConfidenceBadge score={group.confidence} />
              </span>
              <span className="text-xs text-[var(--foreground-muted)]">{group.matches.length} QA pair{group.matches.length !== 1 ? 's' : ''}</span>
            </div>
            <div>
              {group.matches.map((m) => {
                const idx = globalIdx++
                return (
                  <div
                    key={m.qa_id}
                    className="flex items-start gap-2 px-4 py-2.5 border-l-[3px] border-[var(--border)] hover:border-[#6366F1] hover:bg-[var(--elevated)]/50 ml-3 my-1 rounded-r-lg cursor-pointer transition-all"
                  >
                    <input
                      type="checkbox"
                      checked={selectedQAs.has(m.qa_id)}
                      onChange={() => toggleQA(m.qa_id)}
                      onClick={(e) => e.stopPropagation()}
                      className="mt-1 flex-shrink-0"
                    />
                    <div className="flex-1 min-w-0" onClick={() => onPreviewClick(group.topic_id, m.qa_id, idx)}>
                      <div
                        className="font-medium text-sm text-[var(--foreground)]"
                        dangerouslySetInnerHTML={{ __html: smartHighlight(m.question, data.query, data.highlight_terms) }}
                      />
                      <div
                        className="text-xs text-[var(--foreground-secondary)] mt-0.5"
                        dangerouslySetInnerHTML={{ __html: smartHighlight(m.answer_preview, data.query, data.highlight_terms) }}
                      />
                    </div>
                    <span className={`text-[11px] font-semibold flex-shrink-0 ${
                      m.similarity >= 0.7 ? 'text-[#22C55E]' : m.similarity >= 0.4 ? 'text-[#F59E0B]' : 'text-[#EF4444]'
                    }`}>
                      {Math.round(m.similarity * 100)}%
                    </span>
                  </div>
                )
              })}
            </div>
          </div>
        ))
      })()}
    </div>
  )
}

// ── Smart Add Modal ──
function SmartAddModal({ onClose, topics }: { onClose: () => void; topics: TopicListItem[] }) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [suggestions, setSuggestions] = useState<TopicSuggestionItem[]>([])
  const [unsortedId, setUnsortedId] = useState<string | null>(null)
  const [showBrowser, setShowBrowser] = useState(false)
  const suggestTopic = useSuggestTopic()
  const createQA = useCreateQA()
  const debounceRef = useRef<ReturnType<typeof setTimeout>>(undefined)

  const fetchSuggestions = useCallback((q: string) => {
    if (q.length < 3) { setSuggestions([]); return }
    suggestTopic.mutate({ question: q, answer: answer || undefined }, {
      onSuccess: (data) => { setSuggestions(data.suggestions); setUnsortedId(data.unsorted_topic_id) },
    })
  }, [answer, suggestTopic])

  const handleQuestionChange = (val: string) => {
    setQuestion(val)
    clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => fetchSuggestions(val), 600)
  }

  const saveToTopic = (topicId: string) => {
    if (!question.trim() || !answer.trim()) { toast('Question and answer required', 'error'); return }
    createQA.mutate(
      { topicId, body: { question: question.trim(), answer: answer.trim() } },
      { onSuccess: () => { toast('Q&A pair added!'); onClose() } },
    )
  }

  return (
    <div className="fixed inset-0 bg-black/50 z-[200] flex items-center justify-center" onClick={onClose}>
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="bg-[var(--surface)] rounded-xl w-[90%] max-w-[680px] max-h-[85vh] overflow-y-auto shadow-2xl border border-[var(--border)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-between items-center px-6 pt-5 pb-3 border-b border-[var(--border)]/50">
          <h3 className="text-lg font-semibold text-[var(--foreground)]">Add New Q&A Pair</h3>
          <button onClick={onClose} className="p-2 rounded-lg hover:bg-[var(--elevated)] transition-colors">
            <X className="w-4 h-4 text-[var(--foreground-muted)]" />
          </button>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="text-xs font-medium text-[var(--foreground-secondary)] mb-1 block">Question</label>
            <input
              value={question}
              onChange={(e) => handleQuestionChange(e.target.value)}
              placeholder="Type your question to find matching topics..."
              className="w-full px-3 py-2 bg-[var(--elevated)] border border-[var(--border)] rounded-lg text-sm text-[var(--foreground)] placeholder:text-[var(--foreground-muted)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-[var(--foreground-secondary)] mb-1 block">Answer</label>
            <textarea
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type the answer..."
              className="w-full px-3 py-2 bg-[var(--elevated)] border border-[var(--border)] rounded-lg text-sm text-[var(--foreground)] placeholder:text-[var(--foreground-muted)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all h-20 resize-y"
            />
          </div>

          {suggestions.length === 0 && !suggestTopic.isPending && (
            <div className="text-xs text-[var(--foreground-muted)] bg-[var(--elevated)] p-3 rounded-lg flex items-center gap-1.5">
              <Search className="w-3.5 h-3.5" /> Type a question above - AI will suggest the best topics
            </div>
          )}

          {suggestTopic.isPending && (
            <div className="flex items-center gap-2 text-xs text-[var(--foreground-muted)] p-3">
              <LoadingSpinner size="sm" /> Finding matching topics...
            </div>
          )}

          {suggestions.map((s) => (
            <div
              key={s.topic_id}
              onClick={() => saveToTopic(s.topic_id)}
              className="p-3 border border-[var(--border)] rounded-lg cursor-pointer hover:border-[#6366F1] hover:bg-[var(--elevated)]/50 transition-all"
            >
              <div className="font-medium text-sm text-[var(--foreground)]">{s.topic_name}</div>
              {s.semantic_path && <div className="text-xs text-[var(--foreground-muted)] mt-0.5">{s.semantic_path}</div>}
              <div className="text-xs text-[var(--foreground-secondary)] mt-1 italic">Best match: {s.top_match_question}</div>
              <div className="h-1 bg-[var(--border)] rounded mt-1.5">
                <div className="h-full rounded bg-[#6366F1]" style={{ width: `${Math.round(s.confidence * 100)}%` }} />
              </div>
            </div>
          ))}

          <div className="flex gap-2 items-center flex-wrap mt-3">
            <span className="text-xs text-[var(--foreground-muted)]">Or choose manually:</span>
            <button onClick={() => setShowBrowser(!showBrowser)} className="px-3 py-1.5 text-xs bg-[var(--elevated)] text-[var(--foreground-secondary)] rounded-lg hover:bg-[var(--border)] transition-all">
              Browse Topics
            </button>
            {unsortedId && (
              <button onClick={() => saveToTopic(unsortedId)} className="px-3 py-1.5 text-xs bg-[var(--elevated)] text-[var(--foreground-secondary)] rounded-lg hover:bg-[var(--border)] transition-all">
                Save to Unsorted
              </button>
            )}
          </div>

          {showBrowser && (
            <div className="border border-[var(--border)] rounded-lg max-h-[200px] overflow-y-auto mt-2">
              {topics.map((t) => (
                <div
                  key={t.id}
                  onClick={() => saveToTopic(t.id)}
                  className="px-3 py-2 cursor-pointer hover:bg-[var(--elevated)] border-b border-[var(--border)]/50 text-sm text-[var(--foreground)]"
                >
                  {t.topic_name} <span className="text-xs text-[var(--foreground-muted)]">({t.qa_count})</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </motion.div>
    </div>
  )
}

// ── Archived View ──
function ArchivedView() {
  const { data, isLoading } = useArchived(true)
  const bulkRestore = useBulkRestore()
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())

  const toggleId = (id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id); else next.add(id)
      return next
    })
  }

  const restoreSelected = () => {
    bulkRestore.mutate(
      { qa_pair_ids: Array.from(selectedIds) },
      { onSuccess: (d) => { toast(d.message); setSelectedIds(new Set()) } },
    )
  }

  if (isLoading) return <div className="flex justify-center p-8"><LoadingSpinner /></div>
  if (!data || data.total === 0) return <p className="text-[var(--foreground-muted)] text-center p-8">No archived items</p>

  const grouped = new Map<string, { name: string; items: ArchivedQAPairItem[] }>()
  for (const item of data.items) {
    const existing = grouped.get(item.topic_id)
    if (existing) existing.items.push(item)
    else grouped.set(item.topic_id, { name: item.topic_name, items: [item] })
  }

  return (
    <div>
      {selectedIds.size > 0 && (
        <div className="flex items-center gap-3 p-3 bg-[var(--elevated)] rounded-lg mb-3 sticky top-0 z-[5]">
          <span className="text-xs text-[var(--foreground-muted)]">{selectedIds.size} selected</span>
          <button onClick={restoreSelected} className="px-3 py-1.5 text-xs bg-[#22C55E] text-white rounded-lg font-medium hover:bg-[#22C55E]/90 transition-all">
            Restore Selected
          </button>
        </div>
      )}
      {Array.from(grouped.entries()).map(([topicId, group]) => (
        <div key={topicId} className="mb-4">
          <div className="font-semibold text-sm px-4 py-2.5 bg-[var(--elevated)] rounded-lg text-[var(--foreground)]">{group.name}</div>
          {group.items.map((item) => (
            <div key={item.id} className="flex items-start gap-2 px-4 py-2.5 ml-3 border-l-2 border-[var(--border)] my-1 hover:bg-[var(--elevated)]/50 transition-all rounded-r-lg">
              <input type="checkbox" checked={selectedIds.has(item.id)} onChange={() => toggleId(item.id)} className="mt-1" />
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm text-[var(--foreground)]">{item.question}</div>
                <div className="text-xs text-[var(--foreground-secondary)] mt-0.5 line-clamp-2">{item.answer}</div>
              </div>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

// ── QA Preview Sliding Panel ──
function QAPreviewPanel({
  data,
  currentIndex,
  query,
  highlightTerms,
  onClose,
  onNav,
  onGoToTopic,
}: {
  data: PreviewItem[]
  currentIndex: number
  query: string
  highlightTerms: string[]
  onClose: () => void
  onNav: (idx: number) => void
  onGoToTopic: (topicId: string) => void
}) {
  const item = data[currentIndex]
  const { data: topicDetail } = useTopicDetail(item?.topicId ?? null)

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', handleKey)
    return () => document.removeEventListener('keydown', handleKey)
  }, [onClose])

  if (!item) return null

  // Get full answer from topic detail if available
  const fullAnswer = topicDetail?.qa_pairs.find((q) => q.id === item.qaId)?.answer
  const displayAnswer = fullAnswer ?? item.answerPreview

  return (
    <>
      {/* Backdrop */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 bg-black/30 z-40"
        onClick={onClose}
      />
      <motion.div
        initial={{ x: 460 }}
        animate={{ x: 0 }}
        exit={{ x: 460 }}
        className="fixed inset-y-0 right-0 w-[460px] bg-[var(--surface)] shadow-2xl border-l border-[var(--border)] z-50 flex flex-col"
      >
      <div className="flex items-center justify-between px-4 py-3 border-b border-[var(--border)]/50">
        <span className="text-sm font-semibold text-[var(--foreground)]">QA Preview</span>
        <div className="flex items-center gap-2">
          <span className="text-xs text-[var(--foreground-muted)]">{currentIndex + 1} of {data.length}</span>
          <button disabled={currentIndex === 0} onClick={() => onNav(currentIndex - 1)} className="p-1.5 rounded-lg hover:bg-[var(--elevated)] disabled:opacity-30 transition-colors">
            <ChevronLeft className="w-4 h-4 text-[var(--foreground-secondary)]" />
          </button>
          <button disabled={currentIndex === data.length - 1} onClick={() => onNav(currentIndex + 1)} className="p-1.5 rounded-lg hover:bg-[var(--elevated)] disabled:opacity-30 transition-colors">
            <ChevronLeft className="w-4 h-4 text-[var(--foreground-secondary)] rotate-180" />
          </button>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-[var(--elevated)] transition-colors">
            <X className="w-4 h-4 text-[var(--foreground-muted)]" />
          </button>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto p-5 space-y-4">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-[#6366F1]">{item.topicName}</span>
          <ConfidenceBadge score={item.similarity} />
        </div>
        <div>
          <label className="text-xs font-medium text-[var(--foreground-muted)] uppercase tracking-wide">Question</label>
          <div className="text-sm mt-1 text-[var(--foreground)]" dangerouslySetInnerHTML={{ __html: smartHighlight(item.question, query, highlightTerms) }} />
        </div>
        <div>
          <label className="text-xs font-medium text-[var(--foreground-muted)] uppercase tracking-wide">Answer</label>
          <div className="text-sm text-[var(--foreground-secondary)] mt-1 whitespace-pre-wrap leading-relaxed" dangerouslySetInnerHTML={{ __html: smartHighlight(displayAnswer, query, highlightTerms) }} />
        </div>
      </div>
      <div className="border-t border-[var(--border)]/50 px-5 py-3">
        <button
          onClick={() => onGoToTopic(item.topicId)}
          className="w-full py-2.5 text-sm font-medium text-[#6366F1] bg-[#6366F1]/10 rounded-lg hover:bg-[#6366F1]/20 transition-all border border-[#6366F1]/30"
        >
          Go to Topic Page
        </button>
      </div>
    </motion.div>
    </>
  )
}

// ── Miller Columns default view ──
function EditorMillerView({ topics, onSelectTopic }: { topics: TopicListItem[]; onSelectTopic: (id: string) => void }) {
  const tree = useMemo(() => buildTreeFromTopics(topics), [topics])
  const millerPath = useEditorStore((s) => s.millerPath)
  const setMillerPath = useEditorStore((s) => s.setMillerPath)

  if (topics.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-[var(--foreground-muted)]">
        No topics loaded
      </div>
    )
  }

  return (
    <div className="h-full overflow-hidden">
      <MillerColumns
        key={millerPath.join(',')}
        tree={tree}
        initialPath={millerPath}
        onPathChange={setMillerPath}
        onSelectTopic={(topic) => onSelectTopic(topic.id)}
      />
    </div>
  )
}

// ── Main Editor Page ──
export function EditorPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const selectedTopicId = searchParams.get('topic')
  const [showSmartAdd, setShowSmartAdd] = useState(false)
  const [showArchived, setShowArchived] = useState(false)
  const [previewData, setPreviewData] = useState<PreviewItem[]>([])
  const [previewIndex, setPreviewIndex] = useState(0)

  const { sidebarCollapsed, toggleSidebar, selectedQAIds, toggleQASelection, clearSelection, editingQAId, setEditingQAId, searchQuery, setSearchQuery, searchActive, setSearchActive, highlightTerms, setHighlightTerms } = useEditorStore()

  const { data: topics, isLoading: topicsLoading } = useTopics()
  const { data: topicDetail, isLoading: detailLoading } = useTopicDetail(selectedTopicId)
  const semanticSearch = useSemanticSearch()
  const editQA = useEditQA()
  const approveQA = useUpdateQAReview()
  const updateStatus = useUpdateTopicStatus()
  const bulkArchive = useBulkArchive()
  const markReviewed = useMarkReviewed()

  const searchTimerRef = useRef<ReturnType<typeof setTimeout>>(undefined)
  const searchInputRef = useRef<HTMLInputElement>(null)

  // Deep link from Chat -> Editor
  useEffect(() => {
    const qaParam = searchParams.get('qa')
    if (qaParam && selectedTopicId) {
      setEditingQAId(qaParam)
    }
  }, [searchParams, selectedTopicId, setEditingQAId])

  const handleSearch = useCallback((q: string) => {
    setSearchQuery(q)
    clearTimeout(searchTimerRef.current)
    if (q.length < 2) {
      if (searchActive) { setSearchActive(false); setHighlightTerms([]) }
      return
    }
    searchTimerRef.current = setTimeout(() => {
      semanticSearch.mutate(q, {
        onSuccess: (data) => {
          setSearchActive(true)
          setHighlightTerms(data.highlight_terms)
        },
      })
    }, 500)
  }, [searchActive, setSearchActive, setSearchQuery, setHighlightTerms, semanticSearch])

  const clearSearch = () => {
    setSearchQuery('')
    setSearchActive(false)
    setHighlightTerms([])
    if (searchInputRef.current) searchInputRef.current.value = ''
  }

  const handleTopicSelect = (topicId: string) => {
    setSearchParams({ topic: topicId })
    clearSelection()
    setEditingQAId(null)
    if (searchActive) clearSearch()
  }

  const handleBackToMiller = () => {
    const current = useEditorStore.getState().millerPath
    if (current.length > 0) {
      useEditorStore.getState().setMillerPath(current.slice(0, -1))
    }
    setSearchParams({})
    clearSelection()
    setEditingQAId(null)
  }

  const handlePreviewClick = (_topicId: string, _qaId: string, globalIndex: number) => {
    if (!semanticSearch.data) return
    const flat = semanticSearch.data.results.flatMap((g) =>
      g.matches.map((m) => ({
        topicId: g.topic_id,
        topicName: g.topic_name,
        qaId: m.qa_id,
        question: m.question,
        answerPreview: m.answer_preview,
        similarity: m.similarity,
      })),
    )
    setPreviewData(flat)
    setPreviewIndex(globalIndex)
  }

  const goToTopicFromPreview = (topicId: string) => {
    setPreviewData([])
    clearSearch()
    handleTopicSelect(topicId)
  }

  const handleSaveEdit = (qaId: string, question: string, answer: string) => {
    editQA.mutate(
      { qaId, body: { new_question: question, new_answer: answer } },
      {
        onSuccess: (d) => {
          toast(d.re_embedded ? 'Saved & re-embedded' : 'Saved (content unchanged)')
          setEditingQAId(null)
        },
      },
    )
  }

  const handleDeleteQA = (qaId: string) => {
    bulkArchive.mutate(
      { topic_ids: [], qa_pair_ids: [qaId] },
      { onSuccess: (d) => toast(d.message) },
    )
  }

  const handleDeleteSelected = () => {
    if (selectedQAIds.size === 0) return
    bulkArchive.mutate(
      { topic_ids: [], qa_pair_ids: Array.from(selectedQAIds) },
      { onSuccess: (d) => { toast(d.message); clearSelection() } },
    )
  }

  // Archived view
  if (showArchived) {
    return (
      <div className="flex h-full">
        {/* Sidebar stays visible */}
        <div className={`bg-[var(--surface)] border-r border-[var(--border)]/50 flex flex-col transition-all ${sidebarCollapsed ? 'w-0 overflow-hidden' : 'w-80'}`}>
          <div className="p-6 border-b border-[var(--border)]/50">
            <h2 className="text-lg font-semibold text-[var(--foreground)]">Topics</h2>
            <p className="text-xs text-[var(--foreground-secondary)]">Organize your knowledge base</p>
          </div>
        </div>
        {/* Workspace */}
        <div className="flex-1 flex flex-col">
          <div className="px-6 py-4 border-b border-[var(--border)]/50 bg-[var(--surface)]">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <button onClick={() => setShowArchived(false)} className="p-1.5 rounded-lg hover:bg-[var(--elevated)] transition-colors">
                  <ChevronLeft className="w-5 h-5 text-[var(--foreground-secondary)]" />
                </button>
                <h2 className="text-lg font-semibold text-[var(--foreground)]">Archived Items</h2>
              </div>
            </div>
          </div>
          <div className="flex-1 overflow-auto p-6">
            <ArchivedView />
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex h-full relative">
      {/* ─── Topics Sidebar ─── */}
      <div className={`bg-[var(--surface)] border-r border-[var(--border)]/50 flex flex-col transition-all ${sidebarCollapsed ? 'w-0 overflow-hidden' : 'w-80'}`}>
        <div className="p-6 border-b border-[var(--border)]/50 flex-shrink-0">
          <h2 className="text-lg font-semibold text-[var(--foreground)]">Topics</h2>
          <p className="text-xs text-[var(--foreground-secondary)] mt-0.5">Organize your knowledge base</p>
        </div>
        <div className="flex-1 overflow-auto p-4 space-y-2">
          {topicsLoading ? (
            <div className="flex justify-center p-4"><LoadingSpinner size="sm" /></div>
          ) : (
            topics?.map((t, i) => (
              <TopicItem
                key={t.id}
                topic={t}
                index={i}
                isActive={t.id === selectedTopicId}
                onClick={() => handleTopicSelect(t.id)}
              />
            ))
          )}
        </div>
      </div>

      {/* ─── Q&A Workspace ─── */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Workspace Header */}
        <div className="px-6 py-4 border-b border-[var(--border)]/50 bg-[var(--surface)] flex-shrink-0">
          {/* Row 1: title + actions */}
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              {sidebarCollapsed && (
                <button
                  onClick={toggleSidebar}
                  className="p-1.5 rounded-lg hover:bg-[var(--elevated)] transition-colors text-[var(--foreground-secondary)]"
                  title="Show sidebar"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className="w-5 h-5">
                    <rect x="3" y="3" width="18" height="18" rx="2" /><line x1="9" y1="3" x2="9" y2="21" />
                  </svg>
                </button>
              )}
              {!sidebarCollapsed && (
                <button
                  onClick={toggleSidebar}
                  className="p-1.5 rounded-lg hover:bg-[var(--elevated)] transition-colors text-[var(--foreground-secondary)]"
                  title="Hide sidebar"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className="w-5 h-5">
                    <rect x="3" y="3" width="18" height="18" rx="2" /><line x1="9" y1="3" x2="9" y2="21" />
                  </svg>
                </button>
              )}
              {selectedTopicId && topicDetail ? (
                <div className="flex items-center gap-2">
                  <button
                    onClick={handleBackToMiller}
                    className="p-1.5 rounded-lg hover:bg-[var(--elevated)] transition-colors"
                    title="Back to topics"
                  >
                    <ChevronLeft className="w-5 h-5 text-[var(--foreground-secondary)]" />
                  </button>
                  <div>
                    <h2 className="text-lg font-semibold text-[var(--foreground)]">{topicDetail.topic_name}</h2>
                    {topicDetail.original_url && (
                      <a href={topicDetail.original_url} target="_blank" rel="noopener noreferrer" className="text-xs text-[#6366F1] hover:underline">{topicDetail.original_url}</a>
                    )}
                  </div>
                  <span className="text-xs text-[var(--foreground-secondary)] ml-1">{topicDetail.qa_pairs.length} pairs</span>
                </div>
              ) : (
                <h2 className="text-lg font-semibold text-[var(--foreground)]">Q&A Editor</h2>
              )}
            </div>
            <div className="flex items-center gap-2">
              {selectedTopicId && topicDetail && (
                <>
                  <select
                    value={topicDetail.status}
                    onChange={(e) => updateStatus.mutate({ topicId: topicDetail.id, body: { status: e.target.value as 'draft' | 'published' | 'archived' } })}
                    className="text-xs px-2.5 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--elevated)] text-[var(--foreground-secondary)] font-medium cursor-pointer focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50"
                  >
                    <option value="published">Published</option>
                    <option value="draft">Draft</option>
                    <option value="archived">Archived</option>
                  </select>
                  <button
                    onClick={() => markReviewed.mutate(topicDetail.id, { onSuccess: () => toast('Marked as reviewed') })}
                    className="px-3 py-1.5 text-xs bg-[var(--elevated)] text-[var(--foreground-secondary)] rounded-lg hover:bg-[var(--border)] transition-all"
                  >
                    Mark Reviewed
                  </button>
                </>
              )}
              <button
                onClick={() => setShowArchived(!showArchived)}
                className={`px-3 py-1.5 text-xs rounded-lg flex items-center gap-2 transition-all ${
                  showArchived
                    ? 'bg-[#6366F1]/10 text-[#6366F1] border border-[#6366F1]/30'
                    : 'bg-[var(--elevated)] text-[var(--foreground-secondary)] hover:bg-[var(--border)]'
                }`}
              >
                <Archive className="w-3.5 h-3.5" />
                Archived
              </button>
              <button
                onClick={() => setShowSmartAdd(true)}
                className="px-4 py-2 bg-[#6366F1] text-white rounded-lg flex items-center gap-2 hover:bg-[#6366F1]/90 transition-all shadow-lg shadow-[#6366F1]/20 text-sm font-medium"
              >
                <Plus className="w-4 h-4" />
                Add Q&A
              </button>
            </div>
          </div>
          {/* Row 2: search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[var(--foreground-muted)]" />
            <input
              ref={searchInputRef}
              type="text"
              defaultValue={searchQuery}
              onChange={(e) => handleSearch(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Escape') clearSearch() }}
              placeholder="Search questions or answers..."
              className="w-full pl-10 pr-4 py-2 bg-[var(--elevated)] rounded-lg border border-[var(--border)] text-sm text-[var(--foreground)] placeholder:text-[var(--foreground-muted)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] transition-all"
            />
            {searchActive && (
              <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-2">
                <span className="text-xs text-[var(--foreground-muted)]">
                  {semanticSearch.data?.total_matches ?? 0} match{(semanticSearch.data?.total_matches ?? 0) !== 1 ? 'es' : ''}
                </span>
                <button onClick={clearSearch} className="p-0.5 rounded hover:bg-[var(--border)] transition-colors">
                  <X className="w-3.5 h-3.5 text-[var(--foreground-muted)]" />
                </button>
              </div>
            )}
            {semanticSearch.isPending && (
              <div className="absolute right-3 top-1/2 -translate-y-1/2">
                <LoadingSpinner size="sm" />
              </div>
            )}
          </div>
        </div>

        {/* ─── Content Area ─── */}
        {searchActive && semanticSearch.data ? (
          <div className="flex-1 overflow-y-auto p-6">
            <SearchResults
              data={semanticSearch.data}
              onNavigateToTopic={(topicId, qaId) => {
                clearSearch()
                setSearchParams(qaId ? { topic: topicId, qa: qaId } : { topic: topicId })
                if (qaId) setEditingQAId(qaId)
              }}
              onPreviewClick={handlePreviewClick}
            />
          </div>
        ) : selectedTopicId && topicDetail ? (
          <div className="flex-1 overflow-y-auto p-6 space-y-3">
            {detailLoading ? (
              <div className="flex items-center justify-center h-full"><LoadingSpinner /></div>
            ) : (
              topicDetail.qa_pairs.map((qa) => (
                <QACard
                  key={qa.id}
                  qa={qa}
                  isSelected={selectedQAIds.has(qa.id)}
                  isEditing={editingQAId === qa.id}
                  onToggleSelect={() => toggleQASelection(qa.id)}
                  onStartEdit={() => setEditingQAId(qa.id)}
                  onCancelEdit={() => setEditingQAId(null)}
                  onSaveEdit={(q, a) => handleSaveEdit(qa.id, q, a)}
                  onDelete={() => handleDeleteQA(qa.id)}
                  onApprove={() => approveQA.mutate({ qaId: qa.id, body: { review_status: 'approved' } }, { onSuccess: () => toast('Approved') })}
                  highlightQuery=""
                  highlightTerms={[]}
                />
              ))
            )}
          </div>
        ) : selectedTopicId && detailLoading ? (
          <div className="flex-1 flex items-center justify-center">
            <LoadingSpinner />
          </div>
        ) : (
          <EditorMillerView topics={topics ?? []} onSelectTopic={handleTopicSelect} />
        )}
      </div>

      {/* ─── Bulk Action Bar ─── */}
      <AnimatePresence>
        {selectedQAIds.size > 0 && (
          <motion.div
            initial={{ y: 100, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 100, opacity: 0 }}
            className="absolute bottom-6 left-1/2 -translate-x-1/2 bg-[var(--surface)] border border-[var(--border)] rounded-xl shadow-2xl px-6 py-4 flex items-center gap-4 z-30"
          >
            <span className="text-sm font-medium text-[var(--foreground)]">{selectedQAIds.size} selected</span>
            <button
              onClick={handleDeleteSelected}
              className="px-4 py-2 bg-[#EF4444] text-white rounded-lg text-sm font-medium flex items-center gap-2 hover:bg-[#EF4444]/90 transition-all"
            >
              <Archive className="w-4 h-4" />
              Archive
            </button>
            <button
              className="px-4 py-2 bg-[var(--elevated)] text-[var(--foreground)] rounded-lg text-sm font-medium flex items-center gap-2 hover:bg-[var(--border)] transition-all"
            >
              <Tag className="w-4 h-4" />
              Change Topic
            </button>
            <button
              onClick={clearSelection}
              className="p-2 rounded-lg hover:bg-[var(--elevated)] transition-colors"
            >
              <X className="w-4 h-4 text-[var(--foreground-muted)]" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ─── QA Preview Panel ─── */}
      <AnimatePresence>
        {previewData.length > 0 && (
          <QAPreviewPanel
            data={previewData}
            currentIndex={previewIndex}
            query={searchQuery}
            highlightTerms={highlightTerms}
            onClose={() => setPreviewData([])}
            onNav={setPreviewIndex}
            onGoToTopic={goToTopicFromPreview}
          />
        )}
      </AnimatePresence>

      {/* ─── Smart Add Modal ─── */}
      <AnimatePresence>
        {showSmartAdd && <SmartAddModal onClose={() => setShowSmartAdd(false)} topics={topics ?? []} />}
      </AnimatePresence>
    </div>
  )
}
