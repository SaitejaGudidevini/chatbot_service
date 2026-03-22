"""IQ Test — Indirect questions only (fast iteration on reranker prompt).

Usage:
    DATABASE_URL="postgresql+asyncpg://..." venv/bin/python tests/iq_rerank_indirect.py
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

    with open(gold_path) as f:
        gold_set = [q for q in json.load(f) if q.get("test_type") == "indirect"]

    print(f"Loaded {len(gold_set)} indirect questions")

    client_id = await get_first_active_client_id()
    threshold = 0.55
    print(f"Pipeline: cosine(top10, {threshold}) → LLM rerank")
    print("-" * 95)

    correct = 0
    wrong = 0
    start = time.time()

    for i, item in enumerate(gold_set, 1):
        question = item["test_question"]
        expected_id = item["expected_qa_id"]

        async with async_session() as db:
            candidates = await search(db, client_id, question, top_k=10, threshold=threshold)
            if candidates:
                reranked = await llm_rerank(question, candidates)
                top1_id = str(reranked[0]["qa_id"]) if reranked else None
                top1_sim = reranked[0]["similarity"] if reranked else 0.0
            else:
                top1_id = None
                top1_sim = 0.0

        hit = top1_id == expected_id
        if hit:
            correct += 1
        else:
            wrong += 1

        icon = "Y" if hit else "X"
        print(f"  [{i:2d}/{len(gold_set)}] {icon} sim={top1_sim:.4f} | {question[:70]}")

    elapsed = time.time() - start
    total = len(gold_set)

    print(f"\n{'='*70}")
    print(f"  INDIRECT QUESTIONS: {correct}/{total} ({correct/total*100:.1f}%)")
    print(f"  Wrong: {wrong}  |  Time: {elapsed:.1f}s ({elapsed/total:.2f}s/q)")
    print(f"{'='*70}")


if __name__ == "__main__":
    asyncio.run(run_iq_test())
