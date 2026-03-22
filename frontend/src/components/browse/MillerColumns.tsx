import { useState, useCallback, useMemo, useRef, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../lib/api-client'
import { API } from '../../lib/constants'
import { useAuthStore } from '../../stores/auth-store'
import type { TreeNode } from '../../lib/tree-data'
import { getMillerLevels } from '../../lib/miller-logic'
import type { MillerItemData } from '../../lib/miller-logic'
import type { TopicListItem, QAPairItem, TopicDetail } from '../../types/api'
import { MillerColumn } from './MillerColumn'
import { MillerPreview } from './MillerPreview'

interface MillerColumnsProps {
  tree: TreeNode
  initialPath?: string[]
  onPathChange?: (path: string[]) => void
  onSelectTopic?: (topic: TopicListItem) => void
  onSelectQA?: (qa: QAPairItem, topic: TopicListItem) => void
}

export function MillerColumns({
  tree,
  initialPath,
  onPathChange,
  onSelectTopic,
  onSelectQA,
}: MillerColumnsProps) {
  const [selectedPath, setSelectedPath] = useState<string[]>(initialPath ?? [])
  const [selectedTopicId, setSelectedTopicId] = useState<string | null>(null)
  const [selectedTopic, setSelectedTopic] = useState<TopicListItem | null>(null)
  const [selectedQA, setSelectedQA] = useState<QAPairItem | null>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const clientId = useAuthStore((s) => s.clientId)

  // Sync selectedPath when initialPath changes (e.g. back button restoring state)
  useEffect(() => {
    if (initialPath && initialPath.length > 0) {
      setSelectedPath(initialPath)
    }
  }, [initialPath?.join(',')])

  const { data: topicDetail } = useQuery({
    queryKey: ['topic-detail', clientId, selectedTopicId],
    queryFn: () =>
      api.get<TopicDetail>(
        API.TOPIC_DETAIL(clientId, selectedTopicId!),
        'admin',
      ),
    enabled: !!selectedTopicId && !!clientId,
  })

  const levels = useMemo(
    () => getMillerLevels(tree, selectedPath),
    [tree, selectedPath],
  )

  const qaItems: MillerItemData[] | null = useMemo(() => {
    if (!selectedTopicId || !topicDetail) return null
    return topicDetail.qa_pairs.map((qa) => ({
      id: qa.id,
      label: qa.question,
      type: 'qa' as const,
      qaPair: qa,
    }))
  }, [selectedTopicId, topicDetail])

  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollLeft = containerRef.current.scrollWidth
    }
  }, [levels.length, qaItems])

  const handleSelect = useCallback(
    (levelIndex: number, item: MillerItemData) => {
      const next = selectedPath.slice(0, levelIndex)
      next.push(item.id)
      setSelectedPath(next)
      onPathChange?.(next)

      if (item.type === 'topic' && item.topic) {
        setSelectedTopicId(item.topic.id)
        setSelectedTopic(item.topic)
        setSelectedQA(null)
        onSelectTopic?.(item.topic)
      } else {
        setSelectedTopicId(null)
        setSelectedTopic(null)
        setSelectedQA(null)
      }
    },
    [selectedPath, onSelectTopic, onPathChange],
  )

  const handleQASelect = useCallback(
    (item: MillerItemData) => {
      if (item.qaPair && selectedTopic) {
        setSelectedQA(item.qaPair)
        onSelectQA?.(item.qaPair, selectedTopic)
      }
    },
    [selectedTopic, onSelectQA],
  )

  return (
    <div
      ref={containerRef}
      className="flex border border-gray-300 dark:border-gray-700 rounded-xl bg-white dark:bg-[#1e1e1e] h-full overflow-x-auto overflow-y-hidden"
    >
      {levels.map((level, i) => (
        <MillerColumn
          key={i}
          title={level.title}
          items={level.items}
          selectedId={selectedPath[i]}
          onSelect={(item) => handleSelect(i, item)}
        />
      ))}

      {qaItems && (
        <MillerColumn
          title={`${selectedTopic?.topic_name ?? 'Q&A'} (${qaItems.length})`}
          items={qaItems}
          selectedId={selectedQA?.id}
          onSelect={handleQASelect}
        />
      )}

      {selectedQA && selectedTopic && (
        <MillerPreview qaPair={selectedQA} topic={selectedTopic} />
      )}
    </div>
  )
}
