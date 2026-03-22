"""Generate a full gold set — 3 question variants per QA pair.

Generates natural/typo/indirect variants using deterministic rules.
No LLM calls — fast and free.

Usage:
    DATABASE_URL="postgresql+asyncpg://..." venv/bin/python tests/generate_gold_set.py
"""

import asyncio
import json
import random
import re
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text
from database import async_session

random.seed(42)  # Reproducible

# ── Natural rephrase templates ──────────────────────────────────────

PREFIXES = [
    "Could you tell me about",
    "Can you explain",
    "I'd like to know about",
    "Tell me about",
    "What can you share about",
    "I'm curious about",
    "Help me understand",
    "Give me details on",
    "What do you know about",
    "I want to learn about",
]

def make_natural(question: str) -> str:
    """Rephrase by swapping question structure."""
    q = question.strip().rstrip("?").strip()

    # Try pattern-based rephrasing
    patterns = [
        (r"^What is (.+)", lambda m: f"{random.choice(PREFIXES)} {m.group(1)}?"),
        (r"^What are (.+)", lambda m: f"{random.choice(PREFIXES)} {m.group(1)}?"),
        (r"^How does (.+)", lambda m: f"Can you explain how {m.group(1)} works?"),
        (r"^How do (.+)", lambda m: f"Could you tell me how {m.group(1)}?"),
        (r"^How will (.+)", lambda m: f"What's the plan for how {m.group(1)}?"),
        (r"^How can (.+)", lambda m: f"In what ways can {m.group(1)}?"),
        (r"^Why is (.+)", lambda m: f"What's the reason {m.group(1)}?"),
        (r"^Why does (.+)", lambda m: f"What's the reason {m.group(1)}?"),
        (r"^Who is (.+)", lambda m: f"{random.choice(PREFIXES)} {m.group(1)}?"),
        (r"^Who are (.+)", lambda m: f"{random.choice(PREFIXES)} {m.group(1)}?"),
        (r"^When did (.+)", lambda m: f"What was the date when {m.group(1)}?"),
        (r"^When will (.+)", lambda m: f"What's the timeline for when {m.group(1)}?"),
        (r"^Where (.+)", lambda m: f"Can you tell me where {m.group(1)}?"),
        (r"^Which (.+)", lambda m: f"What are the {m.group(1)}?"),
    ]

    for pattern, repl in patterns:
        m = re.match(pattern, q, re.IGNORECASE)
        if m:
            return repl(m)

    # Fallback: prepend a random prefix
    # Strip leading question words
    stripped = re.sub(r"^(What|How|Why|Who|When|Where|Which|Does|Do|Is|Are|Can|Will|Did)\s+", "", q, flags=re.IGNORECASE)
    return f"{random.choice(PREFIXES)} {stripped}?"


# ── Typo generation ─────────────────────────────────────────────────

def add_typo(word: str) -> str:
    """Add a realistic typo to a word."""
    if len(word) < 4:
        return word

    typo_type = random.choice(["swap", "delete", "double", "replace"])
    chars = list(word)
    pos = random.randint(1, len(chars) - 2)  # Avoid first/last char

    if typo_type == "swap" and pos < len(chars) - 1:
        chars[pos], chars[pos + 1] = chars[pos + 1], chars[pos]
    elif typo_type == "delete":
        chars.pop(pos)
    elif typo_type == "double":
        chars.insert(pos, chars[pos])
    elif typo_type == "replace":
        nearby = {"a": "s", "s": "a", "e": "r", "r": "e", "i": "o", "o": "i",
                  "t": "r", "n": "m", "l": "k", "c": "v", "d": "s", "h": "g",
                  "u": "i", "p": "o", "g": "h", "b": "v", "m": "n", "k": "l"}
        chars[pos] = nearby.get(chars[pos].lower(), chars[pos])

    return "".join(chars)


def make_typo(question: str) -> str:
    """Add 1-2 typos to words in the question."""
    words = question.split()
    # Pick 1-2 words longer than 4 chars to typo
    candidates = [i for i, w in enumerate(words) if len(w) > 4 and w.isalpha()]
    if not candidates:
        return question

    num_typos = min(2, len(candidates))
    targets = random.sample(candidates, num_typos)

    for idx in targets:
        words[idx] = add_typo(words[idx])

    return " ".join(words)


# ── Indirect generation ─────────────────────────────────────────────

VAGUE_STARTERS = [
    "What can you tell me about the company's involvement in",
    "I'm interested in learning more about",
    "Is there any information about",
    "What's happening with",
    "Can you share details about",
    "I'd like to understand more about",
    "Tell me about recent developments in",
    "What's the situation with",
    "How is the company handling",
    "What approach is being taken for",
]

# Words that make questions specific — remove them to make indirect
SPECIFIC_MARKERS = [
    "Syra Health", "SyraHealth", "Syra Health Corp", "Syra Health's",
    "Syrenity", "SyraBot", "Dr. Dahlem", "Christine Drury", "Andrew Dahlem",
    "Priya Prasad", "Vijayapal Reddy", "Avutu Reddy", "Corben Woodhull",
]


def make_indirect(question: str) -> str:
    """Make the question vague by removing specific terms."""
    q = question.strip().rstrip("?").strip()

    # Remove specific entity names
    indirect = q
    for marker in SPECIFIC_MARKERS:
        indirect = indirect.replace(marker + "'s", "the company's")
        indirect = indirect.replace(marker, "the company")

    # Remove specific dates/quarters
    indirect = re.sub(r"in Q[1-4] 20\d{2}", "recently", indirect, flags=re.IGNORECASE)
    indirect = re.sub(r"in 20\d{2}", "recently", indirect, flags=re.IGNORECASE)
    indirect = re.sub(r"20\d{2}", "recently", indirect, flags=re.IGNORECASE)

    # If it didn't change much, use a vague starter
    if indirect == q:
        # Extract the core topic
        stripped = re.sub(r"^(What|How|Why|Who|When|Where|Which|Does|Do|Is|Are|Can|Will|Did)\s+(is|are|does|do|did|will|can|was|were)?\s*", "", q, flags=re.IGNORECASE)
        return f"{random.choice(VAGUE_STARTERS)} {stripped}?"

    return indirect + "?"


# ── Main ─────────────────────────────────────────────────────────────

async def get_all_qa_pairs():
    async with async_session() as db:
        result = await db.execute(text("""
            SELECT q.id, q.question, t.topic_name
            FROM qa_pairs q
            JOIN topics t ON q.topic_id = t.id
            WHERE q.is_active = TRUE
              AND q.embedding IS NOT NULL
              AND t.status = 'published'
              AND q.review_status = 'approved'
            ORDER BY t.topic_name, q.id
        """))
        return [
            {"qa_id": str(row[0]), "question": row[1], "topic": row[2]}
            for row in result.fetchall()
        ]


async def main():
    output_path = PROJECT_ROOT / "tests" / "gold_set_full.json"

    print("Fetching all QA pairs from database...")
    qa_pairs = await get_all_qa_pairs()
    print(f"Found {len(qa_pairs)} searchable QA pairs")

    gold_set = []
    start = time.time()

    for qa in qa_pairs:
        for test_type, generator in [("natural", make_natural), ("typo", make_typo), ("indirect", make_indirect)]:
            gold_set.append({
                "expected_qa_id": qa["qa_id"],
                "expected_topic": qa["topic"],
                "original_question": qa["question"],
                "test_question": generator(qa["question"]),
                "test_type": test_type,
            })

    elapsed = time.time() - start

    with open(output_path, "w") as f:
        json.dump(gold_set, f, indent=2)

    print(f"\n{'='*60}")
    print(f"  Generated {len(gold_set)} test questions from {len(qa_pairs)} QA pairs")
    print(f"  Natural:  {sum(1 for g in gold_set if g['test_type'] == 'natural')}")
    print(f"  Typo:     {sum(1 for g in gold_set if g['test_type'] == 'typo')}")
    print(f"  Indirect: {sum(1 for g in gold_set if g['test_type'] == 'indirect')}")
    print(f"  Time:     {elapsed:.1f}s")
    print(f"  Saved to: {output_path}")
    print(f"{'='*60}")

    # Show samples
    print("\nSamples:")
    for qa in random.sample(qa_pairs, min(3, len(qa_pairs))):
        print(f"\n  Original: {qa['question']}")
        print(f"  Natural:  {make_natural(qa['question'])}")
        print(f"  Typo:     {make_typo(qa['question'])}")
        print(f"  Indirect: {make_indirect(qa['question'])}")


if __name__ == "__main__":
    asyncio.run(main())
