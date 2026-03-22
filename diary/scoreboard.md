This is the running scoreboard for all retrieval experiments. Every time we change the pipeline and run the IQ test, a new row gets added. Old rows are never deleted — this is the full history of how the chatbot's accuracy has evolved.

---

# Retrieval Pipeline Scoreboard

**Metric:** Hit@1 — did the correct QA pair come back at rank 1?
**Database:** Railway production (~1630 searchable QA pairs)

---

## Results — Original Gold Set (150 questions)

**Test set:** 150 questions (50 natural, 50 typo, 50 indirect) from `tests/gold_set.json`
Hand-crafted by Gemini — deliberately hard indirect questions.

| Date | Strategy | Hit@1 | Natural (50) | Typo (50) | Indirect (50) | Wrong | Miss | Time/q | What Changed |
|------|----------|-------|-------------|-----------|---------------|-------|------|--------|-------------|
| 2026-03-18 | Cosine only (0.55) | **75.3%** (113) | 90% (45) | 92% (46) | 44% (22) | 37 | 0 | 0.81s | Baseline — pgvector cosine similarity, threshold 0.55 |
| 2026-03-18 | RRF Hybrid | **72.0%** (108) | — | — | — | — | — | — | Keyword + semantic fusion. Keywords hurt chat queries. |
| 2026-03-18 | 3-Tier HyDE (T1=0.80) | **72.7%** (109) | — | — | — | — | 18 | — | HyDE hypothetical answer generation, aggressive gate |
| 2026-03-18 | 3-Tier HyDE (T1=0.75) | **74.0%** (111) | — | — | — | — | 18 | — | HyDE with lower escalation threshold |
| 2026-03-19 | Cosine + Rephrase (0.55) | **75.3%** (113) | 90% (45) | 92% (46) | 44% (22) | 37 | 0 | 0.81s | Replaced HyDE with query rephrase. Rephrase never fired at 0.55. |
| 2026-03-19 | Cosine + Rephrase (0.75) | **72.7%** (109) | 90% (45) | 92% (46) | 36% (18) | 34 | 7 | 0.91s | Higher threshold gated out correct answers. Rephrase rescued 1/7. |
| 2026-03-19 | Cosine + LLM Rerank v1 (0.55) | **80.7%** (121) | 86% (43) | 96% (48) | 60% (30) | 29 | 0 | 3.13s | Added LLM reranker on cosine top 10. Basic prompt, answers truncated to 300 chars. |
| 2026-03-19 | Cosine + LLM Rerank v2 (0.55) | **84.0%** (126) | 96% (48) | 98% (49) | 58% (29) | 24 | 0 | 2.12s | Improved prompt: full answers, question-match as #1 signal, topic relevance, trap warning. |

---

## Results — Expanded Gold Set (900 questions)

**Test set:** 900 questions (300 natural, 300 typo, 300 indirect) from `tests/gold_set_300.json`
Deterministic rule-based variants from 300 randomly sampled QA pairs. More representative of real user behavior than the hand-crafted set.

| Date | Strategy | Hit@1 | Natural (300) | Typo (300) | Indirect (300) | Wrong | Miss | Time/q | What Changed |
|------|----------|-------|--------------|-----------|----------------|-------|------|--------|-------------|
| 2026-03-19 | Cosine only (0.55) | **90.8%** (817) | 91.3% (274) | 90.3% (271) | 90.7% (272) | 83 | 0 | 0.64s | Baseline on expanded set — much higher than 150q set because indirect questions are more realistic |

---

## LLM Reranker Prompt Iteration — Indirect Only (50 questions)

Fast iteration runs on indirect questions from the original 150q gold set.

| Date | Prompt Version | Indirect Hit@1 | What Changed |
|------|---------------|----------------|-------------|
| 2026-03-19 | v2 (base) | 58% (29/50) | Full answers, question-match, topic relevance, trap warning |
| 2026-03-19 | v3 (+ vague/intent rules) | 62% (31/50) | Added: vague question handling, intent-over-keywords rule |
| 2026-03-19 | v3 + cosine ranks shown | 58% (29/50) | REVERTED — LLM anchored on cosine rank, stopped thinking for itself |

---

## Key Milestones

- **75.3% (baseline, 150q)** — Plain cosine. Surprisingly hard to beat on the hard gold set.
- **72.0-74.0% (RRF, HyDE)** — Retrieval tricks made things worse. Wrong answers score as high as correct ones.
- **80.7% (LLM rerank v1)** — First breakthrough. LLM reads actual text, picks right answer from top 10.
- **84.0% (LLM rerank v2)** — Prompt engineering: full answers + question-match priority + trap warning.
- **90.8% (expanded set, cosine only)** — Realistic question variants show the chatbot is stronger than the hard set suggested.

---

## Key Insight: Two Gold Sets Tell Different Stories

The 150-question set (Gemini-crafted) has intentionally adversarial indirect questions — the kind that trip up even humans. The 900-question set (rule-based) represents typical user behavior. Both are valuable:
- **150q set** — stress test for pipeline improvements (hard ceiling)
- **900q set** — realistic accuracy metric for production reporting

---

## Current Production Pipeline

```
User question
    |
    v
Tier 1: Embed → pgvector top 10 (0.55) → LLM Reranker (Gemini Flash)
    |
    v  (no results?)
Tier 2: Rephrase (Gemini Flash) → Embed → pgvector top 10 → LLM Reranker
    |
    v  (still nothing?)
Tier 3: Static fallback answer
```

---

## Remaining Failures

**150q set (24 failures):**
- 21/24 are indirect questions
- 15/21 have correct answer in top 10 but LLM picks wrong — prompt improvement opportunity
- 6/21 correct answer not in top 10 — need wider retrieval or data cleanup
- Next lever: canonical/star answers (WS1) or cross-encoder reranking (WS2)

**900q set (83 failures):**
- Evenly distributed across all 3 types (~27-29 each)
- Analysis pending — need to run LLM reranker on this set to see improvement
