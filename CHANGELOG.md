# Changelog — Starship Chatbot Service

All notable changes to this project, ordered newest first.

---

## 2026-03-09 — `0672824` Rename Tree tab to Browse with Miller columns only
- Renamed "Tree" tab to "Browse" across UI
- Removed D3 tree view option — Miller columns is now the sole navigation view
- Simplified Browse tab header: "Site Structure" title with description
- Removed tree view toggle toolbar (Expand All, Collapse All, Fit to View)

## 2026-03-09 — `45c854a` Tree tab consistency + lazy-load topic caching
- Removed QA pairs from Browse (Tree) Miller columns — only sub-topics shown, matching Editor
- QA preview removed from Browse tab — "Open in Editor →" link directs to Editor for QA content
- Browse tab loads topics independently (no longer requires visiting Editor tab first)
- Lazy-load + cache: topic list loads on login, detail fetched on first click, cached for subsequent
- `editorTopicCache` in-memory map; `editorLoadTopic()` reads cache before API
- Loading spinner shown during first topic fetch
- Cache invalidation on save/delete — only changed topic re-fetched
- Deactivated stale `Syrahealthtest` client (had 0 topics/QA pairs)
- Login endpoint now correctly returns `SyraHealth` client

## 2026-03-09 — `6aed9b7` Remove confidence warning from chat responses
- Removed "I'm not fully confident..." yellow warning from chat answers
- Kept healthcare disclaimer only

## 2026-03-08 — `480baae` Collapse single-child root in Miller columns and improve editor header
- Removed wasted "SITE (1)" column from Miller columns (Editor + Tree)
- First column now starts from Home's children directly
- Dynamic parent name ("Home") shown in topic detail header above topic name
- Editor header: flex-row layout, URL + QA count on same row
- Delete button hidden when Navigator is open
- Fixed Miller column drill-down blinking (created `editorLoadTopicKeepMiller()`)
- Fixed path highlighting after root collapse (rewrote auto-expand loop)

## 2026-03-08 — `a267cd3` Add async upload with progress indicator and UI improvements
- Upload endpoint now returns job ID immediately, processes in background
- Added `GET /upload-status/{job_id}` polling endpoint
- Frontend progress bar with phase, percentage, and detail text
- Progress callback support in `json_ingestion.py`
- Topic deduplication pipeline: merges duplicate topics by (name, URL), combines QA pairs
- 506 → 264 topics, 1673 → 1624 QA pairs after dedup

## 2026-03-07 — `da09d25` Restore URL-path hierarchy in semantic tree with visual improvements
- Restored semantic path hierarchy in tree visualization
- Visual improvements to tree node styling

## 2026-03-07 — `24d19e9` Fix tree layout: flat hierarchy + readable minimum zoom
- Fixed tree layout to use flat hierarchy
- Set readable minimum zoom level

## 2026-03-07 — `f6f63ab` Redesign semantic tree: horizontal collapsible tidy tree
- Replaced vertical tree with horizontal collapsible tidy tree layout
- Added tooltips on hover showing topic details
- Added tree controls: Expand All, Collapse All, Fit to View

## 2026-03-07 — `f2ba925` Revert accordion-based content browser
- Reverted `083e8a4` — accordion approach didn't work well for navigation

## 2026-03-07 — `ac0b576` Add confidence thresholds and healthcare disclaimer
- Added confidence scoring to chat responses
- Added healthcare disclaimer to bot answers

## 2026-03-05 — `543b3ea` Add D3.js semantic tree visualization
- Added Tree tab to dashboard with D3.js-powered semantic tree
- Visual hierarchy of all topics from crawled site structure

## 2026-02-25 — `c1cc4ec` Fix empty editorClientId when navigating Chat → Editor
- Fixed bug where Editor tab had no client ID after navigating from Chat

## 2026-02-25 — `993dbef` Add password-based dashboard login for directors
- Single password (`CHAT_PASSWORD`) unlocks full dashboard
- `POST /api/v1/auth/login` exchanges password for API keys + client ID
- All tabs auto-configure on login

## 2026-02-21 — `948a960` Add embeddable chatbot widget
- Self-contained `widget.js` with Shadow DOM for style isolation
- Purple chat bubble (bottom-right), expandable chat window
- Mobile-responsive: full-screen under 440px
- Configured via `data-client-key` attribute on script tag

## 2026-02-19 — `10a2975` Add API key validation on Settings save
- Settings tab validates API key before saving

## 2026-02-19 — `f1b18dc` Fix stale DB connections on Railway + UI improvements
- Fixed connection pooling issues on Railway deployment
- Various UI improvements

## 2026-02-18 — `5622d0a` Enabled Editing option
- Added Q&A pair editing capability in Editor tab
- Edit + re-embed if content hash changes

## 2026-02-14 — `875b9be` Fix: handle postgres:// URL from Railway
- Railway provides `postgres://` but asyncpg needs `postgresql+asyncpg://`
- Auto-convert in `config.py`

## 2026-02-14 — `69541ed` Initial Commit
- FastAPI app with PostgreSQL + pgvector
- Gemini embeddings (3072 dimensions)
- Client management, JSON upload, cosine similarity search
- Admin dashboard with Chat, Admin, Editor, Settings tabs
