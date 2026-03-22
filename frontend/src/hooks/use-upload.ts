import { useQuery, useMutation } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import type { UploadStartResponse, UploadStatusResponse } from '../types/api'

export function useUpload() {
  return useMutation({
    mutationFn: ({ clientId, file }: { clientId: string; file: File }) =>
      api.upload<UploadStartResponse>(API.UPLOAD(clientId), file, 'admin'),
  })
}

export function useUploadStatus(jobId: string | null) {
  return useQuery({
    queryKey: ['upload-status', jobId],
    queryFn: () => api.get<UploadStatusResponse>(API.UPLOAD_STATUS(jobId!), 'admin'),
    enabled: jobId !== null,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (status === 'complete' || status === 'failed') return false
      return 1500
    },
  })
}
