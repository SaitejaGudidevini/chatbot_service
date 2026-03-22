import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import { buildTreeFromTopics } from '../lib/tree-data'
import { MillerColumns } from '../components/browse/MillerColumns'
import { LoadingSpinner } from '../components/ui/LoadingSpinner'
import type { TopicListItem } from '../types/api'

export function BrowsePage() {
  const clientId = useAuthStore((s) => s.clientId)

  const { data: topics, isLoading } = useQuery({
    queryKey: ['topics', clientId],
    queryFn: () =>
      api.get<TopicListItem[]>(API.TOPICS(clientId), 'admin'),
    enabled: !!clientId,
  })

  const tree = useMemo(
    () => (topics ? buildTreeFromTopics(topics) : null),
    [topics],
  )

  return (
    <div className="h-full flex flex-col">
      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <LoadingSpinner size="lg" />
        </div>
      ) : tree ? (
        <div className="flex-1 overflow-hidden">
          <MillerColumns tree={tree} />
        </div>
      ) : null}
    </div>
  )
}
