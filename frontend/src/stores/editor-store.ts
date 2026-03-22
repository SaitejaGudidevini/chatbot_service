import { create } from 'zustand'

interface EditorState {
  sidebarCollapsed: boolean
  toggleSidebar: () => void

  selectedQAIds: Set<string>
  toggleQASelection: (id: string) => void
  clearSelection: () => void
  selectAll: (ids: string[]) => void

  editingQAId: string | null
  setEditingQAId: (id: string | null) => void

  searchQuery: string
  setSearchQuery: (q: string) => void

  searchActive: boolean
  setSearchActive: (b: boolean) => void

  highlightTerms: string[]
  setHighlightTerms: (terms: string[]) => void

  millerPath: string[]
  setMillerPath: (path: string[]) => void
}

export const useEditorStore = create<EditorState>()((set) => ({
  sidebarCollapsed: true,
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),

  selectedQAIds: new Set<string>(),
  toggleQASelection: (id) =>
    set((s) => {
      const next = new Set(s.selectedQAIds)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return { selectedQAIds: next }
    }),
  clearSelection: () => set({ selectedQAIds: new Set<string>() }),
  selectAll: (ids) => set({ selectedQAIds: new Set(ids) }),

  editingQAId: null,
  setEditingQAId: (id) => set({ editingQAId: id }),

  searchQuery: '',
  setSearchQuery: (q) => set({ searchQuery: q }),

  searchActive: false,
  setSearchActive: (b) => set({ searchActive: b }),

  highlightTerms: [],
  setHighlightTerms: (terms) => set({ highlightTerms: terms }),

  millerPath: [],
  setMillerPath: (path) => set({ millerPath: path }),
}))
