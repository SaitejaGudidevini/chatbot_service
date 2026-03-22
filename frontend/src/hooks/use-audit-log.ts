import { useQuery, keepPreviousData } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type { AuditLogResponse } from '../types/api'

export function useAuditLog(page: number, pageSize: number, enabled: boolean) {
  const clientId = useAuthStore((s) => s.clientId)

  return useQuery({
    queryKey: ['audit-log', clientId, page, pageSize],
    queryFn: () =>
      api.get<AuditLogResponse>(
        `${API.AUDIT_LOG(clientId)}?page=${page}&page_size=${pageSize}`,
        'admin',
      ),
    enabled: enabled && !!clientId,
    placeholderData: keepPreviousData,
    retry: false,
  })
}
