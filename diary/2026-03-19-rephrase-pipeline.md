We replaced HyDE with query rephrasing because generating a fake answer to find a question is backwards. The LLM should rephrase the question so pgvector matches question-to-question, which is what the embedding index was built for. We tested it. It didn't move the needle — and the reason why is more important than the fix.

---

# Query Rephrase Pipeline (replacing HyDE)

We swapped out the Tier 2 fallback from HyDE (generate a hypothetical answer, embed it, search) to query rephrasing (LLM rephrases the user's question, embed that, search). Then we ran the IQ test at two thresholds to see if it helped.

---

## What changed

**Before (HyDE):**
1. User asks vague question
2. Gemini Flash generates a fake 2-3 sentence answer
3. Embed the fake answer → pgvector search
4. Problem: fake answer is in "answer space," but the index stores question embeddings → mismatch

**After (Rephrase):**
1. User asks vague question
2. Gemini Flash rephrases it into one clearer, more specific question
3. Embed the rephrased question → pgvector search
4. Stays in "question space" → matches question-to-question as intended

Cost per fallback: 1 LLM call + 1 embedding call. Same as HyDE, but smarter input. We also cut it from 3 rephrases to 1 — three was overkill and tripled the embedding cost for marginal benefit.

---

## IQ Test Results

### Test 1: Threshold 0.55

| Metric | Result |
|--------|--------|
| Hit@1 | 113/150 (75.3%) |
| via cosine | 113 |
| via rephrase | 0 |
| Wrong answer | 37 |
| Complete miss | 0 |

**Rephrase never fired.** At 0.55, cosine always returns something — even when it's wrong. All 37 failures are `wrong_cosine` (confident but incorrect). The fallback tier only triggers on zero results, which never happens at this threshold.

### Test 2: Threshold 0.75

| Metric | Result |
|--------|--------|
| Hit@1 | 109/150 (72.7%) |
| via cosine | 108 |
| via rephrase | 1 |
| Wrong answer | 34 |
| Complete miss | 7 |

Higher threshold gates out 7 questions that cosine answered correctly (they scored 0.70-0.75). Rephrase rescued 1 of those 7. Net result: **lost 4 correct answers** compared to 0.55 baseline.

### Comparison with previous experiments

| Strategy | Hit@1 | Notes |
|----------|-------|-------|
| Cosine only (0.55) | 75.3% | Current best |
| Cosine + Rephrase (0.55) | 75.3% | Rephrase never fires |
| Cosine + Rephrase (0.75) | 72.7% | Threshold too aggressive |
| RRF Hybrid | 72.0% | Keywords hurt chat |
| 3-Tier HyDE (0.80) | 72.7% | Too aggressive gate |
| 3-Tier HyDE (0.75) | 74.0% | Marginal |

---

## The real finding

**Wrong answers score 0.75-0.89 similarity — the same range as correct answers.** This means:

- No threshold can separate right from wrong (both score high)
- No query rewriting can help (the rephrased query lands in the same crowded embedding neighborhood)
- No fallback strategy matters (fallbacks only fire on misses, but the failures are confident wrong answers, not misses)

The embedding space is too dense. When 200 QA pairs about Christine exist across different topics, they all cluster together. Cosine similarity can't distinguish "Christine's leadership bio" from "press release that mentions Christine." They look equally close.

---

## Decision

- **Keep rephrase as Tier 2** — it's cheaper and more principled than HyDE (question-to-question matching)
- **Set production threshold to 0.55** — higher thresholds lose more correct answers than they gain
- **Acknowledge the ceiling** — retrieval tricks have hit their limit at ~75%. The next improvement comes from:
  1. **Data cleanup (WS1):** Merge 200 Christine QA pairs into 1 canonical answer. If there's only 1 target, cosine picks it.
  2. **Cross-encoder reranking (WS2):** Read actual query + answer text together to distinguish "about Christine" from "mentions Christine." Targets the 25 wrong-rank-1 cases where the correct answer is in the top 5 but not rank 1.

---

## Files changed

- `services/search_hyde.py` — Rewritten: `generate_hypothetical_answer()` replaced with `rephrase_question()`, `search_with_hyde()` replaced with `search_with_rephrase()`. Single rephrase, not three.
- `routers/chat.py` — Updated imports and references from HyDE to rephrase. Docstring and log messages updated.
- `tests/iq_rephrase.py` — New test runner: measures Hit@1 accuracy with the cosine → rephrase → fallback pipeline, tracks which tier produced the match, breaks down by question type.
- `lab-reports/iq-rephrase-results.json` — Raw results from the 0.75 threshold run.
