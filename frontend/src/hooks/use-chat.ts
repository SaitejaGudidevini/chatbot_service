import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import { useChatStore } from '../stores/chat-store'
import type { ChatResponse } from '../types/api'

export function useChat() {
  const sessionId = useAuthStore((s) => s.sessionId)
  const appendMessage = useChatStore((s) => s.appendMessage)

  return useMutation({
    mutationFn: (question: string) =>
      api.post<ChatResponse>(API.CHAT, {
        question,
        session_id: sessionId,
        include_sources: true,
      }),
    onMutate: (question) => {
      appendMessage({
        id: `user-${Date.now()}`,
        role: 'user',
        text: question,
      })
    },
    onSuccess: (data) => {
      appendMessage({
        id: `bot-${Date.now()}`,
        role: 'bot',
        text: data.answer,
        confidence: data.confidence,
        conversationId: data.conversation_id,
        sourceTopic: data.source_topic,
        sourceUrl: data.source_url,
        matchedQaId: data.matched_qa_id,
        matchedTopicId: data.matched_topic_id,
        sources: data.sources,
        feedback: null,
      })
    },
    onError: (err) => {
      appendMessage({
        id: `error-${Date.now()}`,
        role: 'bot',
        text: `Error: ${err.message}`,
      })
    },
  })
}
