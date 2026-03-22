import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type { TopicDetail } from '../types/api'

export function useTopicDetail(topicId: string | null) {
  const clientId = useAuthStore((s) => s.clientId)

  return useQuery({
    queryKey: ['topic-detail', clientId, topicId],
    queryFn: () => api.get<TopicDetail>(API.TOPIC_DETAIL(clientId, topicId!), 'admin'),
    enabled: !!clientId && !!topicId,
  })
}
