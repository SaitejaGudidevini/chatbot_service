import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type { SemanticSearchResponse } from '../types/api'

export function useSemanticSearch() {
  const clientId = useAuthStore((s) => s.clientId)

  return useMutation({
    mutationFn: (query: string) =>
      api.post<SemanticSearchResponse>(
        `${API.SEMANTIC_SEARCH(clientId)}?q=${encodeURIComponent(query)}`,
        undefined,
        'admin',
      ),
  })
}
