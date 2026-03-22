import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type { TopicSuggestionRequest, TopicSuggestionResponse } from '../types/api'

export function useSuggestTopic() {
  const clientId = useAuthStore((s) => s.clientId)

  return useMutation({
    mutationFn: (body: TopicSuggestionRequest) =>
      api.post<TopicSuggestionResponse>(API.SUGGEST_TOPIC(clientId), body, 'admin'),
  })
}
