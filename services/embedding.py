"""Gemini embedding service — wraps genai.embed_content for async use.

Includes per-task-type in-memory LRU caches (OrderedDict-based) so repeated
queries / document texts skip the Gemini API round-trip entirely.
"""

import asyncio
import hashlib
import logging
import threading
from collections import OrderedDict

import google.generativeai as genai

from config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory LRU embedding caches
# ---------------------------------------------------------------------------
_CACHE_MAX_SIZE = 1000

_query_cache: OrderedDict[str, list[float]] = OrderedDict()
_query_cache_lock = threading.Lock()
_query_hits = 0
_query_misses = 0

_document_cache: OrderedDict[str, list[float]] = OrderedDict()
_document_cache_lock = threading.Lock()
_document_hits = 0
_document_misses = 0


def _cache_get(
    cache: OrderedDict[str, list[float]],
    lock: threading.Lock,
    key: str,
) -> list[float] | None:
    """Return cached embedding and promote to MRU, or None on miss."""
    with lock:
        if key in cache:
            cache.move_to_end(key)  # mark as recently used
            return cache[key]
    return None


def _cache_put(
    cache: OrderedDict[str, list[float]],
    lock: threading.Lock,
    key: str,
    value: list[float],
) -> None:
    """Insert into cache, evicting the LRU entry if over capacity."""
    with lock:
        if key in cache:
            cache.move_to_end(key)
            cache[key] = value
        else:
            cache[key] = value
            if len(cache) > _CACHE_MAX_SIZE:
                cache.popitem(last=False)  # evict oldest


def get_cache_stats() -> dict:
    """Return hit/miss/size stats for both embedding caches.

    Example return value::

        {
            "query_cache":    {"hits": 42, "misses": 7, "size": 49},
            "document_cache": {"hits": 10, "misses": 3, "size": 13},
        }
    """
    return {
        "query_cache": {
            "hits": _query_hits,
            "misses": _query_misses,
            "size": len(_query_cache),
        },
        "document_cache": {
            "hits": _document_hits,
            "misses": _document_misses,
            "size": len(_document_cache),
        },
    }


# ---------------------------------------------------------------------------
# Gemini helpers (unchanged signatures)
# ---------------------------------------------------------------------------


def _configure_genai() -> None:
    genai.configure(api_key=settings.gemini_api_key)


def compute_combined_hash(question: str, answer: str) -> str:
    """MD5 of '{question} {answer}' truncated to 2000 chars — matches V3 engine exactly."""
    combined = f"{question} {answer}"[: settings.embedding_max_chars]
    return hashlib.md5(combined.encode("utf-8")).hexdigest()


async def embed_document(text: str) -> list[float]:
    """Embed a single document text using Gemini (retrieval_document task)."""
    global _document_hits, _document_misses

    truncated = text[: settings.embedding_max_chars]

    cached = _cache_get(_document_cache, _document_cache_lock, truncated)
    if cached is not None:
        _document_hits += 1
        logger.debug("embed_document cache HIT (size=%d)", len(_document_cache))
        return cached

    _document_misses += 1
    logger.debug("embed_document cache MISS (size=%d)", len(_document_cache))

    _configure_genai()
    result = await asyncio.to_thread(
        genai.embed_content,
        model=settings.embedding_model,
        content=truncated,
        task_type="retrieval_document",
    )
    embedding = result["embedding"]

    _cache_put(_document_cache, _document_cache_lock, truncated, embedding)
    return embedding


async def embed_documents_batch(texts: list[str]) -> list[list[float]]:
    """Embed a batch of documents sequentially (Gemini has no native batch endpoint)."""
    embeddings: list[list[float]] = []
    for i, text in enumerate(texts):
        try:
            emb = await embed_document(text)
            embeddings.append(emb)
        except Exception as e:
            logger.error("Embedding failed for doc %d: %s", i, e)
            embeddings.append([0.0] * settings.embedding_dim)
        if (i + 1) % 100 == 0:
            logger.info("   ... embedded %d/%d", i + 1, len(texts))
    return embeddings


async def embed_query(text: str, db=None) -> list[float]:
    """Embed a user query using Gemini (retrieval_query task).

    Cache layers:
    1. In-memory LRU (fast, lost on restart)
    2. PostgreSQL embedding_cache table (persistent, shared across workers)
    3. Gemini API (slow, ~500ms)
    """
    global _query_hits, _query_misses

    # Layer 1: In-memory cache
    cached = _cache_get(_query_cache, _query_cache_lock, text)
    if cached is not None:
        _query_hits += 1
        logger.debug("embed_query cache HIT memory (size=%d)", len(_query_cache))
        return cached

    # Layer 2: PostgreSQL cache
    cache_key = hashlib.md5(text.encode("utf-8")).hexdigest()
    if db is not None:
        try:
            from sqlalchemy import text as sql_text
            row = (await db.execute(
                sql_text("SELECT embedding FROM embedding_cache WHERE question_hash = :h"),
                {"h": cache_key},
            )).fetchone()
            if row and row[0]:
                raw = row[0]
                if isinstance(raw, list):
                    embedding = raw
                elif isinstance(raw, str):
                    import json as _json
                    embedding = _json.loads(raw)
                else:
                    embedding = list(raw)
                _query_hits += 1
                _cache_put(_query_cache, _query_cache_lock, text, embedding)
                logger.debug("embed_query cache HIT postgres")
                return embedding
        except Exception:
            await db.rollback()  # Reset transaction state

    _query_misses += 1
    logger.debug("embed_query cache MISS (size=%d)", len(_query_cache))

    # Layer 3: Gemini API
    _configure_genai()
    result = await asyncio.to_thread(
        genai.embed_content,
        model=settings.embedding_model,
        content=text,
        task_type="retrieval_query",
    )
    embedding = result["embedding"]

    # Store in both caches
    _cache_put(_query_cache, _query_cache_lock, text, embedding)

    if db is not None:
        try:
            import json as _json
            from sqlalchemy import text as sql_text
            await db.execute(
                sql_text("""
                    INSERT INTO embedding_cache (question_hash, question_text, embedding)
                    VALUES (:h, :t, :e::jsonb)
                    ON CONFLICT (question_hash) DO NOTHING
                """),
                {"h": cache_key, "t": text[:500], "e": _json.dumps(embedding)},
            )
        except Exception:
            await db.rollback()  # Reset transaction state

    return embedding
