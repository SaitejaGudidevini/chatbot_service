import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'motion/react'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { FeedbackButtons } from './FeedbackButtons'
import { SourcesPanel } from './SourcesPanel'
import type { ChatMessage as ChatMessageType } from '../../stores/chat-store'

function linkify(text: string) {
  return text.replace(
    /(https?:\/\/[^\s<]+)/g,
    '<a href="$1" target="_blank" class="text-[#6366F1] underline">$1</a>',
  )
}

function ConfidencePill({ score }: { score: number }) {
  const pct = Math.round(score * 100)
  let colors: string
  if (pct >= 85) {
    colors = 'bg-[#22C55E]/10 border-[#22C55E]/30 text-[#22C55E]'
  } else if (pct >= 50) {
    colors = 'bg-[#F59E0B]/10 border-[#F59E0B]/30 text-[#F59E0B]'
  } else {
    colors = 'bg-[#EF4444]/10 border-[#EF4444]/30 text-[#EF4444]'
  }
  return (
    <span className={`px-3 py-1 rounded-full border text-xs font-medium ${colors}`}>
      {pct}% confidence
    </span>
  )
}

export function ChatMessage({ msg }: { msg: ChatMessageType }) {
  const navigate = useNavigate()
  const [sourcesOpen, setSourcesOpen] = useState(false)

  if (msg.role === 'user') {
    return (
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex justify-end"
      >
        <div className="max-w-[80%] px-5 py-3 bg-[#6366F1] text-white rounded-2xl rounded-tr-sm shadow-lg shadow-[#6366F1]/10">
          <p className="text-sm">{msg.text}</p>
        </div>
      </motion.div>
    )
  }

  const hasSources = msg.sources && msg.sources.length > 0

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex justify-start"
    >
      <div className="max-w-[85%] bg-[var(--surface)] rounded-2xl rounded-tl-sm border border-[var(--border)]/50 p-5 space-y-4 shadow-lg relative overflow-hidden">
        {/* Ambient cyan glow */}
        <div className="absolute -top-20 -left-20 w-40 h-40 bg-[#22D3EE]/5 rounded-full blur-3xl pointer-events-none" />

        {/* Answer text */}
        <div
          className="text-sm text-[var(--foreground)] leading-relaxed relative"
          dangerouslySetInnerHTML={{ __html: linkify(msg.text) }}
        />

        {/* Metadata row */}
        {msg.confidence !== undefined && (
          <div className="flex items-center gap-3 flex-wrap relative">
            <ConfidencePill score={msg.confidence} />

            {msg.sourceTopic && (
              <span className="px-3 py-1 bg-[var(--elevated)] rounded-full text-xs text-[var(--foreground-secondary)] border border-[var(--border)]">
                {msg.sourceTopic}
              </span>
            )}

            {hasSources && (
              <button
                onClick={() => setSourcesOpen(!sourcesOpen)}
                className="px-3 py-1 bg-[#2DD4BF]/10 hover:bg-[#2DD4BF]/20 text-[#2DD4BF] rounded-full text-xs font-medium flex items-center gap-1 border border-[#2DD4BF]/30 transition-colors"
              >
                Sources ({msg.sources!.length})
                {sourcesOpen ? (
                  <ChevronUp className="w-3.5 h-3.5" />
                ) : (
                  <ChevronDown className="w-3.5 h-3.5" />
                )}
              </button>
            )}

            {msg.matchedQaId && msg.matchedTopicId && (
              <button
                onClick={() => navigate(`/app/editor?topic=${msg.matchedTopicId}&qa=${msg.matchedQaId}`)}
                className="px-3 py-1 bg-[var(--elevated)] rounded-full text-xs text-[var(--foreground-secondary)] border border-[var(--border)] hover:text-[var(--foreground)] transition-colors"
              >
                Edit
              </button>
            )}
          </div>
        )}

        {/* Expandable sources table */}
        {hasSources && (
          <SourcesPanel sources={msg.sources!} open={sourcesOpen} />
        )}

        {/* Disclaimer */}
        <p className="text-xs italic text-[var(--foreground-muted)] relative">
          This response is AI-generated. Always verify critical information with qualified professionals.
        </p>

        {/* Feedback buttons */}
        {msg.conversationId && (
          <FeedbackButtons
            conversationId={msg.conversationId}
            currentFeedback={msg.feedback}
          />
        )}
      </div>
    </motion.div>
  )
}
