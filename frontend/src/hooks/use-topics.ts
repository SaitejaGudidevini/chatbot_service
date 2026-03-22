import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type { TopicListItem } from '../types/api'

export function useTopics() {
  const clientId = useAuthStore((s) => s.clientId)

  return useQuery({
    queryKey: ['topics', clientId],
    queryFn: () => api.get<TopicListItem[]>(API.TOPICS(clientId), 'admin'),
    enabled: !!clientId,
  })
}
