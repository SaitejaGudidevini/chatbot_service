"""IQ Test — Cosine + Rephrase Fallback pipeline.

Runs the gold set through the same 3-tier pipeline as production:
  Tier 1: cosine similarity (threshold 0.55)
  Tier 2: LLM query rephrase → cosine (threshold 0.55)
  Tier 3: fallback (miss)

Measures Hit@1 (did the correct QA pair come back at rank 1?) and tracks
which tier produced the match.

Usage:
    DATABASE_URL="postgresql+asyncpg://..." venv/bin/python tests/iq_rephrase.py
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
from services.search import search
from services.search_hyde import search_with_rephrase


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
    gold_path = PROJECT_ROOT / "tests" / "gold_set.json"
    output_path = PROJECT_ROOT / "lab-reports" / "iq-rephrase-results.json"

    with open(gold_path) as f:
        gold_set = json.load(f)

    print(f"Loaded {len(gold_set)} gold set questions")

    client_id = await get_first_active_client_id()
    threshold = 0.75
    print(f"Client: {client_id}")
    print(f"Pipeline: cosine(0.75) → rephrase(0.75) → fallback")
    print("-" * 90)

    results = []
    stats = {
        "hit_cosine": 0, "hit_rephrase": 0, "wrong": 0, "miss": 0,
        "by_type": {
            "natural": {"hit_cosine": 0, "hit_rephrase": 0, "wrong": 0, "miss": 0},
            "typo": {"hit_cosine": 0, "hit_rephrase": 0, "wrong": 0, "miss": 0},
            "indirect": {"hit_cosine": 0, "hit_rephrase": 0, "wrong": 0, "miss": 0},
        },
    }

    start = time.time()

    for i, item in enumerate(gold_set, 1):
        question = item["test_question"]
        expected_id = item["expected_qa_id"]
        test_type = item.get("test_type", "unknown")
        matched_by = "miss"
        correct = False
        top1_id = None
        top1_sim = 0.0

        async with async_session() as db:
            # Tier 1: cosine
            hits = await search(db, client_id, question, top_k=5, threshold=threshold)

            if hits:
                top1_id = str(hits[0]["qa_id"])
                top1_sim = hits[0]["similarity"]
                if top1_id == expected_id:
                    matched_by = "cosine"
                    correct = True
                else:
                    matched_by = "wrong_cosine"
            else:
                # Tier 2: rephrase
                hits = await search_with_rephrase(db, client_id, question, top_k=5, threshold=threshold)
                if hits:
                    top1_id = str(hits[0]["qa_id"])
                    top1_sim = hits[0]["similarity"]
                    if top1_id == expected_id:
                        matched_by = "rephrase"
                        correct = True
                    else:
                        matched_by = "wrong_rephrase"
                else:
                    matched_by = "miss"

        # Update stats
        type_stats = stats["by_type"].get(test_type, stats["by_type"]["natural"])
        if matched_by == "cosine":
            stats["hit_cosine"] += 1
            type_stats["hit_cosine"] += 1
        elif matched_by == "rephrase":
            stats["hit_rephrase"] += 1
            type_stats["hit_rephrase"] += 1
        elif matched_by == "miss":
            stats["miss"] += 1
            type_stats["miss"] += 1
        else:  # wrong_cosine or wrong_rephrase
            stats["wrong"] += 1
            type_stats["wrong"] += 1

        icon = "Y" if correct else ("~" if matched_by == "miss" else "X")
        print(f"  [{i:3d}/{len(gold_set)}] {icon} {matched_by:15s} sim={top1_sim:.4f}  {test_type:8s} | {question[:50]}")

        results.append({
            "question": question,
            "test_type": test_type,
            "expected_qa_id": expected_id,
            "returned_qa_id": top1_id,
            "similarity": round(top1_sim, 6),
            "matched_by": matched_by,
            "correct": correct,
        })

    elapsed = time.time() - start
    total = len(gold_set)
    hit1 = stats["hit_cosine"] + stats["hit_rephrase"]

    print("\n" + "=" * 90)
    print("  IQ TEST — COSINE + REPHRASE PIPELINE")
    print("=" * 90)
    print(f"  Total questions:     {total}")
    print(f"  Hit@1 (correct):     {hit1}  ({hit1/total*100:.1f}%)")
    print(f"    via cosine:        {stats['hit_cosine']}")
    print(f"    via rephrase:      {stats['hit_rephrase']}")
    print(f"  Wrong answer:        {stats['wrong']}  ({stats['wrong']/total*100:.1f}%)")
    print(f"  Complete miss:       {stats['miss']}  ({stats['miss']/total*100:.1f}%)")
    print(f"  Time:                {elapsed:.1f}s  ({elapsed/total:.2f}s/q)")

    print(f"\n  {'Type':<12} {'Hit@1':>8} {'Cosine':>8} {'Rephrase':>8} {'Wrong':>8} {'Miss':>8}")
    print(f"  {'-'*12} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")
    for t in ["natural", "typo", "indirect"]:
        ts = stats["by_type"][t]
        th = ts["hit_cosine"] + ts["hit_rephrase"]
        tt = ts["hit_cosine"] + ts["hit_rephrase"] + ts["wrong"] + ts["miss"]
        print(f"  {t:<12} {th:>7} {ts['hit_cosine']:>8} {ts['hit_rephrase']:>8} {ts['wrong']:>8} {ts['miss']:>8}")

    print("=" * 90)

    output = {
        "metadata": {
            "run_date": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "client_id": str(client_id),
            "pipeline": "cosine → rephrase → fallback",
            "threshold": threshold,
            "total": total,
            "elapsed_seconds": round(elapsed, 2),
        },
        "stats": stats,
        "hit_at_1": hit1,
        "hit_at_1_pct": round(hit1 / total * 100, 2),
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\n  Results saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(run_iq_test())
