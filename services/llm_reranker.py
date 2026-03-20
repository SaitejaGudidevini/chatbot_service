"""LLM reranker — single LLM call to pick the best QA pair from candidates.

Given a user question and multiple candidate QA pairs from pgvector, asks
Gemini to pick the one that best answers the question. One call, not N.
"""

import asyncio
import json
import logging

from google import genai

from config import settings

logger = logging.getLogger(__name__)

RERANK_MODEL = "gemini-2.5-flash"

RERANK_PROMPT = """You are an expert search result evaluator for a healthcare company knowledge base. A user asked a question and a vector database returned several candidate Q&A pairs. Many candidates will look similar — your job is to pick the ONE that best answers the user's specific question.

User Question: {question}

Candidates:
{candidates}

Rules:
1. QUESTION MATCH is the strongest signal. If a candidate's stored question asks the same thing as the user's question, that candidate is almost certainly correct — even if another candidate's answer contains related information.
2. SPECIFICITY beats generality. If the user asks about a specific person, event, date, or contract, pick the candidate that is specifically about that entity, not one that merely mentions it.
3. TOPIC RELEVANCE matters. A candidate from a topic named "Christine Drury Leadership" is more likely to answer "Who is Christine Drury?" than a candidate from "Syra Health Newsroom Brief #47" that happens to mention her.
4. Watch for TRAPS: many candidates will contain overlapping keywords (same person's name, same company, same medical term). Don't be fooled by keyword overlap — read the full question and answer to understand what each candidate is actually about.
5. VAGUE QUESTIONS need extra care. When the user's question is broad or indirect (e.g., "Does Syra Health help people with emotional well-being?"), do NOT pick the candidate with the broadest answer. Instead, find the candidate whose stored question is the most specific version of what the user is really asking. A vague user question about "emotional well-being" is more likely seeking the specific "behavioral health services" QA pair than a generic company overview that mentions wellness.
6. INTENT OVER KEYWORDS. Ask yourself: "What is the user actually trying to learn?" A question like "How did Syra Health do financially last year?" wants the earnings report, not a contract announcement that mentions revenue. Match the user's underlying intent, not surface-level word overlap.
7. If none of the candidates answer the question well, return {{"best": -1}}

Return ONLY valid JSON: {{"best": <candidate number (1-based)>, "reason": "<one sentence>"}}"""


def _format_candidates(candidates: list[dict]) -> str:
    parts = []
    for i, c in enumerate(candidates, 1):
        parts.append(f"[{i}] Question: {c['question']}\n    Answer: {c['answer']}\n    Topic: {c['source_topic']}")
    return "\n\n".join(parts)


async def rerank(question: str, candidates: list[dict]) -> list[dict]:
    """Rerank candidates with a single LLM call. Returns candidates reordered with best first."""
    if not candidates or len(candidates) == 1:
        return candidates

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = RERANK_PROMPT.format(
        question=question,
        candidates=_format_candidates(candidates),
    )

    try:
        result = await asyncio.to_thread(
            client.models.generate_content,
            model=RERANK_MODEL,
            contents=prompt,
            config={
                "temperature": 0.0,
                "max_output_tokens": 256,
                "response_mime_type": "application/json",
                "thinking_config": {"thinking_budget": 0},
            },
        )
        raw = result.text.strip()
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start == -1 or end == 0:
            logger.warning("Reranker returned no JSON: %s", raw[:200])
            return candidates

        parsed = json.loads(raw[start:end])
        best_idx = parsed.get("best", -1)

        if best_idx == -1:
            logger.info("Reranker: no good candidate for '%s'", question[:60])
            return []

        if not (1 <= best_idx <= len(candidates)):
            logger.warning("Reranker returned out-of-range index %d", best_idx)
            return candidates

        # Move the best candidate to position 0, keep the rest in original order
        best = candidates[best_idx - 1]
        rest = [c for i, c in enumerate(candidates) if i != best_idx - 1]
        return [best] + rest

    except Exception:
        logger.exception("LLM reranker failed")
        return candidates
