The V2 UI redesign was driven by user feedback from the first React migration. The functionality was all there, but the visual language felt like a developer tool, not a product directors would enjoy using daily. This pass focused on making every interaction feel polished and intentional.

---

# V2 UI Redesign (KAN-210)

A complete visual overhaul of the React dashboard — same functionality, entirely new look and feel.

---

## What drove this

After the React migration landed, we got specific feedback from directors testing the dashboard:

1. **"The dropdown for topics is confusing"** — The review status dropdown (approved/pending/rejected) overlapped conceptually with archive. Users didn't understand why there were two ways to hide content. We removed the dropdown entirely and kept only archive, which has a clear restore path.

2. **"The sidebar takes up too much space"** — When Miller columns became the default Editor view, the sidebar topic list was redundant. We collapsed it by default. The toggle is still there, but most users won't need it.

3. **"Miller columns should be the first thing I see"** — Before, the Editor opened to an empty state with "Select a topic" text. Now Miller columns load immediately, showing the full content hierarchy. Folders for categories, dots for topics.

4. **"I need a back button"** — Navigating deep into a topic and wanting to return to the Miller view required clicking the Editor nav item again. Added a proper back button that preserves the navigation state (selected path stays highlighted).

5. **"The preview panel is hard to dismiss"** — The slide-out QA preview panel could only be closed by clicking its X button. Added Escape key and backdrop click to dismiss it.

6. **"I can't read the full answer"** — Preview panel was truncating long answers. Now it shows the complete answer text with proper scrolling.

7. **"The text is too dim"** — Several text elements had low contrast ratios in dark mode. Bumped brightness across all content areas.

---

## Design decisions

| Element | Decision | Why |
|---------|----------|-----|
| Navigation | Left icon rail (always visible) | Tabs at top wasted vertical space. Icon rail gives instant access to all 5 sections without taking horizontal room |
| Top bar | Glassmorphic with backdrop blur | Creates visual hierarchy — nav is chrome, content area is the focus |
| Chat confidence | Color-coded pills (green/yellow/red) | Users were ignoring the raw percentage number. Colors create instant recognition |
| Sources | Expandable table under each answer | Previous hover cards were easy to miss. Table is explicit and scannable |
| Editor default | Miller columns, no empty state | Directors browse more than search. Miller columns make the content hierarchy visible immediately |
| Search results | Grouped by topic with slide-out preview | Flat list was disorienting for 200+ results. Topic grouping provides context |
| Settings | 2x2 card grid | Previous vertical stack required scrolling. Cards are glanceable |
| Feedback viz | Donut chart | Quick ratio of positive/negative at a glance, better than a number |
| Dark mode | Default on, toggle in top bar | Directors demoed in conference rooms. Dark mode looks better on projectors and reduces eye strain |
| Animations | Spring transitions on route changes | Makes the app feel responsive without being slow. 200ms transitions |

---

## What changed technically

The visual overhaul was pure frontend — no backend changes, no new endpoints, no schema modifications. All changes were in the React components and Tailwind classes:

- **Layout component** — New AppShell with left rail + glassmorphic header replacing the top tab bar
- **Theme** — Extended Tailwind config with custom colors, glassmorphic utilities, animation keyframes
- **Chat page** — Confidence pills, topic tags, collapsible sources table, feedback buttons
- **Editor page** — Miller columns as default view, collapsed sidebar, back button with state preservation, improved preview panel (Escape/backdrop dismiss, full answers, brighter text)
- **Settings page** — 2x2 card grid, donut chart component, health monitor card
- **All pages** — Dark mode as default, smooth route transitions

---

## Before vs after

The before state was functionally complete but visually flat — gray backgrounds, tab navigation at top, plain text confidence scores, empty default states. The after state has depth (glassmorphic layers), color (confidence pills, topic tags), and immediate utility (Miller columns on load, icon navigation, card layouts).

The most impactful single change was making Miller columns the default Editor view. Directors spend most of their time in the Editor, and seeing the full content tree on load — instead of an empty prompt — completely changed how they interact with the tool.

---

## What's next

- GOV-13 (source transparency in Chat) will build on the new expandable sources table
- Consider adding keyboard navigation to Miller columns (arrow keys to move between panels)
- The glassmorphic style should extend to the embeddable widget.js for brand consistency
