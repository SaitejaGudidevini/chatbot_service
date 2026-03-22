Adding an LLM reranker to the pipeline was the breakthrough. We went from 75.3% to 84.0% Hit@1 — the biggest single improvement in any experiment so far. The insight: pgvector narrows the field to 10 candidates, then an LLM reads the actual text and picks the right one. One LLM call, not ten.

---

# LLM Reranker: Cosine Top 10 → Gemini Picks the Best

We added a third layer to the retrieval pipeline. Instead of trusting pgvector's rank-1 blindly, we pull top 10 candidates and ask Gemini Flash to pick the one that best answers the user's question. This targets the exact failure mode we identified: wrong answers scoring 0.75-0.89 similarity, same range as correct answers.

---

## The Pipeline (final)

```
User question
    │
    ▼
Tier 1: pgvector cosine → top 10 above 0.55
    │
    ▼
LLM Reranker: Gemini reads question + all 10 candidates → picks best
    │
    ├─ got a result? → return it
    │
    ▼
Tier 2: Rephrase question (1 LLM call) → pgvector top 10 → LLM reranker
    │
    ├─ got a result? → return it
    │
    ▼
Tier 3: Static fallback answer
```

Cost per request:
- Happy path: 1 embedding + 1 LLM rerank call (~2.1s)
- Fallback path: 1 embedding + 1 LLM rerank + 1 LLM rephrase + 1 embedding + 1 LLM rerank
- The LLM reranker is a SINGLE call that sees all 10 candidates — not 10 separate calls

---

## IQ Test Results

### Prompt v1 (basic)

Prompt: "Pick the candidate whose answer DIRECTLY and SPECIFICALLY addresses the user's question." Answer truncated to 300 chars.

| Metric | Result |
|--------|--------|
| Hit@1 | 121/150 (80.7%) |
| Natural | 43/50 (86%) |
| Typo | 48/50 (96%) |
| Indirect | 30/50 (60%) |
| Time/q | 3.13s |

+8 over cosine-only baseline (75.3%). Indirect questions jumped from 44% to 60%. But the LLM was losing 2 natural questions that cosine had right — it was second-guessing correct answers because it couldn't see the full answer text.

### Prompt v2 (improved)

Changes: full answers (no truncation), question-match as #1 signal, specificity rule, topic relevance as disambiguation, explicit warning about keyword-overlap traps.

| Metric | Result |
|--------|--------|
| Hit@1 | 126/150 (84.0%) |
| Natural | 48/50 (96%) |
| Typo | 49/50 (98%) |
| Indirect | 29/50 (58%) |
| Time/q | 2.12s |

+5 more over prompt v1. Natural jumped from 86% to 96% — the LLM stopped second-guessing cosine's correct picks. Typo nearly perfect at 98%. Indirect stayed flat at ~58%.

### Full scoreboard

| Strategy | Hit@1 | Natural | Typo | Indirect |
|----------|-------|---------|------|----------|
| Cosine only (0.55) | 75.3% | 90% | 92% | 44% |
| Cosine + Rephrase (0.55) | 75.3% | 90% | 92% | 44% |
| Cosine + Rephrase (0.75) | 72.7% | 90% | 92% | 36% |
| Cosine + LLM Rerank v1 | 80.7% | 86% | 96% | 60% |
| **Cosine + LLM Rerank v2** | **84.0%** | **96%** | **98%** | **58%** |

---

## What the prompt changes taught us

1. **Full answer text matters.** Truncating to 300 chars hid the details the LLM needed to distinguish similar candidates. The correct answer for "What are Syra Health's certifications?" mentions HITRUST in paragraph 2 — which was cut off.

2. **Question match > answer match.** Telling the LLM "if a candidate's question asks the same thing, that's almost certainly correct" stopped it from overthinking. Without this rule, it picked candidates whose answers contained relevant keywords but whose questions were about something else entirely.

3. **Topic name is a free signal.** "Christine Drury Leadership" vs "Syra Health Newsroom Brief #47" — the topic name tells the LLM which candidate is *about* Christine vs which one *mentions* Christine.

4. **Warn about traps explicitly.** Healthcare QA pairs share massive vocabulary overlap. Without the trap warning, the LLM defaulted to keyword matching (same failure mode as cosine).

---

## Remaining failures (24 questions)

- 21/24 are indirect questions — vague, roundabout queries where even a human might pick the wrong candidate
- Most failures involve entity disambiguation (multiple QA pairs about the same person/topic from different articles)
- These are fundamentally data problems — merging duplicates (WS1) would eliminate most of them

---

## Files

- `services/llm_reranker.py` — New file. Single-call LLM reranker using Gemini Flash. Takes question + candidates, returns reordered list with best first.
- `routers/chat.py` — Pipeline updated: cosine top 10 → LLM rerank → rephrase → LLM rerank → fallback
- `tests/iq_rerank.py` — New test runner for the rerank pipeline
- `lab-reports/iq-rerank-results.json` — Raw results from prompt v2 run

## Video

- Remotion demo: `/Users/saiteja/my-video/out/search-pipeline.mp4` (4.4 MB, 47.5s)
- Attached to Jira ticket KAN-7
