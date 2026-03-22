import { ThumbsUp, ThumbsDown } from 'lucide-react'
import { useFeedback } from '../../hooks/use-feedback'

interface FeedbackButtonsProps {
  conversationId: string
  currentFeedback: -1 | 1 | null | undefined
}

export function FeedbackButtons({ conversationId, currentFeedback }: FeedbackButtonsProps) {
  const feedbackMutation = useFeedback()

  const handleClick = (rating: -1 | 1) => {
    feedbackMutation.mutate({ conversationId, rating })
  }

  return (
    <div className="flex items-center gap-2 relative">
      <button
        onClick={() => handleClick(1)}
        className={`p-1.5 rounded hover:bg-[var(--elevated)] transition-colors group ${
          currentFeedback === 1 ? 'text-[#22C55E]' : 'text-[var(--foreground-muted)]'
        }`}
        title="Helpful"
      >
        <ThumbsUp className="w-4 h-4 group-hover:text-[#22C55E] transition-colors" />
      </button>
      <button
        onClick={() => handleClick(-1)}
        className={`p-1.5 rounded hover:bg-[var(--elevated)] transition-colors group ${
          currentFeedback === -1 ? 'text-[#EF4444]' : 'text-[var(--foreground-muted)]'
        }`}
        title="Not helpful"
      >
        <ThumbsDown className="w-4 h-4 group-hover:text-[#EF4444] transition-colors" />
      </button>
    </div>
  )
}
