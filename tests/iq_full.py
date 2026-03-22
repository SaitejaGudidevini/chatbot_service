"""IQ Test — Full gold set (4890 questions) with cosine + LLM rerank pipeline.

Runs in two modes:
  --cosine-only   : Skip LLM rerank, just measure cosine accuracy (fast, ~0.5s/q)
  (default)       : Full pipeline with LLM rerank (~2s/q)

Usage:
    DATABASE_URL="postgresql+asyncpg://..." venv/bin/python tests/iq_full.py --cosine-only
    DATABASE_URL="postgresql+asyncpg://..." venv/bin/python tests/iq_full.py
"""

import asyncio
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text

from database import async_session
from services.llm_reranker import rerank as llm_rerank
from services.search import search

COSINE_ONLY = "--cosine-only" in sys.argv


async def get_first_active_client_id():
    async with async_session() as db:
        result = await db.execute(
            text("SELECT id FROM clients WHERE is_active = TRUE ORDER BY created_at LIMIT 1")
        )
        row = result.fetchone()
        if not row:
            print("ERROR: No active client found.")
            sys.exit(1)
        return row[0]


async def run_iq_test():
    gold_path = PROJECT_ROOT / "tests" / "gold_set_300.json"
    mode = "cosine-only" if COSINE_ONLY else "cosine+rerank"
    output_path = PROJECT_ROOT / "lab-reports" / f"iq-full-{mode}-results.json"

    with open(gold_path) as f:
        gold_set = json.load(f)

    print(f"Loaded {len(gold_set)} questions (full gold set)")

    client_id = await get_first_active_client_id()
    threshold = 0.55
    pipeline = f"cosine(top10, {threshold})" + ("" if COSINE_ONLY else " → LLM rerank")
    print(f"Client: {client_id}")
    print(f"Pipeline: {pipeline}")
    print(f"Mode: {mode}")
    print("-" * 95)

    results = []
    stats = {
        "correct": 0, "wrong": 0, "miss": 0,
        "by_type": {
            "natural": {"correct": 0, "wrong": 0, "miss": 0},
            "typo": {"correct": 0, "wrong": 0, "miss": 0},
            "indirect": {"correct": 0, "wrong": 0, "miss": 0},
        },
    }

    start = time.time()
    total = len(gold_set)

    for i, item in enumerate(gold_set, 1):
        question = item["test_question"]
        expected_id = item["expected_qa_id"]
        test_type = item.get("test_type", "unknown")
        correct = False
        top1_id = None
        top1_sim = 0.0

        async with async_session() as db:
            candidates = await search(db, client_id, question, top_k=10, threshold=threshold)

            if candidates:
                if COSINE_ONLY:
                    top1_id = str(candidates[0]["qa_id"])
                    top1_sim = candidates[0]["similarity"]
                else:
                    reranked = await llm_rerank(question, candidates)
                    if reranked:
                        top1_id = str(reranked[0]["qa_id"])
                        top1_sim = reranked[0]["similarity"]

        correct = top1_id == expected_id
        status = "correct" if correct else ("miss" if not candidates else "wrong")

        type_stats = stats["by_type"].get(test_type, stats["by_type"]["natural"])
        stats[status] += 1
        type_stats[status] += 1

        # Print progress every 50 questions
        if i % 50 == 0 or i == total:
            elapsed = time.time() - start
            rate = elapsed / i
            remaining = rate * (total - i)
            pct = stats["correct"] / i * 100
            print(f"  [{i:4d}/{total}] {pct:.1f}% correct | {elapsed:.0f}s elapsed | ~{remaining:.0f}s remaining")

        results.append({
            "question": question,
            "test_type": test_type,
            "expected_qa_id": expected_id,
            "returned_qa_id": top1_id,
            "similarity": round(top1_sim, 6),
            "correct": correct,
        })

    elapsed = time.time() - start

    print(f"\n{'='*95}")
    print(f"  IQ TEST — FULL GOLD SET ({mode.upper()})")
    print(f"{'='*95}")
    print(f"  Total questions:     {total}")
    print(f"  Correct (Hit@1):     {stats['correct']}  ({stats['correct']/total*100:.1f}%)")
    print(f"  Wrong answer:        {stats['wrong']}  ({stats['wrong']/total*100:.1f}%)")
    print(f"  Complete miss:       {stats['miss']}  ({stats['miss']/total*100:.1f}%)")
    print(f"  Time:                {elapsed:.1f}s  ({elapsed/total:.2f}s/q)")

    print(f"\n  {'Type':<12} {'Total':>8} {'Correct':>8} {'Pct':>8} {'Wrong':>8} {'Miss':>8}")
    print(f"  {'-'*12} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")
    for t in ["natural", "typo", "indirect"]:
        ts = stats["by_type"][t]
        tt = ts["correct"] + ts["wrong"] + ts["miss"]
        pct = ts["correct"] / tt * 100 if tt > 0 else 0
        print(f"  {t:<12} {tt:>8} {ts['correct']:>8} {pct:>7.1f}% {ts['wrong']:>8} {ts['miss']:>8}")

    print(f"{'='*95}")

    output = {
        "metadata": {
            "run_date": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "client_id": str(client_id),
            "pipeline": pipeline,
            "mode": mode,
            "threshold": threshold,
            "total": total,
            "elapsed_seconds": round(elapsed, 2),
        },
        "stats": stats,
        "hit_at_1": stats["correct"],
        "hit_at_1_pct": round(stats["correct"] / total * 100, 2),
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\n  Results saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(run_iq_test())
