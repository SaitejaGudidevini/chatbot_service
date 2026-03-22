import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type {
  ArchivedItemsResponse,
  BulkRestoreRequest,
  BulkRestoreResponse,
} from '../types/api'

export function useArchived(enabled: boolean) {
  const clientId = useAuthStore((s) => s.clientId)

  return useQuery({
    queryKey: ['archived', clientId],
    queryFn: () => api.get<ArchivedItemsResponse>(API.ARCHIVED(clientId), 'admin'),
    enabled: !!clientId && enabled,
  })
}

export function useBulkRestore() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: (body: BulkRestoreRequest) =>
      api.post<BulkRestoreResponse>(API.BULK_RESTORE(clientId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['archived'] })
      qc.invalidateQueries({ queryKey: ['topics'] })
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
    },
  })
}
