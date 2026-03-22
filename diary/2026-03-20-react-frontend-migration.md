This was the biggest single change to the codebase since launch. We replaced the entire 3,715-line monolithic index.html with a proper React frontend — 48 TypeScript files, component isolation, type safety, and a modern dev experience. The old file was becoming unmaintainable as we added governance features (GOV-10 through GOV-15+). Every new feature meant touching a single massive file with 60+ functions.

---

# React Frontend Migration (KAN-210)

We migrated the Starship Chatbot dashboard from vanilla JS in a single HTML file to React 19 + TypeScript + Tailwind CSS, served by Vite.

---

## Why now

The index.html was 3,715 lines — all CSS, HTML, and JS in one file. It had 60+ functions calling 31 API endpoints across 5 tabs. Adding features like the Smart Add modal or bulk archive meant scrolling through thousands of lines. No autocomplete, no type checking, no component reuse. The three Miller column implementations were near-duplicates. Dark mode was CSS variables toggled by a data attribute. It worked, but it was at its limit.

---

## Architecture decisions

| Concern | Choice | Why |
|---------|--------|-----|
| State | Zustand + persist | 15 global vars → 4 stores with localStorage sync |
| API layer | TanStack Query v5 | Caching, loading states, polling (upload status) for free |
| Routing | React Router v6 (hash) | `#/chat` avoids FastAPI catch-all. Tabs become routes |
| Dark mode | Tailwind `class` strategy | Toggle `dark` on `<html>`. Same behavior, cleaner code |
| Build | Vite → `../static/` | FastAPI serves it unchanged. Zero backend changes |
| Base path | `/static/` | Assets at `/static/assets/` match FastAPI's mount |

---

## Implementation phases

**Phase 0: Scaffolding** — Vite + React + TS + Tailwind boilerplate. Types from schemas.py (40+ interfaces). API client with auth headers. Zustand stores (auth, theme, chat, editor).

**Phase 1: Login + Chat** — Password form → POST /auth/login → store tokens → navigate. Chat with message bubbles, confidence badges, source panel with hover cards, feedback thumbs up/down, healthcare disclaimer. Cross-tab Edit link to Editor.

**Phase 2: Settings** — API key verification, health check, feedback stats with individual feedback details (new endpoint: GET /chat/feedback/details), paginated audit log.

**Phase 3: Admin** — Client CRUD, drag-and-drop upload with progress polling via TanStack Query refetchInterval.

**Phase 4: Editor** — The largest phase. Miller columns as default view (replaces empty "Select a topic" message). Collapsible sidebar (collapsed by default). QA cards with inline edit. Removed the review status dropdown (archive handles removal). Semantic search with smart highlighting. Bulk archive. Smart Add modal with AI topic suggestions. QA Preview sliding panel. Back button that preserves Miller navigation state.

**Phase 5: Browse** — Reusable Miller columns component shared with Editor. Tree-data.ts strips URL prefix from semantic_path (`https://www.syrahealth.com/Home//Insights` → `["Insights"]`).

**Phase 6: Deployment** — Multi-stage Dockerfile (Node 20 builds frontend, Python 3.11 serves it). Backed up index.html → index.legacy.html. widget.js preserved.

---

## Key decisions during implementation

1. **`emptyOutDir: false`** — Initially set to `true`, which wiped widget.js on first build. Changed to `false` to preserve existing static files.

2. **`base: '/static/'`** — Without this, Vite output `<script src="/assets/...">` but FastAPI mounts at `/static/`. Assets returned 404. Setting `base` fixed the paths.

3. **Tree URL normalization** — Topics have semantic_path like `https://www.syrahealth.com/Home//Insights//Article Name`. The tree builder strips the URL prefix and skips "Home" to show a clean hierarchy starting with actual topics (Insights, Leadership, etc.) instead of `https:` → `www.syrahealth.com` → `Home`.

4. **Sidebar collapsed by default** — User feedback: the topic list sidebar takes up space and isn't needed when Miller columns are the default view. Toggle button still available.

5. **Removed review dropdown** — Archive (checkbox + archive button) and the review status dropdown (approved/pending/rejected) both hide QA pairs from chat. Redundant. Kept only archive since it's cleaner and has a restore path.

6. **Team agents for parallelization** — Used TeamCreate to spawn 4 agents building Settings, Admin, Editor, and Browse pages simultaneously. Reduced total implementation time significantly.

---

## File count

48 TypeScript files, ~3,700 lines total — matching the original monolith but now modular:

- 6 pages (Login, Chat, Admin, Editor, Browse, Settings)
- 14 hooks (one per API concern)
- 4 stores (auth, theme, chat, editor)
- 16 components (chat, layout, ui, browse)
- 5 lib utilities (api-client, constants, highlight, tree-data, miller-logic)
- 1 types file (all API interfaces)

---

## What's next

- Fix Miller columns back button state restoration (path preservation works in Zustand but MillerColumns component doesn't always pick up initialPath correctly)
- Add feedback details endpoint results to the Settings UI (backend endpoint created, frontend wired)
- Consider code-splitting for the Editor page (largest component)
