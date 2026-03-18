"""LLM-as-a-Judge service — evaluates retrieval quality by scoring how well
a retrieved answer satisfies the user's intent.

Uses Gemini as the judge model with structured JSON output for consistent scoring.
"""

import asyncio
import json
import logging

from google import genai

from config import settings

logger = logging.getLogger(__name__)

JUDGE_MODEL = "gemini-2.5-flash"

JUDGE_PROMPT = """You are an expert search-quality evaluator. Given a user question and a retrieved answer, evaluate how well the answer satisfies the user's intent.

User Question: {question}

Retrieved Answer:
{answer}

Source Topic: {source_topic}

Score the answer on these 4 dimensions (each 1-5):

1. **Relevance** — Does the answer address what the user actually asked?
   - 5: Directly answers the question
   - 3: Partially relevant, mentions related info
   - 1: Completely off-topic

2. **Completeness** — Does the answer fully cover the question?
   - 5: Comprehensive, no important info missing
   - 3: Covers the basics but misses details
   - 1: Only touches the surface or is incomplete

3. **Accuracy** — Does the answer appear factually correct and consistent?
   - 5: All facts appear accurate and consistent
   - 3: Mostly accurate, minor issues
   - 1: Contains clear errors or contradictions

4. **Intent Match** — Does the answer match what a reasonable user would expect?
   - 5: Exactly what the user wanted
   - 3: Acceptable but not ideal
   - 1: Would frustrate the user

Return ONLY valid JSON:
{{"relevance": <1-5>, "completeness": <1-5>, "accuracy": <1-5>, "intent_match": <1-5>, "reasoning": "<one sentence explaining your scores>"}}"""


async def judge_answer(
    question: str,
    answer: str,
    source_topic: str,
) -> dict:
    """Score a single (question, answer) pair using Gemini as judge.

    Returns: {"relevance": int, "completeness": int, "accuracy": int,
              "intent_match": int, "total": int, "reasoning": str}
    """
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = JUDGE_PROMPT.format(
        question=question,
        answer=answer,
        source_topic=source_topic,
    )

    try:
        result = await asyncio.to_thread(
            client.models.generate_content,
            model=JUDGE_MODEL,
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
            logger.warning("Judge returned no JSON: %s", raw[:200])
            return _empty_score("No JSON from judge")

        parsed = json.loads(raw[start:end])
        parsed["total"] = (
            parsed.get("relevance", 0)
            + parsed.get("completeness", 0)
            + parsed.get("accuracy", 0)
            + parsed.get("intent_match", 0)
        )
        return parsed
    except Exception:
        logger.exception("LLM judge failed")
        return _empty_score("Judge error")


async def judge_comparison(
    question: str,
    candidates: list[dict],
) -> list[dict]:
    """Score multiple candidates for the same question in parallel.

    Each candidate must have: 'answer', 'source_topic', 'strategy' keys.
    Returns candidates enriched with judge scores, sorted by total (desc).
    """
    tasks = [
        judge_answer(question, c["answer"], c["source_topic"])
        for c in candidates
    ]
    scores = await asyncio.gather(*tasks)

    for candidate, score in zip(candidates, scores):
        candidate["judge"] = score

    return sorted(candidates, key=lambda x: x["judge"]["total"], reverse=True)


async def rerank_with_judge(
    question: str,
    candidates: list[dict],
    top_n: int = 5,
) -> list[dict]:
    """Rerank RRF candidates using LLM judge instead of cross-encoder.

    Each candidate must have 'question', 'answer', 'source_topic' keys.
    Returns candidates sorted by judge total score (descending), with
    'judge_score', 'judge_rank' added to each.
    """
    if not candidates:
        return candidates

    tasks = [
        judge_answer(question, c["answer"], c["source_topic"])
        for c in candidates
    ]
    scores = await asyncio.gather(*tasks)

    for i, (candidate, score) in enumerate(zip(candidates, scores)):
        candidate["judge_score"] = score["total"]
        candidate["judge_detail"] = score
        candidate["judge_rank_original"] = i + 1

    reranked = sorted(candidates, key=lambda x: x["judge_score"], reverse=True)

    for i, c in enumerate(reranked):
        c["judge_rank"] = i + 1

    return reranked[:top_n]


def _empty_score(reason: str) -> dict:
    return {
        "relevance": 0,
        "completeness": 0,
        "accuracy": 0,
        "intent_match": 0,
        "total": 0,
        "reasoning": reason,
    }
