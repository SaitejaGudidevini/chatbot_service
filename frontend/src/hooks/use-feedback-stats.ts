import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import type { FeedbackStatsResponse } from '../types/api'

export function useFeedbackStats(enabled: boolean) {
  return useQuery({
    queryKey: ['feedback-stats'],
    queryFn: () => api.get<FeedbackStatsResponse>(API.FEEDBACK_STATS),
    enabled,
    retry: false,
  })
}
