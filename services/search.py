"""Hybrid search: pgvector + full-text + cross-encoder reranking."""

import asyncio
import logging
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from services.embedding import embed_query
from services.reranker import rerank

logger = logging.getLogger(__name__)

# RRF constant (empirically optimal per research)
RRF_K = 60

# How many candidates each retriever fetches before fusion
CANDIDATE_POOL = 20

# How many RRF candidates to pass to cross-encoder
RERANK_POOL = 10


async def search(
    db: AsyncSession,
    client_id: uuid.UUID,
    question: str,
    top_k: int = 5,
) -> list[dict]:
    """3-stage search: vector + text → RRF fusion → cross-encoder reranking."""
    query_embedding = await embed_query(question)

    sql = text("""
        WITH base_filter AS (
            SELECT q.id, q.topic_id, q.question, q.answer, q.embedding,
                   t.topic_name AS source_topic,
                   t.original_url AS source_url
            FROM qa_pairs q
            JOIN topics t ON q.topic_id = t.id
            WHERE q.client_id = :client_id
              AND q.is_active = TRUE
              AND q.embedding IS NOT NULL
              AND t.status = 'published'
              AND q.review_status = 'approved'
        ),

        -- Stage 1a: Vector search (semantic meaning)
        vector_ranked AS (
            SELECT id, question, answer, topic_id, source_topic, source_url,
                   1 - (embedding <=> :query_vec) AS vector_similarity,
                   rank() OVER (ORDER BY embedding <=> :query_vec) AS vector_rank
            FROM base_filter
            ORDER BY embedding <=> :query_vec
            LIMIT :pool
        ),

        -- Stage 1b: Full-text search (exact keywords)
        text_ranked AS (
            SELECT id, question, answer, topic_id, source_topic, source_url,
                   ts_rank_cd(
                       setweight(to_tsvector('english', coalesce(question, '')), 'A') ||
                       setweight(to_tsvector('english', coalesce(answer, '')), 'B'),
                       plainto_tsquery('english', :query_text)
                   ) AS text_score,
                   rank() OVER (
                       ORDER BY ts_rank_cd(
                           setweight(to_tsvector('english', coalesce(question, '')), 'A') ||
                           setweight(to_tsvector('english', coalesce(answer, '')), 'B'),
                           plainto_tsquery('english', :query_text)
                       ) DESC
                   ) AS text_rank
            FROM base_filter
            WHERE plainto_tsquery('english', :query_text) @@
                  (setweight(to_tsvector('english', coalesce(question, '')), 'A') ||
                   setweight(to_tsvector('english', coalesce(answer, '')), 'B'))
            ORDER BY text_score DESC
            LIMIT :pool
        ),

        -- Stage 2: RRF fusion — combine both ranked lists
        fused AS (
            SELECT
                COALESCE(v.id, t.id) AS id,
                COALESCE(v.question, t.question) AS question,
                COALESCE(v.answer, t.answer) AS answer,
                COALESCE(v.topic_id, t.topic_id) AS topic_id,
                COALESCE(v.source_topic, t.source_topic) AS source_topic,
                COALESCE(v.source_url, t.source_url) AS source_url,
                v.vector_similarity,
                v.vector_rank,
                t.text_score,
                t.text_rank,
                COALESCE(1.0 / (v.vector_rank + :rrf_k), 0) +
                COALESCE(1.0 / (t.text_rank + :rrf_k), 0) AS rrf_score
            FROM vector_ranked v
            FULL OUTER JOIN text_ranked t ON v.id = t.id
        )

        SELECT id, question, answer, topic_id, source_topic, source_url,
               vector_similarity, vector_rank,
               text_score, text_rank,
               rrf_score
        FROM fused
        ORDER BY rrf_score DESC
        LIMIT :top_k
    """)

    result = await db.execute(
        sql,
        {
            "client_id": str(client_id),
            "query_vec": str(query_embedding),
            "query_text": question,
            "pool": CANDIDATE_POOL,
            "rrf_k": RRF_K,
            "top_k": top_k,
        },
    )
    rows = result.mappings().all()

    # Stage 2 results: RRF candidates with metadata
    candidates = [
        {
            "qa_id": row["id"],
            "topic_id": row["topic_id"],
            "question": row["question"],
            "answer": row["answer"],
            "source_topic": row["source_topic"],
            "source_url": row["source_url"],
            "similarity": float(row["vector_similarity"]) if row["vector_similarity"] else 0.0,
            "vector_rank": int(row["vector_rank"]) if row["vector_rank"] else None,
            "vector_similarity": float(row["vector_similarity"]) if row["vector_similarity"] else None,
            "text_rank": int(row["text_rank"]) if row["text_rank"] else None,
            "text_score": float(row["text_score"]) if row["text_score"] else None,
            "rrf_score": float(row["rrf_score"]),
        }
        for row in rows
    ]

    if not candidates:
        return candidates

    # Stage 3: Cross-encoder reranking (runs on CPU, ~100ms for 10 docs)
    reranked = await asyncio.to_thread(rerank, question, candidates, top_n=top_k)

    return reranked
