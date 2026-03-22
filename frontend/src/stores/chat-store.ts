import { create } from 'zustand'
import type { ChatResponse } from '../types/api'

export interface ChatMessage {
  id: string
  role: 'user' | 'bot'
  text: string
  confidence?: number
  conversationId?: string | null
  sourceTopic?: string | null
  sourceUrl?: string | null
  matchedQaId?: string | null
  matchedTopicId?: string | null
  sources?: ChatResponse['sources']
  feedback?: -1 | 1 | null
}

interface ChatState {
  messages: ChatMessage[]
  appendMessage: (msg: ChatMessage) => void
  updateFeedback: (conversationId: string, rating: -1 | 1) => void
  clearMessages: () => void
}

export const useChatStore = create<ChatState>()((set) => ({
  messages: [
    {
      id: 'welcome',
      role: 'bot',
      text: 'Hello! Ask me anything.',
    },
  ],
  appendMessage: (msg) =>
    set((state) => ({ messages: [...state.messages, msg] })),
  updateFeedback: (conversationId, rating) =>
    set((state) => ({
      messages: state.messages.map((m) =>
        m.conversationId === conversationId ? { ...m, feedback: rating } : m,
      ),
    })),
  clearMessages: () =>
    set({
      messages: [
        {
          id: 'welcome',
          role: 'bot',
          text: 'Hello! Ask me anything.',
        },
      ],
    }),
}))
