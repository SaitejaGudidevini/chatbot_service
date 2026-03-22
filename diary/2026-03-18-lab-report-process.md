We're about to start running experiments on retrieval strategies and we have zero record of what we've tried before. Every time we test something — RRF, cosine thresholds, LLM judge, cross-encoder — we need to write it down like a real experiment. Otherwise we'll chase the same dead ends twice and forget why we made the choices we made. This entry establishes the lab report process.

---

# Lab Reports: Our Scientific Process for Retrieval Experiments

Every time we test a retrieval theory or run an IQ test, we produce a lab report. These live in `./lab-reports/YYYY-MM-DD-topic.md`. They're the evidence base for every decision we make about how the chatbot picks answers.

---

## Decisions

### Why a separate folder from diary?

Diary entries are about decisions, context, and strategy. Lab reports are about data. A diary entry might say "we chose RRF over pure cosine." The lab report proves why — with specific questions that failed under cosine and succeeded under RRF. They cross-reference each other.

### What goes in a lab report?

Eight sections, always the same:

1. **Hypothesis** — what we're testing and what we expect
2. **Tech Stack** — exact config: search strategy, model, parameters, database state. Reproducible.
3. **Test Set** — which questions, how many, where gold answers came from
4. **Results** — hard numbers in tables. Hit rate, MRR, precision.
5. **Strengths** — specific examples of what worked. "Question X returned correct answer at rank 1."
6. **Weaknesses** — specific examples of what failed. "Question Y returned a 2022 press release instead of 2024 leadership page."
7. **Analysis** — why the strengths worked, why the weaknesses failed
8. **Next Steps** — what to try next based on findings

### What counts as an experiment?

Anything where we change the retrieval pipeline and measure the result:
- Swapping cosine for RRF
- Changing the similarity threshold
- Adding a reranker (LLM judge vs cross-encoder)
- Changing the candidate pool size
- Adding keyword boost or freshness weighting
- Testing on a new question set

### Who builds the gold set?

Open question. Options: we create it from known QA pairs, the director verifies it, or both. For now we use `tests/questions.json` and expand it as we go. Every lab report should note which test set was used.

---

## Files

- `./lab-reports/` — the folder, created and ready
- `tests/iq_test_judge.py` — existing evaluation script (starting point)
- `tests/questions.json` — existing question set (starting point)
