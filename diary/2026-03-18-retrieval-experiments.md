We ran four retrieval strategies through a 150-question gold set with verified correct QA pair IDs. The result nobody expected: plain cosine similarity beat everything else. RRF made things worse, and HyDE — the technique we were most excited about — couldn't overcome the real problem. The real problem isn't retrieval. It's the data.

---

# Retrieval Experiments: Cosine vs RRF vs HyDE (Workstream 3)

We built a scientific IQ test framework, generated 150 test questions (50 natural, 50 typo, 50 indirect) from 50 randomly sampled QA pairs with known correct answers, and ran four strategies head-to-head. This is our first real measurement of chat retrieval accuracy. Everything before this was similarity scores — now we know if the bot actually picks the right answer.

---

## Decisions

### Gold set design: why rephrased questions, not original ones?

The original 100-question benchmark scored 0.83 average similarity and looked great. But those questions were written in the same language as the QA pairs — of course they match. Real users don't talk like that. We generated three variants per QA pair:
- **Natural** — casual rephrase ("Could you tell me about...")
- **Typo** — misspelled key terms ("What certifcation did Sira Health...")
- **Indirect** — vague/roundabout ("Does Syra Health have any recognized industry accreditations?")

This exposed the real failure mode: indirect questions hit only 44% accuracy.

### Threshold: why 0.55 and not 0.3?

We swept thresholds from 0.55 to 0.80. The finding: raising the threshold barely helps because wrong answers score just as high as right answers (0.70-0.85 range). At 0.55, zero fallbacks trigger — every question finds something. At 0.80, we lose 17 correct answers to gain only 14 fewer wrong ones. We set production threshold to 0.55 as a noise floor and added a fallback answer for when nothing passes.

### RRF: why did keyword + semantic fusion make things worse?

We expected RRF to help — it's the industry standard. But for chat (not editor search), it dropped Hit@1 from 75.3% to 72.0%. The keyword signal boosted wrong QA pairs that happened to share literal words with the query. Users rephrase — they don't use the same keywords as the QA pairs. RRF helps the editor (where directors type keyword queries like "deepika"). It hurts chat (where users ask natural questions).

**Decision:** RRF stays in the editor search only. Chat uses cosine-only.

### HyDE: why didn't the hypothetical document embedding help?

We built a 3-tier system: cosine first → if below threshold, generate a hypothetical answer via Gemini, embed it, search again → if still nothing, return fallback.

Tested at two escalation thresholds:
- **T1=0.80:** 31 questions escalated to HyDE. 13 were rescued. But the high gate also kicked out 4 correct cosine answers (they scored 0.75-0.80, got re-routed to HyDE which found the wrong answer). Net negative.
- **T1=0.75:** Only 8 escalated. HyDE rescued 3. Less damage but less upside.

**Why HyDE didn't help more:** The questions it receives are the hardest — indirect, vague, no specific terms. HyDE generates a hypothetical answer, but that hypothetical answer uses generic healthcare language that matches many QA pairs equally. The embedding space is too dense in this domain — everything is semantically close to everything else.

**Decision:** Don't commit 3-tier to production yet. The architecture is sound but doesn't improve accuracy today. It will improve as we clean the data (Workstream 1) — fewer duplicate/overlapping QA pairs means HyDE's hypothetical answer has fewer wrong targets to land on.

---

## The Scoreboard

| Strategy | Hit@1 | Miss | HyDE rescues | Notes |
|----------|-------|------|-------------|-------|
| **Cosine only (0.55)** | **75.3% (113)** | **12** | — | Current best |
| RRF Hybrid | 72.0% (108) | 12 | — | Keywords hurt chat |
| 3-Tier T1=0.80 | 72.7% (109) | 18 | 13 | Too aggressive gate |
| 3-Tier T1=0.75 | 74.0% (111) | 18 | 3 | Marginal, not worth complexity |

**By question type (cosine only):**

| Type | Hit@1 | Status |
|------|-------|--------|
| Natural | 90% | Production-quality |
| Typo | 92% | Surprisingly strong |
| Indirect | 44% | The real problem |

---

## What we learned

1. **Cosine similarity is surprisingly hard to beat for this domain.** Gemini embeddings are good. The failure mode isn't bad embeddings — it's too many similar QA pairs competing for the same query.

2. **The 12 complete misses are data governance problems, not retrieval problems.** No algorithm can fix "Who are the key people on the governing body?" returning a generic Board of Directors page instead of the specific Priya Prasad & Vijayapal Reddy QA pair — because both exist in the database and are semantically similar.

3. **The 25 wrong-rank-1 cases (correct answer in top 5 but not rank 1) are the reranking opportunity.** A cross-encoder that reads both query and answer together could flip these. We haven't tested this yet.

4. **HyDE is the right concept but needs cleaner data to shine.** When the embedding space is crowded with similar QA pairs, the hypothetical answer lands on the wrong neighbor. Upstream governance (Workstream 1 — merging duplicates, pruning noise) would make HyDE dramatically more effective.

---

## Files

- `tests/iq_baseline.py` — baseline similarity-only runner
- `tests/gold_set.json` — 150 test questions with verified correct QA pair IDs
- `services/search_rrf.py` — RRF hybrid search (keyword + semantic)
- `services/search_hyde.py` — HyDE fallback search
- `config.py` — threshold raised to 0.55, fallback answer added
- `routers/chat.py` — 3-tier logic wired (not committed to production)
- `lab-reports/2026-03-18-baseline-cosine-similarity.md` — full lab report with all experiments
- `lab-reports/gold-set-*.json` — raw results for each experiment

---

## What's next

1. **Cross-encoder reranking** on cosine top-5 — the 25 wrong-rank-1 cases are low-hanging fruit
2. **Upstream data cleanup** (Workstream 1) — merge duplicates, prune noise, make the embedding space less crowded
3. **Re-run all experiments after cleanup** — HyDE and RRF may perform better with cleaner data
4. **Expand the gold set** — add the 10 stress-test questions (entity disambiguation, temporal, multi-part)
