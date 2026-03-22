This is the conversation where we stopped building features and started thinking about what this product actually is. Most chatbots dump PDFs into RAG and pray. Ours is different — we govern the knowledge first, then retrieve approved answers. No generation at the chat layer. HIPAA, federal contracts, compliance officers won't accept a bot that makes things up. That constraint is our differentiator, but it means our retrieval has to be phenomenal and our governance tools have to be effortless. Right now they're neither. This entry lays out the three workstreams that fix that.

---

# The Master Plan: Three Workstreams for Information Governance

We identified three interconnected problems during a planning conversation. No code was written. This is pure strategy. The core insight: **clean data beats clever algorithms**, so governance UI (Workstream 1) probably has the highest leverage, but retrieval science (Workstream 3) is how we prove anything works. All three feed each other.

---

## The Hard Line: Generative vs Retrieval

Before anything else — the rule:

- **Upstream (governance pipeline):** LLMs welcome. Scrape, summarize, rephrase, suggest edits, detect junk, merge QA pairs. AI is a tool for the director to shape the knowledge base.
- **Downstream (end-user chat):** No generation. The chatbot finds the best pre-approved QA pair and returns it verbatim. The answer was written or approved by a human. There's an audit trail.

This isn't a preference — it's a compliance requirement. The product serves hospitals, government agencies, and federal contractors. If the bot invents an answer about medication dosage or contract terms, that's a liability. If it returns an answer a human reviewed and approved, there's accountability.

Future: a config toggle per client to explicitly enable generative mode. But for now, assume the switch is OFF.

---

## Workstream 1: Upstream Governance UI

**The pain:** A marketing director has 1500 QA pairs. The former CEO (Deepika) got fired. Her name is everywhere — leadership pages, contract announcements, press releases. Some QA pairs need to be deleted entirely (old leadership bios). Some just need her name removed (contract wins are still relevant). Today the director searches, clicks into each one, edits or archives, one at a time. It's brutal.

**What we need:**

- **Bulk operations that feel like tree surgery.** Lop off a whole branch (archive a topic). Trim leaves (remove specific QA pairs from search results). Gather and merge (collapse 5 similar QA pairs into 1 canonical one).

- **LLM-assisted discovery.** "Find everything mentioning Deepika" → here are 68 QA pairs across 20 topics, grouped by context: 12 are leadership bios (recommend: delete), 40 are contract announcements mentioning her as CEO (recommend: edit her name out), 16 are board meeting references (recommend: keep as historical record). The director reviews and confirms.

- **LLM-assisted editing.** Select 40 contract QA pairs → "Remove Deepika's name and title from these, keep the contract details" → AI proposes edits → director reviews diff → approve all / approve some / reject. Batch operations, not one-by-one.

- **QA pair consolidation.** Christine appears in 200 newsroom briefs. Her contact info is slightly different in each (old cell vs new office number). The system should detect this overlap and propose: "Merge these 200 into 1 canonical 'Who is Christine Drury' QA pair with current info. Archive the originals." Director confirms.

- **All under human control.** AI proposes. Human confirms. Every action is logged and reversible (soft deletes, not hard deletes).

**What we already have that helps:**
- Bulk archive from search (GOV-14, built today)
- RRF hybrid search in editor (GOV-9, built today)
- Smart highlight for typo tolerance (GOV-15, built today)
- Topic/QA review status system (GOV-4, GOV-8)
- Audit logging (GOV-5)

**What's missing:**
- LLM-assisted discovery and grouping (beyond search — actual recommendations)
- LLM-assisted bulk editing (propose edits across many QA pairs)
- QA consolidation / merge tool
- Better UI for understanding what you're looking at (the Miller tree is functional but not great for bulk operations)

---

## Workstream 2: Downstream Retrieval Quality

**The pain:** Someone asks "Who is Christine?" There are 200 QA pairs mentioning Christine across newsroom briefs, plus 1 leadership page with her actual bio. Cosine similarity returns whichever embedding happens to be closest — maybe a press release from 2023 with her old cell number. The right answer (her leadership bio with current contact info) might be result #47.

**What we need:**

- **Authority / canonical answers.** The director should be able to "star" or "pin" an answer for a topic. When someone asks about Christine, the starred answer wins, period. This is the simplest and most powerful fix.

- **Freshness weighting.** Newer QA pairs should rank higher than old ones, all else being equal. The 2024 leadership page should beat the 2022 press release.

- **Confidence gating.** If there are 200 matches all at ~60% similarity, that's not confidence — that's confusion. The system should recognize this and either: pick the canonical/starred answer, ask a clarifying question, or return the highest-authority match with a disclaimer.

- **Deduplication at retrieval time.** If 15 of the top 20 results are slight variations of Christine's contact info in different press releases, collapse them. Don't show the user (or the retrieval algorithm) 15 near-identical options.

- **Better signals beyond cosine similarity:**
  - Keyword match boost (RRF handles this)
  - Topic authority (leadership page > newsroom brief)
  - Recency
  - Director-assigned priority/star
  - Review freshness (recently reviewed > stale)

**What we already have:**
- `review_status` (approved/pending/rejected) — filters out unapproved answers
- `topic.status` (published/draft/archived) — filters out unpublished topics
- `topic.reviewed_at` — freshness tracking
- Basic cosine similarity search
- LLM Judge reranker (built but not wired to chat endpoint)
- Cross-encoder reranker (built but unused)

**What's missing:**
- Canonical/star designation on QA pairs
- Authority weighting (topic type or priority)
- Retrieval-time dedup
- Confidence confusion detection
- Actually wiring the advanced search strategies to the chat endpoint

---

## Workstream 3: Retrieval Science & Experimentation

**The pain:** We have multiple retrieval strategies (basic cosine, RRF hybrid, LLM judge, cross-encoder) but no systematic way to compare them. We make changes and hope they're better. We need a scientific approach.

**What we need:**

- **IQ test framework.** A standard set of questions with known-good answers (the "gold set"). Run each retrieval strategy against it. Measure: did it pick the right QA pair? What rank was the right answer? How many wrong answers scored higher?

- **Metrics:**
  - Hit rate @ k (did the right answer appear in top k?)
  - Mean Reciprocal Rank (how high did the right answer rank?)
  - Precision @ k (what fraction of top k results were relevant?)
  - Failure analysis (which questions does Strategy A get right that B gets wrong, and vice versa?)

- **Human evaluation loop.** The IQ test catches measurable failures. But some failures are subjective — "this answer is technically correct but not what the user wanted." Directors should be able to flag these, and they feed back into the gold set.

- **A/B comparison tooling.** Run the same question through Strategy A and Strategy B side by side. See the ranked results. This could be a tab in the admin dashboard.

**What we already have:**
- `tests/iq_test_judge.py` — started but basic
- `tests/questions.json` — initial question set
- `services/search_llm_judge.py` — one advanced strategy ready to test
- `services/reranker.py` — another strategy ready to test
- Conversation logging with `matched_qa_id` — we know which QA pair the bot chose

**What's missing:**
- Gold set with verified correct QA pair IDs (not just questions)
- Automated comparison runner
- Dashboard visualization of results
- Feedback loop from directors into the gold set

---

## How They Connect

```
Workstream 1 (Governance UI)
    ↓ cleaner data
Workstream 2 (Retrieval Quality)
    ↓ measured by
Workstream 3 (Experimentation)
    ↓ reveals gaps in
Workstream 1 (back to governance)
```

Clean data makes retrieval easier. Better retrieval exposes remaining data problems. The IQ test measures everything. It's a cycle.

**Priority instinct:** Workstream 1 has the highest immediate impact. If the director can efficiently prune 200 Christine mentions to 1 canonical answer, even basic cosine similarity will pick the right one. But Workstream 3 is how we prove that any of this is working. Workstream 2 is the long game — it compounds over time as the data gets cleaner and the retrieval gets smarter.

---

## Open Questions (for next session)

1. What does the governance UI redesign look like? Miller tree + what?
2. Should canonical/star answers live at the QA pair level or topic level?
3. How do we handle the "edit Deepika out of 40 contract QA pairs" workflow — LLM batch edit with diff review?
4. For the IQ test, who builds the gold set? Director? Us? Both?
5. Do we wire the LLM judge to the chat endpoint now (quick win) or wait until we have the IQ test to measure the improvement?
