import type { TopicListItem, QAPairItem } from '../types/api'

export interface TreeNode {
  name: string
  fullPath: string
  children: TreeNode[]
  topics?: TopicListItem[]
  qaPairs?: QAPairItem[]
}

/**
 * Strip URL prefix from semantic_path and split into meaningful segments.
 * Paths look like: "https://www.syrahealth.com/Home//About Us//Careers"
 * We strip everything up to and including the first path component after the domain,
 * then split on "//" (the actual separator).
 */
function normalizePath(path: string): string[] {
  // Strip URL scheme + domain: "https://www.syrahealth.com/Home//X" → "Home//X"
  let cleaned = path.replace(/^https?:\/\/[^/]+\//, '')

  // Split on "//" which is the real segment separator in these paths
  const segments = cleaned.split('//').map((s) => s.replace(/^\/|\/$/g, '').trim()).filter(Boolean)

  return segments
}

export function getPathSegments(path: string): string[] {
  return normalizePath(path)
}

export function buildTreeFromTopics(topics: TopicListItem[]): TreeNode {
  const root: TreeNode = {
    name: 'Home',
    fullPath: '/',
    children: [],
    topics: [],
  }

  for (const topic of topics) {
    if (!topic.semantic_path || topic.semantic_path === '__unsorted__') {
      root.topics!.push(topic)
      continue
    }

    const segments = normalizePath(topic.semantic_path)

    // Skip if path resolved to nothing meaningful
    if (segments.length === 0) {
      root.topics!.push(topic)
      continue
    }

    // Skip the first segment if it's "Home" (redundant with root node)
    const startIdx = segments[0]?.toLowerCase() === 'home' ? 1 : 0

    let current = root
    for (let i = startIdx; i < segments.length; i++) {
      const segment = segments[i]!
      const fullPath = '/' + segments.slice(startIdx, i + 1).join('/')

      let existing = current.children.find((c) => c.fullPath === fullPath)
      if (!existing) {
        existing = {
          name: segment,
          fullPath,
          children: [],
          topics: [],
        }
        current.children.push(existing)
      }
      current = existing
    }

    current.topics!.push(topic)
  }

  const sortNode = (node: TreeNode) => {
    node.children.sort((a, b) => a.name.localeCompare(b.name))
    node.topics?.sort((a, b) => a.topic_name.localeCompare(b.topic_name))
    node.children.forEach(sortNode)
  }
  sortNode(root)

  return root
}
