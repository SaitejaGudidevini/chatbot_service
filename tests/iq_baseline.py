"""IQ Baseline Test Runner — measures current production cosine search quality.

Runs 101 questions through services/search.py (cosine similarity, threshold 0.3)
and records what the vector search returns. No LLM judge calls.

Usage:
    DATABASE_URL="postgresql+asyncpg://..." venv/bin/python tests/iq_baseline.py
"""

import asyncio
import json
import sys
import time
from pathlib import Path

# Ensure project root is on sys.path so imports work
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text

from database import async_session
from services.search import search


async def get_first_active_client_id():
    """Query the first active client from the database."""
    async with async_session() as db:
        result = await db.execute(
            text("SELECT id FROM clients WHERE is_active = TRUE ORDER BY created_at LIMIT 1")
        )
        row = result.fetchone()
        if not row:
            print("ERROR: No active client found in database.")
            sys.exit(1)
        return row[0]


async def run_baseline():
    questions_path = PROJECT_ROOT / "tests" / "questions.json"
    output_path = PROJECT_ROOT / "lab-reports" / "baseline-cosine-results.json"

    # Load questions
    with open(questions_path) as f:
        questions = json.load(f)

    print(f"Loaded {len(questions)} questions from {questions_path.name}")

    # Get client ID
    client_id = await get_first_active_client_id()
    print(f"Using client_id: {client_id}")
    print(f"Search config: top_k=5, threshold=0.3")
    print("-" * 80)

    results = []
    top1_scores = []
    zero_result_count = 0
    start_time = time.time()

    async with async_session() as db:
        for i, question in enumerate(questions, 1):
            try:
                hits = await search(
                    db=db,
                    client_id=client_id,
                    question=question,
                    top_k=5,
                    threshold=0.3,
                )
            except Exception as e:
                print(f"  [{i:3d}/{len(questions)}] ERROR: {question[:60]}... -> {e}")
                results.append({
                    "question": question,
                    "num_results": 0,
                    "top1": None,
                    "top5_scores": [],
                    "error": str(e),
                })
                zero_result_count += 1
                continue

            num_results = len(hits)

            entry = {
                "question": question,
                "num_results": num_results,
                "top1": None,
                "top5_scores": [],
            }

            if num_results > 0:
                top_hit = hits[0]
                entry["top1"] = {
                    "matched_question": top_hit["question"],
                    "answer_preview": top_hit["answer"][:100],
                    "similarity": round(top_hit["similarity"], 6),
                    "topic_name": top_hit["source_topic"],
                }
                entry["top5_scores"] = [round(h["similarity"], 6) for h in hits]
                top1_scores.append(top_hit["similarity"])

                status = f"sim={top_hit['similarity']:.4f}  hits={num_results}"
            else:
                zero_result_count += 1
                status = "NO MATCH"

            print(f"  [{i:3d}/{len(questions)}] {status:30s} | {question[:50]}")
            results.append(entry)

    elapsed = time.time() - start_time

    # ── Summary ──────────────────────────────────────────────────────────
    total = len(questions)
    matched = total - zero_result_count

    print("\n" + "=" * 80)
    print("  IQ BASELINE SUMMARY — Cosine Similarity Search (threshold=0.3, top_k=5)")
    print("=" * 80)
    print(f"  Total questions:       {total}")
    print(f"  Got 1+ results:        {matched}  ({matched/total*100:.1f}%)")
    print(f"  Got 0 results:         {zero_result_count}  ({zero_result_count/total*100:.1f}%)")
    print(f"  Time elapsed:          {elapsed:.1f}s  ({elapsed/total:.2f}s per question)")

    if top1_scores:
        avg_score = sum(top1_scores) / len(top1_scores)
        min_score = min(top1_scores)
        max_score = max(top1_scores)

        print(f"\n  Avg top-1 similarity:  {avg_score:.4f}")
        print(f"  Min top-1 similarity:  {min_score:.4f}")
        print(f"  Max top-1 similarity:  {max_score:.4f}")

        # Distribution buckets
        buckets = {
            "0.30-0.40": 0,
            "0.40-0.50": 0,
            "0.50-0.60": 0,
            "0.60-0.70": 0,
            "0.70-0.80": 0,
            "0.80+":     0,
        }
        for s in top1_scores:
            if s >= 0.80:
                buckets["0.80+"] += 1
            elif s >= 0.70:
                buckets["0.70-0.80"] += 1
            elif s >= 0.60:
                buckets["0.60-0.70"] += 1
            elif s >= 0.50:
                buckets["0.50-0.60"] += 1
            elif s >= 0.40:
                buckets["0.40-0.50"] += 1
            else:
                buckets["0.30-0.40"] += 1

        print("\n  Top-1 Score Distribution:")
        for bucket, count in buckets.items():
            bar = "#" * count
            pct = count / len(top1_scores) * 100
            print(f"    {bucket:10s}  {count:3d}  ({pct:5.1f}%)  {bar}")
    else:
        print("\n  No results returned for any question — cannot compute score stats.")

    print("=" * 80)

    # ── Save full results ────────────────────────────────────────────────
    output = {
        "metadata": {
            "run_date": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "client_id": str(client_id),
            "search_config": {"top_k": 5, "threshold": 0.3},
            "total_questions": total,
            "matched": matched,
            "zero_results": zero_result_count,
            "elapsed_seconds": round(elapsed, 2),
        },
        "summary": {
            "avg_top1_similarity": round(avg_score, 6) if top1_scores else None,
            "min_top1_similarity": round(min_score, 6) if top1_scores else None,
            "max_top1_similarity": round(max_score, 6) if top1_scores else None,
            "distribution": buckets if top1_scores else {},
        },
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\n  Full results saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(run_baseline())
