"""IQ Test with LLM-as-a-Judge — compares 4 retrieval strategies:

Strategy A: Vector-only (pgvector cosine similarity)
Strategy B: Hybrid RRF (vector + full-text, RRF fusion, no reranker)
Strategy C: Hybrid + Cross-Encoder (vector + text + RRF + cross-encoder)
Strategy D: Hybrid + LLM Judge (vector + text + RRF + Gemini judge reranking)

Supports two JSON formats:
  Plain:    ["question 1", "question 2"]
  With answers: [{"question": "...", "expected_answer": "..."}, ...]

When expected answers are provided, each strategy's answer is also compared
against the ground truth for correctness scoring.

Usage:
    python tests/iq_test_judge.py -f tests/questions.json
"""

import argparse
import asyncio
import json
import os
import sys
import uuid
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import async_session as AsyncSessionLocal
from services.embedding import embed_query
from services.reranker import rerank
from services.llm_judge import judge_answer, rerank_with_judge

# ── Correctness judge (compares against expected answer) ──────────

CORRECTNESS_PROMPT = """You are a strict answer-correctness evaluator.

User Question: {question}

Expected Answer (ground truth):
{expected}

Retrieved Answer (to evaluate):
{actual}

Does the retrieved answer convey the same core information as the expected answer?
Score 1-5:
  5: Covers all key facts from the expected answer
  4: Covers most key facts, minor omissions
  3: Partially correct, misses important details
  2: Touches the topic but largely wrong or incomplete
  1: Completely wrong or irrelevant

Return ONLY valid JSON:
{{"correctness": <1-5>, "reasoning": "<one sentence>"}}"""


async def judge_correctness(question: str, expected: str, actual: str) -> dict:
    """Score how well the actual answer matches the expected ground truth."""
    from google import genai
    from config import settings

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = CORRECTNESS_PROMPT.format(question=question, expected=expected, actual=actual)

    try:
        result = await asyncio.to_thread(
            client.models.generate_content,
            model="gemini-2.5-flash",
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
            return {"correctness": 0, "reasoning": "No JSON from judge"}
        return json.loads(raw[start:end])
    except Exception as e:
        return {"correctness": 0, "reasoning": f"Error: {e}"}


# ── Search strategies ─────────────────────────────────────────────

async def search_vector_only(db, client_id, question, top_k=3):
    """Strategy A: Pure pgvector cosine similarity."""
    query_embedding = await embed_query(question)
    sql = text("""
        SELECT q.id, q.topic_id, q.question, q.answer,
               t.topic_name AS source_topic, t.original_url AS source_url,
               1 - (q.embedding <=> :query_vec) AS similarity
        FROM qa_pairs q JOIN topics t ON q.topic_id = t.id
        WHERE q.client_id = :client_id AND q.is_active = TRUE
          AND q.embedding IS NOT NULL AND t.status = 'published'
          AND q.review_status = 'approved'
        ORDER BY q.embedding <=> :query_vec LIMIT :top_k
    """)
    result = await db.execute(sql, {
        "client_id": str(client_id), "query_vec": str(query_embedding), "top_k": top_k,
    })
    return [{"qa_id": r["id"], "question": r["question"], "answer": r["answer"],
             "source_topic": r["source_topic"], "similarity": float(r["similarity"]),
             "strategy": "A: Vector Only"} for r in result.mappings().all()]


async def search_hybrid_rrf(db, client_id, question, top_k=3):
    """Strategy B: Hybrid RRF (no reranker)."""
    query_embedding = await embed_query(question)
    sql = text("""
        WITH base_filter AS (
            SELECT q.id, q.topic_id, q.question, q.answer, q.embedding,
                   t.topic_name AS source_topic, t.original_url AS source_url
            FROM qa_pairs q JOIN topics t ON q.topic_id = t.id
            WHERE q.client_id = :client_id AND q.is_active = TRUE
              AND q.embedding IS NOT NULL AND t.status = 'published'
              AND q.review_status = 'approved'
        ),
        vector_ranked AS (
            SELECT id, question, answer, topic_id, source_topic, source_url,
                   1 - (embedding <=> :query_vec) AS vector_similarity,
                   rank() OVER (ORDER BY embedding <=> :query_vec) AS vector_rank
            FROM base_filter ORDER BY embedding <=> :query_vec LIMIT 20
        ),
        text_ranked AS (
            SELECT id, question, answer, topic_id, source_topic, source_url,
                   ts_rank_cd(
                       setweight(to_tsvector('english', coalesce(question,'')), 'A') ||
                       setweight(to_tsvector('english', coalesce(answer,'')), 'B'),
                       plainto_tsquery('english', :query_text)) AS text_score,
                   rank() OVER (ORDER BY ts_rank_cd(
                       setweight(to_tsvector('english', coalesce(question,'')), 'A') ||
                       setweight(to_tsvector('english', coalesce(answer,'')), 'B'),
                       plainto_tsquery('english', :query_text)) DESC) AS text_rank
            FROM base_filter
            WHERE plainto_tsquery('english', :query_text) @@
                  (setweight(to_tsvector('english', coalesce(question,'')), 'A') ||
                   setweight(to_tsvector('english', coalesce(answer,'')), 'B'))
            ORDER BY text_score DESC LIMIT 20
        ),
        fused AS (
            SELECT COALESCE(v.id, t.id) AS id,
                   COALESCE(v.question, t.question) AS question,
                   COALESCE(v.answer, t.answer) AS answer,
                   COALESCE(v.source_topic, t.source_topic) AS source_topic,
                   v.vector_similarity,
                   COALESCE(1.0/(v.vector_rank+60),0) + COALESCE(1.0/(t.text_rank+60),0) AS rrf_score
            FROM vector_ranked v FULL OUTER JOIN text_ranked t ON v.id = t.id
        )
        SELECT * FROM fused ORDER BY rrf_score DESC LIMIT :top_k
    """)
    result = await db.execute(sql, {
        "client_id": str(client_id), "query_vec": str(query_embedding),
        "query_text": question, "top_k": top_k,
    })
    return [{"qa_id": r["id"], "question": r["question"], "answer": r["answer"],
             "source_topic": r["source_topic"],
             "similarity": float(r["vector_similarity"]) if r["vector_similarity"] else 0.0,
             "rrf_score": float(r["rrf_score"]),
             "strategy": "B: Hybrid RRF"} for r in result.mappings().all()]


async def search_hybrid_ce(db, client_id, question, top_k=3):
    """Strategy C: Hybrid + Cross-Encoder."""
    from services.search import search
    results = await search(db, client_id, question, top_k=top_k)
    for r in results:
        r["strategy"] = "C: Hybrid + Cross-Encoder"
    return results


async def search_hybrid_llm_judge(db, client_id, question, top_k=3):
    """Strategy D: Hybrid + LLM Judge reranking."""
    from services.search_llm_judge import search
    results = await search(db, client_id, question, top_k=top_k)
    for r in results:
        r["strategy"] = "D: Hybrid + LLM Judge"
    return results


# ── Auto-detect client ────────────────────────────────────────────

async def get_client_id(db):
    result = await db.execute(text("SELECT id, name FROM clients WHERE is_active = TRUE LIMIT 1"))
    row = result.mappings().first()
    if not row:
        print("ERROR: No active client found.")
        sys.exit(1)
    print(f"Client: {row['name']} ({row['id']})")
    return row["id"]


# ── Run test ──────────────────────────────────────────────────────

async def run_test(questions: list[dict]):
    async with AsyncSessionLocal() as db:
        client_id = await get_client_id(db)

        strategies = ["A: Vector Only", "B: Hybrid RRF", "C: Hybrid + Cross-Encoder", "D: Hybrid + LLM Judge"]
        total_scores = {s: 0 for s in strategies}
        correctness_scores = {s: 0 for s in strategies}
        win_count = {s: 0 for s in strategies}
        results = []
        has_expected = any(q.get("expected_answer") for q in questions)

        for i, q in enumerate(questions, 1):
            question = q["question"]
            expected = q.get("expected_answer", "")
            print(f"\n{'='*70}")
            print(f"Q{i}/{len(questions)}: {question}")
            if expected:
                print(f"Expected: {expected[:100]}...")
            print(f"{'='*70}")

            # Run all 4 strategies
            strat_a = await search_vector_only(db, client_id, question, top_k=1)
            strat_b = await search_hybrid_rrf(db, client_id, question, top_k=1)
            strat_c = await search_hybrid_ce(db, client_id, question, top_k=1)
            strat_d = await search_hybrid_llm_judge(db, client_id, question, top_k=1)

            candidates = []
            for strat_results in [strat_a, strat_b, strat_c, strat_d]:
                if strat_results:
                    top = strat_results[0]
                    candidates.append({
                        "answer": top["answer"],
                        "source_topic": top.get("source_topic", ""),
                        "strategy": top["strategy"],
                        "matched_question": top["question"],
                        "similarity": top.get("similarity", 0),
                        "rrf_score": top.get("rrf_score"),
                        "ce_score": top.get("ce_score"),
                        "judge_score": top.get("judge_score"),
                    })

            # Judge all candidates for quality
            judge_tasks = [judge_answer(question, c["answer"], c["source_topic"]) for c in candidates]
            judge_scores = await asyncio.gather(*judge_tasks)

            # Correctness scoring (if expected answers provided)
            correctness_results = []
            if expected:
                corr_tasks = [judge_correctness(question, expected, c["answer"]) for c in candidates]
                correctness_results = await asyncio.gather(*corr_tasks)

            for idx, (c, j) in enumerate(zip(candidates, judge_scores)):
                c["judge"] = j
                total_scores[c["strategy"]] += j["total"]
                if correctness_results:
                    c["correctness"] = correctness_results[idx]
                    correctness_scores[c["strategy"]] += correctness_results[idx].get("correctness", 0)

            # Sort by judge score
            candidates.sort(key=lambda x: x["judge"]["total"], reverse=True)
            winner = candidates[0]["strategy"]
            win_count[winner] += 1

            for rank, c in enumerate(candidates, 1):
                j = c["judge"]
                marker = " ** WINNER **" if rank == 1 else ""
                corr = ""
                if c.get("correctness"):
                    corr = f"  |  CORR={c['correctness']['correctness']}/5"
                print(f"\n  [{rank}] {c['strategy']}{marker}")
                print(f"      Topic: {c['source_topic']}")
                print(f"      Matched: {c['matched_question'][:70]}")
                print(f"      Scores: REL={j['relevance']} COMP={j['completeness']} ACC={j['accuracy']} INT={j['intent_match']} = {j['total']}/20{corr}")
                print(f"      Reason: {j['reasoning']}")
                if c.get("correctness", {}).get("reasoning"):
                    print(f"      Correctness: {c['correctness']['reasoning']}")

            results.append({"question": question, "expected": expected, "winner": winner, "candidates": candidates})

        # ── Scoreboard ────────────────────────────────────────
        print(f"\n{'='*70}")
        print(f"FINAL SCOREBOARD ({len(questions)} questions)")
        print(f"{'='*70}")
        print(f"\n  {'Strategy':<32s} {'Wins':>6s} {'Avg Quality':>12s}", end="")
        if has_expected:
            print(f" {'Avg Correct':>12s}", end="")
        print()
        print(f"  {'-'*32} {'-'*6} {'-'*12}", end="")
        if has_expected:
            print(f" {'-'*12}", end="")
        print()

        sorted_strats = sorted(strategies, key=lambda s: total_scores[s], reverse=True)
        for s in sorted_strats:
            avg_q = total_scores[s] / len(questions) if questions else 0
            print(f"  {s:<32s} {win_count[s]:>3d}/{len(questions):<3d} {avg_q:>9.1f}/20", end="")
            if has_expected:
                avg_c = correctness_scores[s] / len(questions) if questions else 0
                print(f" {avg_c:>9.1f}/5", end="")
            print()

        print(f"\n{'='*70}")

        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_file = f"tests/judge_results_{timestamp}.json"
        os.makedirs("tests", exist_ok=True)
        with open(out_file, "w") as f:
            json.dump({
                "timestamp": timestamp,
                "questions_count": len(questions),
                "has_expected_answers": has_expected,
                "scoreboard": {
                    s: {"wins": win_count[s], "quality_total": total_scores[s],
                        "correctness_total": correctness_scores[s]}
                    for s in strategies
                },
                "details": results,
            }, f, indent=2, default=str)
        print(f"Saved: {out_file}")


def main():
    parser = argparse.ArgumentParser(description="IQ Test — 4 search strategies")
    parser.add_argument("-f", "--questions-file", required=True, help="JSON file with questions")
    args = parser.parse_args()

    with open(args.questions_file) as f:
        raw = json.load(f)

    if raw and isinstance(raw[0], str):
        questions = [{"question": q} for q in raw]
    elif raw and isinstance(raw[0], dict):
        # Support multiple formats
        questions = []
        for item in raw:
            q = {
                "question": item.get("paraphrased_question") or item.get("question", ""),
                "expected_answer": item.get("answer") or item.get("expected_answer", ""),
                "topic": item.get("topic", ""),
            }
            questions.append(q)
    else:
        print("Invalid format")
        sys.exit(1)

    print(f"Loaded {len(questions)} questions")
    asyncio.run(run_test(questions))


if __name__ == "__main__":
    main()
