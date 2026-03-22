import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import type { ClientListItem, ClientResponse } from '../types/api'

export function useClients() {
  return useQuery({
    queryKey: ['clients'],
    queryFn: () => api.get<ClientListItem[]>(API.CLIENTS, 'admin'),
  })
}

export function useCreateClient() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (name: string) =>
      api.post<ClientResponse>(API.CLIENTS, { name }, 'admin'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clients'] })
    },
  })
}
