"""Query rephrasing fallback search.

When cosine similarity doesn't meet the confidence threshold, use an LLM to
rephrase the user's question into clearer, more specific search queries, then
embed those and search again. This stays in "question space" (unlike HyDE which
jumps to "answer space"), so pgvector matches question-to-question as intended.
"""

import asyncio
import logging
import uuid

from google import genai
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from services.embedding import embed_query

logger = logging.getLogger(__name__)

REPHRASE_MODEL = "gemini-2.5-flash"

REPHRASE_PROMPT = """You are a search query optimizer for a healthcare company knowledge base. The user asked a question that didn't return good results. Rephrase it into a single clearer, more specific search query that might match stored Q&A pairs better.

Rules:
- Keep it short and direct (one sentence max)
- Use specific terminology, proper nouns, and keywords likely to appear in a FAQ
- Do NOT answer the question — just rephrase it

User question: {question}

Return ONLY the rephrased query, nothing else."""


async def rephrase_question(question: str) -> str | None:
    """Use LLM to generate a single rephrased search query."""
    client = genai.Client(api_key=settings.gemini_api_key)
    try:
        result = await asyncio.to_thread(
            client.models.generate_content,
            model=REPHRASE_MODEL,
            contents=REPHRASE_PROMPT.format(question=question),
            config={
                "temperature": 0.0,
                "max_output_tokens": 100,
                "thinking_config": {"thinking_budget": 0},
            },
        )
        return result.text.strip() or None
    except Exception:
        logger.exception("Query rephrasing failed")
        return None


async def search_with_rephrase(
    db: AsyncSession,
    client_id: uuid.UUID,
    question: str,
    top_k: int = 5,
    threshold: float = 0.55,
) -> list[dict]:
    """Search using a single rephrased question embedding."""
    rephrased = await rephrase_question(question)
    if not rephrased:
        return []

    logger.info("Rephrased '%s' → '%s'", question[:60], rephrased[:80])

    vec = await embed_query(rephrased, db=db)

    sql = text("""
        WITH candidates AS (
            SELECT q.id, q.topic_id, q.question, q.answer,
                   1 - (q.embedding <=> :query_vec) AS similarity
            FROM qa_pairs q
            WHERE q.client_id = :client_id
              AND q.is_active = TRUE
              AND q.embedding IS NOT NULL
              AND q.review_status = 'approved'
            ORDER BY q.embedding <=> :query_vec
            LIMIT 100
        )
        SELECT c.id, c.topic_id, c.question, c.answer,
               t.topic_name AS source_topic,
               t.original_url AS source_url,
               c.similarity
        FROM candidates c
        JOIN topics t ON c.topic_id = t.id
        WHERE t.is_active = TRUE
          AND t.status = 'published'
          AND c.similarity >= :threshold
        ORDER BY c.similarity DESC
        LIMIT :top_k
    """)

    result = await db.execute(
        sql,
        {
            "client_id": str(client_id),
            "query_vec": str(vec),
            "top_k": top_k,
            "threshold": threshold,
        },
    )

    return [
        {
            "qa_id": row["id"],
            "topic_id": row["topic_id"],
            "question": row["question"],
            "answer": row["answer"],
            "source_topic": row["source_topic"],
            "source_url": row["source_url"],
            "similarity": float(row["similarity"]),
        }
        for row in result.mappings().all()
    ]
