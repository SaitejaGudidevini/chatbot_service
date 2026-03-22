Every chat request was paying 500ms+ for a Gemini embedding API call — even for questions that had been asked before. We added a 3-layer cache (in-memory → PostgreSQL → API) so repeat questions are instant and the cache survives server restarts.

---

# 3-Layer Embedding Cache (GOV-16 / KAN-13)

## The Problem

The chat pipeline calls Gemini's embedding API on every single request to convert the user's question into a 3072-dimensional vector. This costs ~500ms minimum, and under load or rate limiting it can spike to 2+ seconds. With 5000+ concurrent users, this becomes a bottleneck — the API is the single point of failure.

The existing in-memory LRU cache (1000 entries) helped within a single server process, but died on every restart/deploy and wasn't shared across workers.

## The Fix

Three cache layers, checked in order:

| Layer | Storage | Latency | Survives restart | Shared across workers |
|-------|---------|---------|------------------|-----------------------|
| 1. In-memory LRU | OrderedDict (1000 entries) | **0ms** | No | No |
| 2. PostgreSQL JSONB | `embedding_cache` table | **~100ms** | Yes | Yes |
| 3. Gemini API | External call | **~2,100ms** | N/A | N/A |

Flow:
1. Hash the question text (MD5)
2. Check in-memory LRU → hit? return instantly
3. Check PG `embedding_cache` table → hit? promote to in-memory, return
4. Call Gemini API → store in both PG and in-memory, return

## Decisions

### Why PostgreSQL instead of Redis?

We already have PostgreSQL via Railway. Adding Redis would be another service to manage, pay for, and monitor. The cache table is a single JSONB lookup by primary key — PostgreSQL handles this fine. If we ever need sub-millisecond cache reads, Redis is the upgrade path.

### Why JSONB instead of vector(3072)?

We first tried `vector(3072)` (pgvector type) but reading a 3072-float vector column was **1,519ms** — slower than the API itself. The pgvector type is optimized for distance calculations, not for raw retrieval. JSONB stores the same data but reads back much faster because PostgreSQL doesn't need to deserialize the vector format.

### Why not cache the full search result?

The embedding is the reusable part — the same question embedding can be searched against different QA pairs as the knowledge base changes. Caching the search result would go stale when QA pairs are added/edited/archived.

## Measured Results

| Scenario | Latency |
|----------|---------|
| Gemini API (cold) | 2,100ms |
| PostgreSQL cache hit | ~100ms |
| In-memory cache hit | 0ms |

## Files Changed

- `services/embedding.py` — `embed_query()` now accepts optional `db` parameter, checks PG cache before API call, stores results in both layers
- `services/search.py` — passes `db` to `embed_query()`
- `services/search_hyde.py` — passes `db` to `embed_query()`
- Database: `embedding_cache` table created (question_hash PK, question_text, embedding JSONB, created_at)

## Video

- Remotion demo: `/Users/saiteja/my-video/out/latency-cache.mp4` (2.5 MB, 29s)
- Attached to Jira ticket KAN-13

## What's Next

- Skip LLM reranker when cosine confidence > 0.90 (saves ~1,500ms for easy questions)
- Pre-warm cache with common questions on server startup
- Monitor cache hit rate in production
