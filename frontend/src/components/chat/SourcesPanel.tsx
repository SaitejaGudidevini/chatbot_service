import { AnimatePresence, motion } from 'motion/react'
import { useNavigate } from 'react-router-dom'
import type { SourceCandidate } from '../../types/api'

interface SourcesPanelProps {
  sources: SourceCandidate[]
  open: boolean
}

function truncate(text: string, max: number) {
  return text.length > max ? text.substring(0, max) + '...' : text
}

export function SourcesPanel({ sources, open }: SourcesPanelProps) {
  const navigate = useNavigate()

  if (!sources.length) return null

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: 'auto', opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          transition={{ duration: 0.2 }}
          className="overflow-hidden relative"
        >
          <div className="mt-4 border border-[var(--border)] rounded-lg overflow-hidden">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-[var(--elevated)]">
                  <th className="px-3 py-2 text-left text-[var(--foreground-muted)] font-medium">Rank</th>
                  <th className="px-3 py-2 text-left text-[var(--foreground-muted)] font-medium">Similarity</th>
                  <th className="px-3 py-2 text-left text-[var(--foreground-muted)] font-medium">Snippet</th>
                  <th className="px-3 py-2 text-left text-[var(--foreground-muted)] font-medium">Topic</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((s) => (
                  <tr
                    key={s.qa_id}
                    className="border-t border-[var(--border)] hover:bg-[var(--elevated)]/50 transition-colors cursor-pointer"
                    onClick={() => navigate(`/app/editor?topic=${s.topic_id}&qa=${s.qa_id}`)}
                  >
                    <td className="px-3 py-2 text-[var(--foreground-muted)]">
                      #{s.rank}
                    </td>
                    <td className="px-3 py-2 text-[#2DD4BF] font-medium">
                      {(s.similarity * 100).toFixed(1)}%
                    </td>
                    <td className="px-3 py-2 text-[var(--foreground-secondary)] max-w-xs truncate">
                      {truncate(s.question, 80)}
                    </td>
                    <td className="px-3 py-2">
                      <span className="px-2 py-0.5 bg-[var(--surface)] rounded text-[var(--foreground-muted)] text-xs">
                        {s.source_topic || '\u2014'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
