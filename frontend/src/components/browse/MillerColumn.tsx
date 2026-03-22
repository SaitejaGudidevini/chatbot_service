import { ChevronRight, FileText, Folder } from 'lucide-react'
import type { MillerItemData } from '../../lib/miller-logic'

const accentByType: Record<MillerItemData['type'], { bg: string; text: string; border?: string }> = {
  root: { bg: 'bg-[#6366F1]/10', text: 'text-[#6366F1]' },
  path: { bg: 'bg-[#22D3EE]/10', text: 'text-[#22D3EE]' },
  topic: { bg: 'bg-[#6366F1]/10', text: 'text-[#6366F1]' },
  qa: { bg: 'bg-[#2DD4BF]/10', text: 'text-[#2DD4BF]', border: 'border-l-2 border-[#2DD4BF]' },
}

interface MillerColumnProps {
  title: string
  items: MillerItemData[]
  selectedId?: string
  onSelect: (item: MillerItemData) => void
}

export function MillerColumn({
  title,
  items,
  selectedId,
  onSelect,
}: MillerColumnProps) {
  return (
    <div className="min-w-[260px] flex-[1_0_260px] bg-[var(--surface)] border-r border-[var(--border)]/50 last:border-r-0 flex flex-col overflow-hidden">
      <div className="p-4 border-b border-[var(--border)]/50">
        <span className="text-sm font-semibold text-[var(--foreground)]">{title}</span>
      </div>
      <div className="flex-1 overflow-y-auto p-2">
        {items.map((item) => {
          const isSelected = item.id === selectedId
          const isPath = item.type === 'path' || item.type === 'root'
          const isQA = item.type === 'qa'
          const isTopic = item.type === 'topic'
          const accent = accentByType[item.type]

          return (
            <button
              key={item.id}
              onClick={() => onSelect(item)}
              className={`w-full text-left px-3 py-2.5 rounded-lg mb-1 transition-all flex items-center justify-between group ${
                isSelected
                  ? `${accent.bg} ${accent.text} ${accent.border ?? ''}`
                  : 'text-[var(--foreground)] hover:bg-[var(--elevated)]'
              }`}
            >
              <div className="flex items-start gap-2.5 min-w-0 flex-1">
                {/* Icon by type */}
                {isPath && (
                  <Folder className={`w-4 h-4 mt-0.5 flex-shrink-0 ${isSelected ? '' : 'text-[#22D3EE]/70'}`} />
                )}
                {isTopic && (
                  <div className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${isSelected ? 'bg-current' : 'bg-[#6366F1]'}`} />
                )}
                {isQA && (
                  <FileText className={`w-4 h-4 mt-0.5 flex-shrink-0 ${isSelected ? '' : 'text-[var(--foreground-muted)]'}`} />
                )}

                <div className="min-w-0 flex-1">
                  <span className="text-sm block">{item.label}</span>
                  {isPath && item.count != null && item.count > 0 && (
                    <span className={`text-xs ${isSelected ? 'opacity-70' : 'text-[var(--foreground-muted)]'}`}>
                      {item.count} {item.count === 1 ? 'subtopic' : 'subtopics'}
                    </span>
                  )}
                  {isTopic && item.count != null && item.count > 0 && (
                    <span className={`text-xs ${isSelected ? 'opacity-70' : 'text-[var(--foreground-muted)]'}`}>
                      {item.count} Q&As
                    </span>
                  )}
                </div>
              </div>

              {/* Chevron for drillable items */}
              {(isPath || isTopic) && (
                <ChevronRight className={`w-4 h-4 flex-shrink-0 transition-opacity ${
                  isSelected ? 'opacity-70' : 'opacity-0 group-hover:opacity-100'
                }`} />
              )}
            </button>
          )
        })}
      </div>
    </div>
  )
}
