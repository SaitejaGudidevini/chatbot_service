import type { TreeNode } from './tree-data'
import type { TopicListItem, QAPairItem } from '../types/api'

export interface MillerItemData {
  id: string
  label: string
  type: 'root' | 'path' | 'topic' | 'qa'
  count?: number
  node?: TreeNode
  topic?: TopicListItem
  qaPair?: QAPairItem
}

export interface MillerLevel {
  title: string
  items: MillerItemData[]
}

function countTopics(node: TreeNode): number {
  let total = node.topics?.length ?? 0
  for (const child of node.children) {
    total += countTopics(child)
  }
  return total
}

function buildItems(node: TreeNode, isRootLevel: boolean): MillerItemData[] {
  const items: MillerItemData[] = []

  for (const child of node.children) {
    items.push({
      id: child.fullPath,
      label: child.name,
      type: isRootLevel ? 'root' : 'path',
      count: countTopics(child),
      node: child,
    })
  }

  if (node.topics) {
    for (const topic of node.topics) {
      items.push({
        id: topic.id,
        label: topic.topic_name,
        type: 'topic',
        count: topic.qa_count,
        topic,
      })
    }
  }

  return items
}

export function getMillerLevels(
  tree: TreeNode,
  selectedPath: string[],
): MillerLevel[] {
  const levels: MillerLevel[] = [
    { title: tree.name, items: buildItems(tree, true) },
  ]

  let currentNode = tree

  for (let i = 0; i < selectedPath.length; i++) {
    const selectedId = selectedPath[i]

    const childNode = currentNode.children.find(
      (c) => c.fullPath === selectedId,
    )
    if (childNode) {
      levels.push({
        title: childNode.name,
        items: buildItems(childNode, false),
      })
      currentNode = childNode
      continue
    }

    // Selected item is a topic — QA column handled by component
    if (currentNode.topics?.some((t) => t.id === selectedId)) {
      break
    }

    break
  }

  return levels
}
