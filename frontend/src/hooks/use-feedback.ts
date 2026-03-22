import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useChatStore } from '../stores/chat-store'
import type { FeedbackResponse } from '../types/api'

export function useFeedback() {
  const updateFeedback = useChatStore((s) => s.updateFeedback)

  return useMutation({
    mutationFn: ({
      conversationId,
      rating,
    }: {
      conversationId: string
      rating: -1 | 1
    }) =>
      api.post<FeedbackResponse>(API.CHAT_FEEDBACK, {
        conversation_id: conversationId,
        rating,
      }),
    onSuccess: (data) => {
      updateFeedback(data.conversation_id, data.rating as -1 | 1)
    },
  })
}
