Your editor search was broken in a way nobody noticed — it was hardcoded to 30 results, showed irrelevant noise for name queries, and couldn't handle a single typo. Directors searching for "deepika" saw 30 results when 68 existed. Searching "depika" returned nothing. The highlighting system marked "the" and "can" in yellow while completely missing "Christine." Today we fixed all three problems in one session.

---

# RRF Hybrid Search, Bulk Archive, and Smart Highlight (GOV-9, GOV-14, GOV-15)

Three features shipped together because they solve one workflow: a director searches for a person's name, sees all relevant results with the right words highlighted, selects the junk, and archives it in one click. This entry covers the search algorithm decisions, the archive mechanism, and why we built a custom fuzzy highlighter instead of using a library.

---

## Decisions

### Search: Why RRF instead of threshold tuning?

We tried three approaches before landing on RRF:

1. **Raise the pgvector LIMIT** from 30 → 500 with a similarity threshold (0.3). Result: 500 matches for "deepika" because all company content is semantically related to the CEO. Rejected.

2. **Higher threshold (0.55, then 0.70)** with text match fallback. Result: "depika" (typo) returned zero results because ILIKE missed it and 0.70 was too strict for the embedding. Rejected.

3. **Separate text + semantic queries with hardcoded rules**. Getting fragile — different thresholds for different cases. Rejected.

4. **RRF (Reciprocal Rank Fusion)** — run keyword and semantic as independent searches, fuse their rankings with `score = 1/(60 + keyword_rank) + 1/(60 + semantic_rank)`, cut off at 60% of top score. This is what Elasticsearch, Pinecone, and Weaviate use in production. Selected because:
   - No thresholds to tune per query type
   - Keyword matches get boosted by appearing in both rankings
   - Typos still work via semantic (keyword misses, semantic carries)
   - Noise self-eliminates (high in one ranking, absent in other → weak fused score)

### Highlighting: Why Levenshtein instead of stopwords or TF-IDF?

The old `smartHighlight()` split the query into words and highlighted literal matches. Problem: "christne" doesn't match "Christine."

We explored:
- **Stopword list** — Hardcoded or NLTK. User rejected hardcoding. NLTK adds a dependency for one function. And stopwords don't solve the core problem — they filter noise but don't find the corrected word.
- **TF-IDF on results** — Would identify distinctive terms, but we tested it live and it surfaced "the", "Syra", "Health" (common across all results) instead of "Christine" (only in 2/10). Rejected.
- **Document frequency** — Same problem. High-frequency words in results ≠ important words.
- **Levenshtein edit distance** — For each query word (4+ chars), find the closest word in the top 15 results by edit distance. Threshold: distance ≤ 30% of word length. "christne" → "Christine" at distance 2, max allowed 2. Selected because it directly solves the typo-to-correction mapping without any corpus statistics.

### Bulk Archive: Why one endpoint for both topics and QA pairs?

Directors want to search "deepika", select a topic (archives the whole topic — `status='archived'`), select individual QA pairs from other topics (soft-deletes them — `is_active=False`), and hit one button. A single `POST /bulk-archive` accepting both `topic_ids` and `qa_pair_ids` avoids multiple round-trips and keeps the UI simple. The frontend is smart about it — if a topic checkbox is checked, its individual QA pairs aren't sent separately.

---

## Files Touched

**Backend:**
- `routers/admin.py` — RRF search logic, `_levenshtein()`, `_extract_highlight_terms()`, bulk-archive endpoint, bulk-review endpoint
- `schemas.py` — `BulkArchiveRequest/Response`, `QABulkReviewRequest/Response`, `highlight_terms` on `SemanticSearchResponse`
- `config.py` — `settings` import used for threshold reference

**Frontend:**
- `static/index.html` — `smartHighlight()` accepts `highlightTerms` param, `editorHighlightTerms` state, `renderSearchResults()` with checkboxes + Select All + Archive Selected toolbar, `searchBulkArchive()` function

**Jira:**
- KAN-1 (GOV-9) → Done, description updated
- KAN-6 (GOV-14) → Description updated
- KAN-12 (GOV-15) → Created, description added, video attached
