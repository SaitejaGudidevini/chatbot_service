import { useState, useRef } from 'react'
import { Send, Sparkles } from 'lucide-react'

interface ChatInputProps {
  onSend: (question: string) => void
  disabled?: boolean
}

export function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const handleSend = () => {
    const q = value.trim()
    if (!q || disabled) return
    onSend(q)
    setValue('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setValue(e.target.value)
    const el = e.target
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 160) + 'px'
  }

  return (
    <div className="w-full max-w-3xl px-6 py-4 bg-[var(--surface)]/80 backdrop-blur-xl border-t border-[var(--border)]/50">
      <div className="flex items-end gap-3">
        <div className="flex-1 relative">
          <textarea
            ref={textareaRef}
            rows={1}
            value={value}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about your knowledge base..."
            className="w-full px-4 py-3 pr-12 bg-[var(--elevated)] rounded-lg border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--foreground-muted)] focus:outline-none focus:ring-2 focus:ring-[#6366F1]/50 focus:border-[#6366F1] resize-none transition-all text-sm"
          />
          <Sparkles className="absolute right-3 top-3 w-5 h-5 text-[#22D3EE] pointer-events-none" />
        </div>
        <button
          onClick={handleSend}
          disabled={disabled || !value.trim()}
          className="p-3 bg-[#6366F1] text-white rounded-lg hover:bg-[#6366F1]/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg shadow-[#6366F1]/20"
        >
          <Send className="w-5 h-5" />
        </button>
      </div>
    </div>
  )
}
