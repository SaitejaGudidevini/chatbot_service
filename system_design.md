Yes — keep Python backend as-is and build a frontend shell around it.
Here’s the React frontend system design I’d use for this project:
Stack
Use:
    •    React + TypeScript
    •    React Router for route-based app structure and URL/search-param state. React Router’s current docs describe v7 as a non-breaking upgrade from v6 and emphasize typegen and data/router patterns. (React Router (https://reactrouter.com/?utm_source=chatgpt.com))
    •    TanStack Query for server state: fetching, caching, mutations, and invalidation against your Python APIs. Its docs position it specifically as async/server-state management built around queries and mutations. (TanStack (https://tanstack.com/query/v5/docs/react/overview?utm_source=chatgpt.com))
    •    Zustand for local UI state only: command palette open/close, row selection, editor drawers, toasts, theme, and temporary interaction state. Its docs describe it as a small, fast, scalable hooks-based state solution. (Zustand Documentation (https://zustand.docs.pmnd.rs/?utm_source=chatgpt.com))
    •    Tailwind CSS + shadcn/ui for the component system. shadcn/ui explicitly describes itself as a code distribution approach for building your own component library rather than a traditional packaged library. (Shadcn (https://ui.shadcn.com/docs?utm_source=chatgpt.com))
That split is the cleanest for your case:
    •    backend truth stays in Python
    •    frontend data caching stays in TanStack Query
    •    frontend interaction state stays in Zustand
    •    URL state stays in React Router

High-level architecture
Browser
  -> React App Shell
      -> Route Modules
          -> Page Containers
              -> Feature Components
                  -> Query Hooks / Mutation Hooks
                      -> API Client
                          -> Python Backend
Do not let components call fetch() directly.
Use this layering:
UI Component
  -> feature hook
    -> api service
      -> typed fetch client
        -> backend endpoint

App structure
src/
  app/
    router/
      index.tsx
      routes.tsx
    providers/
      QueryProvider.tsx
      ThemeProvider.tsx
      ToastProvider.tsx
    layout/
      AppShell.tsx
      TopBar.tsx
      NavRail.tsx
      CommandPalette.tsx

  lib/
    api/
      client.ts
      types.ts
      errors.ts
      endpoints.ts
    utils/
      cn.ts
      format.ts
      guards.ts
    theme/
      tokens.css
      themes.ts

  store/
    ui.store.ts
    editor.store.ts
    selection.store.ts
    command.store.ts

  features/
    auth/
      api/
      hooks/
      components/
      pages/

    chat/
      api/
      hooks/
      components/
      pages/
      types.ts

    admin/
      api/
      hooks/
      components/
      pages/

    editor/
      api/
      hooks/
      components/
      pages/
      utils/
      types.ts

    browse/
      api/
      hooks/
      components/
      pages/

    settings/
      api/
      hooks/
      components/
      pages/

  components/
    ui/
    shared/
    feedback/
    data-display/

  styles/
    globals.css
This feature-first structure keeps each screen isolated and prevents “shared folder soup.”

Route design
Use route modules for major product areas:
/
  /login
  /chat
  /admin
  /editor
  /browse
  /settings
Inside routes, keep deep UI state in the URL when it matters.
Examples:
    •    /editor?topic=cardiology
    •    /editor?topic=cardiology&q=hypertension
    •    /editor?topic=cardiology&archived=true
    •    /browse?path=domain/section/topic
    •    /chat?session=abc123
This matters because React Router’s useSearchParams is built exactly for search-param-driven navigation state. (React Router (https://reactrouter.com/api/hooks/useSearchParams?utm_source=chatgpt.com))
Use URL state for:
    •    selected topic
    •    search query
    •    archived toggle
    •    browse path
    •    filters
    •    pagination
    •    sort
Use Zustand for:
    •    drawer open
    •    bulk action bar visibility
    •    selected row ids
    •    currently editing row id
    •    command palette visibility
    •    theme choice
    •    pending toast notifications

State boundaries
This is the most important design decision.
1. Server state → TanStack Query
Use Query for:
    •    topic list
    •    Q&A list
    •    semantic search results
    •    chat responses
    •    source tables
    •    client registry
    •    upload status polling
    •    settings health checks
    •    audit logs
Use Mutations for:
    •    login
    •    send chat
    •    edit Q&A
    •    archive/restore
    •    create client
    •    upload JSON
    •    save API keys
    •    bulk actions
TanStack Query is the right place because your backend is already the source of truth, and Query gives you invalidation and mutation flows around that. (TanStack (https://tanstack.com/query/v5/docs/react/quick-start?utm_source=chatgpt.com))
2. UI interaction state → Zustand
Use Zustand for:
    •    selected Q&A ids
    •    active inline edit row
    •    command palette state
    •    global app theme
    •    chat source-expanded message ids
    •    drawer/modal state
    •    upload wizard step UI
    •    optimistic row highlighting
3. URL state → React Router
Use URL for anything the user should be able to:
    •    refresh
    •    bookmark
    •    share
    •    navigate back/forward through

API client design
Keep a single typed API client.
lib/api/client.ts
Responsibilities:
    •    base URL
    •    auth header / shared password token handling
    •    JSON parsing
    •    HTTP error normalization
    •    request timeout
    •    abort signal support
Then split endpoint modules by feature:
features/editor/api/editor.api.ts
features/chat/api/chat.api.ts
features/admin/api/admin.api.ts
Pattern:
editor.api.ts
  getTopics()
  getQAPairs(topicId, params)
  searchQAPairs(params)
  updateQAPair(id, payload)
  archiveQAPairs(ids)
  restoreQAPairs(ids)
  createQAPair(payload)
Do not scatter endpoint URLs across components.

Auth model
Since you said backend already works and it sounds like shared-password auth, keep frontend auth very thin.
Recommended flow
    •    Login page submits password
    •    Backend returns session token / cookie / auth success
    •    Frontend stores only what it must
    •    App boot checks /me or /session/validate
Frontend pieces:
    •    auth.api.ts
    •    useLoginMutation
    •    useSessionQuery
    •    ProtectedRoute
Do not over-engineer frontend auth if backend already owns it.

App shell design
Your frontend should be built around one persistent shell:
Persistent pieces
    •    top bar
    •    left nav rail
    •    command palette
    •    toast region
    •    theme switcher
Content outlet
Each main route renders into the shell content area.
This gives you:
    •    persistent feel
    •    less layout shift
    •    shared keyboard shortcuts
    •    faster navigation perception
Structure:
<AppShell>
  <TopBar />
  <NavRail />
  <CommandPalette />
  <PageOutlet />
  <ToastViewport />
</AppShell>

Feature-by-feature frontend design
1. Chat feature
Components
ChatPage
  ChatMessageList
  UserMessageBubble
  BotResponseCard
  ConfidenceBadge
  TopicTag
  SourceAccordion
  SourceTable
  FeedbackActions
  ChatComposer
Query/mutation flow
    •    useChatSessionQuery(sessionId)
    •    useSendMessageMutation()
    •    useMessageSourcesQuery(messageId, enabledWhenExpanded)
    •    useSubmitFeedbackMutation()
Important UI behavior
    •    send message optimistically into list
    •    show streaming or pending placeholder if backend supports it
    •    only fetch sources when expanded
    •    source-expansion ids can live in Zustand

2. Editor feature
This is your core screen.
Components
EditorPage
  EditorHeader
  TopicSidebar
  SearchToolbar
  QAList
  QARow
  QAInlineEditor
  BulkActionBar
  SmartAddDrawer
  ArchivedToggle
State model
    •    query state:
    ◦    selected topic
    ◦    search text
    ◦    archived
    ◦    page
    •    zustand:
    ◦    selected ids
    ◦    editing row id
    ◦    smart add drawer open
Critical behavior
For your KAN-206 issue:
    •    row layout must be stable
    •    checkbox column is its own fixed-width column
    •    edit mode only changes content region, never selection region
Use a row grid like:
[checkbox 40px] [content 1fr] [meta 180px] [actions 120px]
Even in edit mode, preserve the same first column.
Query design
    •    useTopicsQuery()
    •    useQAPairsQuery({ topicId, search, archived, page })
    •    useSemanticSearchQuery({ q, topicId })
    •    useUpdateQAMutation()
    •    useBulkArchiveMutation()
    •    useBulkRestoreMutation()
    •    useCreateQAMutation()
Invalidation rules
After save:
    •    invalidate current Q&A list
    •    invalidate semantic search if active
    •    optionally patch cache immediately for smoother UI

3. Browse feature
Components
BrowsePage
  MillerColumns
  BrowseColumn
  BrowseItem
  QAPreviewPane
State
    •    current hierarchy path in URL
    •    selected item in URL or local route state
Query model
    •    useBrowseRootQuery()
    •    useBrowseChildrenQuery(parentId)
    •    useQAPreviewQuery(qaId)
To keep it fast:
    •    fetch children lazily per column
    •    prefetch next column on hover if needed

4. Admin feature
Components
AdminPage
  CreateClientSection
  ClientTable
  UploadPipelinePanel
  UploadDropzone
  IngestionStepper
  UploadStats
Query/mutation model
    •    useClientsQuery()
    •    useCreateClientMutation()
    •    useUploadJsonMutation()
    •    useUploadStatusQuery(jobId, polling)
    •    useDeactivateClientMutation()
Design note
Treat upload as a job-tracking flow, not a single spinner.
Use polling via Query if backend exposes job status.

5. Settings feature
Components
SettingsPage
  APIKeysCard
  HealthCheckCard
  FeedbackAnalyticsCard
  AuditLogCard
Query/mutation model
    •    useSettingsQuery()
    •    useSaveSettingsMutation()
    •    useHealthCheckQuery({ enabled })
    •    useFeedbackStatsQuery()
    •    useAuditLogQuery({ page })

Shared component system
Build components in 3 levels.
Level 1: primitives
Buttons, inputs, badges, sheet, table, tabs, tooltip, toast, dropdown, command dialog.
Level 2: app patterns
    •    page header
    •    empty state
    •    search toolbar
    •    bulk action bar
    •    status pill
    •    confidence badge
    •    semantic result row
    •    upload stepper
Level 3: feature composites
    •    bot response card
    •    inline Q&A row editor
    •    Miller column set
    •    audit log table
shadcn/ui works well here because it is intended as open code you customize into your own system rather than a sealed black-box library. (Shadcn (https://ui.shadcn.com/docs?utm_source=chatgpt.com))

Theme system
Use CSS variables, not hardcoded Tailwind classes everywhere.
Example structure:
:root[data-theme="light"] { ... }
:root[data-theme="dark"] { ... }
Define tokens for:
    •    bg
    •    surface
    •    elevated
    •    text-primary
    •    text-secondary
    •    border
    •    accent-primary
    •    accent-ai
    •    success
    •    warning
    •    danger
Then components consume semantic tokens:
    •    bg-surface
    •    text-primary
    •    border-subtle
This makes your new palette easy to refine later.

Error/loading/empty-state design
Every feature should have all three states designed up front.
Loading
    •    skeleton rows for editor
    •    pending message card in chat
    •    shimmer columns in browse
Empty
    •    “No Q&A found”
    •    “No search matches”
    •    “No sources available”
    •    “No archived content”
Error
    •    inline recoverable error blocks
    •    retry button
    •    toast only for mutation outcomes, not everything

Frontend performance plan
Because your backend is already working, your frontend bottlenecks will mostly be rendering and refetch churn.
Do this
    •    keep row components memoized where needed
    •    lazy-load route bundles
    •    fetch source details only on expansion
    •    debounce semantic search input
    •    use pagination or windowing for huge Q&A lists
    •    prefetch likely-next data on hover or route transition
TanStack Query also supports background fetching patterns, pagination, dependent queries, and invalidation workflows that fit this well. (TanStack (https://tanstack.com/query/v5/docs/react/community/community-projects?utm_source=chatgpt.com))

Suggested query key design
Use stable query keys everywhere:
['session']
['topics']
['qa-list', { topicId, archived, search, page }]
['qa-search', { q, topicId }]
['qa-detail', qaId]
['chat-session', sessionId]
['chat-sources', messageId]
['clients']
['upload-status', jobId]
['settings']
['health-check']
['feedback-stats']
['audit-log', page]
['browse-children', parentId]
['qa-preview', qaId]
Do not use ad hoc strings.

Suggested store design
Keep Zustand stores narrow.
ui.store.ts
    •    theme
    •    toasts
    •    global loading flags if needed
command.store.ts
    •    command palette open
    •    current input
    •    highlighted result
selection.store.ts
    •    selected QA ids
    •    clearSelection
    •    toggleSelection
    •    selectAllVisible
editor.store.ts
    •    editingRowId
    •    smartAddDrawerOpen
    •    pendingDraft
This avoids one giant global store.

Frontend security boundaries
Since backend auth already exists:
    •    do not trust frontend role logic
    •    do not hide backend security behind client-only checks
    •    frontend route guards are UX only
    •    backend remains the actual gatekeeper
Also:
    •    keep tokens in secure cookies if your backend supports that
    •    avoid storing secrets in localStorage unless unavoidable

Implementation order
This is the order I’d build it in:
Phase 1
    •    app shell
    •    routing
    •    theme system
    •    API client
    •    auth flow
Phase 2
    •    editor page
    •    topic sidebar
    •    Q&A list
    •    inline edit
    •    bulk selection
Phase 3
    •    chat observability
    •    source expansion
    •    feedback actions
Phase 4
    •    browse Miller columns
    •    preview panel
Phase 5
    •    admin upload pipeline
    •    settings
    •    audit log
    •    polish and empty states
That order gets your highest-value workflow live first.

Final recommendation
If you want the cleanest frontend implementation without touching Python, build it like this:
    •    React Router for route shell and URL-driven state (React Router (https://reactrouter.com/?utm_source=chatgpt.com))
    •    TanStack Query for all backend communication and cache lifecycle (TanStack (https://tanstack.com/query/v5/docs/react/overview?utm_source=chatgpt.com))
    •    Zustand only for transient UI state (Zustand Documentation (https://zustand.docs.pmnd.rs/?utm_source=chatgpt.com))
    •    Tailwind + shadcn/ui for the component system (Shadcn (https://ui.shadcn.com/docs?utm_source=chatgpt.com))
This gives you a frontend that is:
    •    modular
    •    easy to maintain
    •    fast to ship
    •    safe for your existing backend
    •    scalable as the editor and observability features grow
I can turn this into a copy-paste folder structure + starter code scaffold next.