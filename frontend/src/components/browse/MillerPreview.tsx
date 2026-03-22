import { Edit2 } from 'lucide-react'
import type { QAPairItem, TopicListItem } from '../../types/api'

interface MillerPreviewProps {
  qaPair: QAPairItem
  topic: TopicListItem
}

export function MillerPreview({ qaPair, topic }: MillerPreviewProps) {

  const statusColor = qaPair.review_status === 'approved' ? '#22C55E'
    : qaPair.review_status === 'rejected' ? '#EF4444'
    : '#F59E0B'

  const statusLabel = qaPair.review_status === 'approved' ? 'Published'
    : qaPair.review_status === 'rejected' ? 'Rejected'
    : 'Draft'

  return (
    <div className="flex-1 bg-[var(--background)] overflow-auto p-8">
      <div className="max-w-3xl mx-auto">
        {/* Q&A Card */}
        <div className="bg-[var(--surface)] rounded-xl border-l-4 border-[#6366F1] p-6 shadow-lg">
          <div className="flex items-start justify-between gap-4">
            <h2 className="text-lg font-semibold text-[var(--foreground)] flex-1">
              {qaPair.question}
            </h2>
            <a
              href={`/app/editor?topic=${topic.id}&qa=${qaPair.id}`}
              className="px-4 py-2 bg-[#6366F1] text-white rounded-lg text-sm font-medium flex items-center gap-2 hover:bg-[#6366F1]/90 shadow-lg shadow-[#6366F1]/20 transition-all shrink-0"
            >
              <Edit2 className="w-4 h-4" />
              Edit
            </a>
          </div>

          <p className="mt-4 text-sm text-[var(--foreground-secondary)] leading-relaxed whitespace-pre-wrap">
            {qaPair.answer}
          </p>

          <div className="mt-6 pt-6 border-t border-[var(--border)] flex items-center gap-2 text-xs text-[var(--foreground-muted)]">
            <span
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: statusColor }}
            />
            <span>{statusLabel}</span>
          </div>
        </div>

        {/* Related Topics */}
        {topic.semantic_path && (
          <div className="mt-8">
            <h3 className="text-sm font-semibold text-[var(--foreground)] mb-3">Related Topics</h3>
            <div className="flex flex-wrap gap-2">
              {topic.semantic_path.split('/').filter(Boolean).map((segment) => (
                <span
                  key={segment}
                  className="px-3 py-1.5 bg-[var(--surface)] rounded-lg text-xs text-[var(--foreground-secondary)] border border-[var(--border)]"
                >
                  {segment}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
