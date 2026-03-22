import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import type { HealthResponse } from '../types/api'

export function useHealth(enabled: boolean) {
  return useQuery({
    queryKey: ['health'],
    queryFn: () => api.get<HealthResponse>(API.HEALTH, 'client'),
    enabled,
    retry: false,
  })
}
