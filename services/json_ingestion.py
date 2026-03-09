"""Parse uploaded JSON files, diff against existing data, and embed new QA pairs."""

import json
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import Client, QAPair, Topic
from services.embedding import compute_combined_hash, embed_document

logger = logging.getLogger(__name__)

# Type alias for progress callback: (status, phase, progress_pct, detail)
ProgressCallback = Callable[[str, str, int, str], None]


@dataclass
class IngestionStats:
    topics_total: int = 0
    topics_before_dedup: int = 0
    duplicates_merged: int = 0
    qa_pairs_total: int = 0
    qa_pairs_new: int = 0
    qa_pairs_unchanged: int = 0
    qa_pairs_removed: int = 0
    version: int = 0
    errors: list[str] = field(default_factory=list)


def _parse_json(raw: bytes) -> list[dict]:
    """Parse JSON supporting both legacy array and {tree, topics} format."""
    data = json.loads(raw)

    if isinstance(data, dict) and "topics" in data:
        topics = data["topics"]
    elif isinstance(data, list):
        topics = data
    else:
        raise ValueError("Unsupported JSON format — expected a list or {topics: [...]}.")

    return _deduplicate_topics(topics)


def _deduplicate_topics(topics: list[dict]) -> list[dict]:
    """Merge duplicate topics that share the same name + URL but have different semantic paths.

    The crawler often generates two entries per page:
      Entry 1: path = ".../Newsroom/Topic Name"         (original)
      Entry 2: path = ".../Newsroom/Topic Name/Topic Name"  (nested duplicate)
    Both have their own QA pairs. This function merges them into one entry,
    keeping the shorter path and combining all QA pairs (deduped by question text).
    """
    # Group by (topic_name, original_url)
    groups: dict[tuple[str, str], list[dict]] = {}
    for topic in topics:
        key = (topic.get("topic", ""), topic.get("original_url", ""))
        if key not in groups:
            groups[key] = []
        groups[key].append(topic)

    merged = []
    stats = {"total": len(topics), "duplicates_merged": 0, "qa_before": 0, "qa_after": 0}

    for (_name, _url), entries in groups.items():
        for e in entries:
            stats["qa_before"] += len(e.get("qa_pairs", []))

        if len(entries) == 1:
            merged.append(entries[0])
            stats["qa_after"] += len(entries[0].get("qa_pairs", []))
            continue

        # Multiple entries — pick the one with the shortest semantic_path as primary
        entries.sort(key=lambda e: len(e.get("semantic_path", "")))
        primary = entries[0]

        # Merge QA pairs from all duplicates, dedup by question text
        seen_questions: set[str] = set()
        combined_qa: list[dict] = []
        for entry in entries:
            for qa in entry.get("qa_pairs", []):
                q = qa.get("question", "").strip().lower()
                if q and q not in seen_questions:
                    seen_questions.add(q)
                    combined_qa.append(qa)

        primary["qa_pairs"] = combined_qa
        # Keep the richer browser_content (longer one)
        longest_content = max(entries, key=lambda e: len(e.get("browser_content", "") or ""))
        primary["browser_content"] = longest_content.get("browser_content", "")

        merged.append(primary)
        stats["duplicates_merged"] += len(entries) - 1
        stats["qa_after"] += len(combined_qa)

    if stats["duplicates_merged"] > 0:
        logger.info(
            "Dedup: %d topics → %d (merged %d duplicates, QA: %d → %d)",
            stats["total"], len(merged), stats["duplicates_merged"],
            stats["qa_before"], stats["qa_after"],
        )

    return merged


async def ingest(
    db: AsyncSession,
    client_id: uuid.UUID,
    raw_json: bytes,
    on_progress: ProgressCallback | None = None,
) -> IngestionStats:
    """Full ingestion pipeline: parse → diff → embed new → atomic commit."""
    stats = IngestionStats()

    def _report(status: str, phase: str, pct: int, detail: str = "") -> None:
        if on_progress:
            on_progress(status, phase, pct, detail)

    # 1. Parse JSON (includes automatic deduplication)
    _report("parsing", "Parsing JSON...", 5)
    raw_data = json.loads(raw_json)
    if isinstance(raw_data, dict) and "topics" in raw_data:
        raw_list = raw_data["topics"]
    elif isinstance(raw_data, list):
        raw_list = raw_data
    else:
        raise ValueError("Unsupported JSON format — expected a list or {topics: [...]}.")
    stats.topics_before_dedup = len(raw_list)

    _report("dedup", "Deduplicating topics...", 10, f"{len(raw_list)} topics found")
    topics_data = _deduplicate_topics(raw_list)
    stats.topics_total = len(topics_data)
    stats.duplicates_merged = stats.topics_before_dedup - stats.topics_total

    # 2. Bump client version
    _report("processing", "Preparing database...", 15)
    client = await db.get(Client, client_id)
    if client is None:
        raise ValueError(f"Client {client_id} not found")
    new_version = client.active_version + 1
    client.active_version = new_version
    stats.version = new_version

    # 3. Build lookup of existing active hashes → QAPair ids
    existing_rows = (
        await db.execute(
            select(QAPair.id, QAPair.combined_hash).where(
                QAPair.client_id == client_id,
                QAPair.is_active == True,  # noqa: E712
            )
        )
    ).all()
    existing_hash_map: dict[str, uuid.UUID] = {row.combined_hash: row.id for row in existing_rows}
    seen_hashes: set[str] = set()

    # 4. Deactivate old topics for this client
    await db.execute(
        update(Topic)
        .where(Topic.client_id == client_id, Topic.is_active == True)  # noqa: E712
        .values(is_active=False)
    )

    # 5. Walk topics and build new QA pairs
    _report("processing", "Processing topics...", 20, f"0/{stats.topics_total} topics")
    new_pairs_to_embed: list[tuple[QAPair, str]] = []  # (pair, text_to_embed)

    for topic_idx, topic_data in enumerate(topics_data):
        topic = Topic(
            client_id=client_id,
            topic_index=topic_idx,
            topic_name=topic_data.get("topic", ""),
            semantic_path=topic_data.get("semantic_path", ""),
            original_url=topic_data.get("original_url", ""),
            browser_content=topic_data.get("browser_content", ""),
            version=new_version,
            is_active=True,
        )
        db.add(topic)
        await db.flush()  # get topic.id

        for qa_idx, qa_data in enumerate(topic_data.get("qa_pairs", [])):
            question = qa_data["question"]
            answer = qa_data["answer"]
            combined_hash = compute_combined_hash(question, answer)
            seen_hashes.add(combined_hash)

            if combined_hash in existing_hash_map:
                # Unchanged — bump version on existing row, keep embedding
                old_id = existing_hash_map[combined_hash]
                await db.execute(
                    update(QAPair)
                    .where(QAPair.id == old_id)
                    .values(
                        topic_id=topic.id,
                        version=new_version,
                        is_active=True,
                        qa_index=qa_idx,
                        is_bucketed=qa_data.get("is_bucketed", False),
                        bucket_id=qa_data.get("bucket_id"),
                    )
                )
                stats.qa_pairs_unchanged += 1
            else:
                # New — need embedding
                pair = QAPair(
                    client_id=client_id,
                    topic_id=topic.id,
                    question=question,
                    answer=answer,
                    qa_index=qa_idx,
                    is_bucketed=qa_data.get("is_bucketed", False),
                    bucket_id=qa_data.get("bucket_id"),
                    combined_hash=combined_hash,
                    version=new_version,
                    is_active=True,
                )
                db.add(pair)
                combined_text = f"{question} {answer}"[:2000]
                new_pairs_to_embed.append((pair, combined_text))

            stats.qa_pairs_total += 1

        # Report topic processing progress (20-40% range)
        if (topic_idx + 1) % 20 == 0 or topic_idx == len(topics_data) - 1:
            pct = 20 + int(20 * (topic_idx + 1) / len(topics_data))
            _report("processing", "Processing topics...", pct,
                    f"{topic_idx + 1}/{stats.topics_total} topics")

    # 6. Soft-delete removed pairs (hash no longer present)
    removed_hashes = set(existing_hash_map.keys()) - seen_hashes
    if removed_hashes:
        removed_ids = [existing_hash_map[h] for h in removed_hashes]
        await db.execute(
            update(QAPair)
            .where(QAPair.id.in_(removed_ids))
            .values(is_active=False)
        )
        stats.qa_pairs_removed = len(removed_ids)

    # 7. Embed new pairs (40-95% range — this is the slow part)
    if new_pairs_to_embed:
        total_to_embed = len(new_pairs_to_embed)
        logger.info("Embedding %d new QA pairs...", total_to_embed)
        _report("embedding", "Embedding new QA pairs...", 40,
                f"0/{total_to_embed} embedded")

        for i, (pair, text) in enumerate(new_pairs_to_embed):
            try:
                pair.embedding = await embed_document(text)
            except Exception as e:
                logger.error("Embedding failed for doc %d: %s", i, e)
                from config import settings
                pair.embedding = [0.0] * settings.embedding_dim

            # Report embedding progress
            if (i + 1) % 5 == 0 or i == total_to_embed - 1:
                pct = 40 + int(55 * (i + 1) / total_to_embed)
                _report("embedding", "Embedding new QA pairs...", pct,
                        f"{i + 1}/{total_to_embed} embedded")

        stats.qa_pairs_new = total_to_embed
    else:
        _report("embedding", "No new embeddings needed", 95)

    # 8. Atomic commit
    _report("committing", "Saving to database...", 97)
    await db.commit()

    _report("complete", "Upload complete!", 100,
            f"v{stats.version}: {stats.qa_pairs_new} new, "
            f"{stats.qa_pairs_unchanged} unchanged, {stats.qa_pairs_removed} removed")

    logger.info(
        "Ingestion complete v%d: %d topics, %d total QA (%d new, %d unchanged, %d removed)",
        stats.version,
        stats.topics_total,
        stats.qa_pairs_total,
        stats.qa_pairs_new,
        stats.qa_pairs_unchanged,
        stats.qa_pairs_removed,
    )
    return stats
