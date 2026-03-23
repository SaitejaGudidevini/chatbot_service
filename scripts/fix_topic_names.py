"""
Fix truncated topic names (50-char limit) by recovering full titles from the source JSON.

Usage:
  # DRY RUN (default) — shows what would change, no DB writes
  python scripts/fix_topic_names.py

  # APPLY — actually updates the database
  python scripts/fix_topic_names.py --apply

  # RESTORE from backup
  python scripts/fix_topic_names.py --restore
"""

import asyncio
import json
import os
import re
import sys
from datetime import datetime

# ── Config ──
SOURCE_JSON = os.path.join(os.path.dirname(__file__), '..', '..', 'SYRADEMO1.json')
BACKUP_FILE = os.path.join(os.path.dirname(__file__), '..', 'topic_names_backup.json')
DATABASE_URL = os.environ.get('DATABASE_URL', '')


def extract_mappings(source_path: str) -> dict[str, str]:
    """Extract truncated → full title mappings from the source JSON."""
    with open(source_path) as f:
        data = json.load(f)

    mappings = {}
    for item in data:
        topic = item.get('topic', '').strip()
        if len(topic) < 50:
            continue

        content = item.get('browser_content', '')
        if not content:
            continue

        full_title = None

        # Strategy 1: ## Heading at start of content
        match = re.match(r'^##\s+(.+?)$', content, re.MULTILINE)
        if match:
            candidate = match.group(1).strip().strip('*').strip()
            topic_clean = topic[:25].lower().replace('-', ' ').replace("'", '')
            cand_clean = candidate[:25].lower().replace('-', ' ').replace("'", '')
            if topic_clean[:20] in cand_clean or cand_clean[:20] in topic_clean:
                full_title = candidate

        # Strategy 2: First line starts with topic prefix
        if not full_title:
            first_line = content.split('\n')[0].strip()
            first_line = re.sub(r'^#+\s*', '', first_line).strip().strip('*').strip()
            topic_prefix = topic[:20].lower().replace('-', ' ')
            if topic_prefix in first_line[:50].lower().replace('-', ' ') and len(first_line) < 150:
                full_title = first_line

        if not full_title:
            continue

        # Quality filters — reject scraper artifacts
        junk_phrases = [
            'failed to extract', 'meaning and key', 'means in this context',
            'the page at http', 'extracted content:', 'the article ',
            'key details and explanations', 'key details, features',
            "' information", "' meaning", "' are:", "navigated to",
        ]
        if any(x in full_title.lower() for x in junk_phrases):
            continue
        if len(full_title) > 150:
            continue
        # Strip markdown bold markers
        if full_title.startswith('**') and full_title.endswith('**'):
            full_title = full_title[2:-2]
        # Strip leading "The '" wrapper from scraper
        if full_title.startswith("The '") or full_title.startswith("the '"):
            inner = full_title[5:].rstrip("'").strip()
            if inner and topic[:20].lower() in inner[:25].lower():
                full_title = inner
        # Remove trailing quotes/apostrophes that are scraper artifacts
        full_title = full_title.rstrip("'\"").strip()
        # Skip if it still looks like scraper junk
        if full_title.endswith(':') or full_title.endswith(' are'):
            continue

        if len(full_title) > len(topic) and topic not in mappings:
            mappings[topic] = full_title

    return mappings


async def get_current_topics(db_url: str, client_id: str = 'd5b3b499-b72e-4f93-b3e1-112dfe96bc35') -> list[dict]:
    """Fetch topics for a specific client from the database."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(db_url)
    async with engine.connect() as conn:
        result = await conn.execute(text(
            "SELECT id, topic_name, semantic_path FROM topics WHERE client_id = :cid ORDER BY topic_name"
        ), {'cid': client_id})
        rows = result.fetchall()
    await engine.dispose()
    return [{'id': str(r[0]), 'topic_name': r[1], 'semantic_path': r[2]} for r in rows]


async def backup_topics(db_url: str, backup_path: str):
    """Save current topic names to a backup JSON file."""
    topics = await get_current_topics(db_url)
    backup = {
        'created_at': datetime.utcnow().isoformat(),
        'total': len(topics),
        'topics': topics,
    }
    with open(backup_path, 'w') as f:
        json.dump(backup, f, indent=2)
    print(f"Backup saved: {backup_path} ({len(topics)} topics)")


async def apply_updates(db_url: str, updates: list[dict]):
    """Apply topic name updates to the database."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        for u in updates:
            # Update topic_name
            await conn.execute(
                text("UPDATE topics SET topic_name = :new_name WHERE id = :tid"),
                {'new_name': u['new_name'], 'tid': u['id']}
            )
            # Also update semantic_path if it contains the truncated name
            if u.get('new_path'):
                await conn.execute(
                    text("UPDATE topics SET semantic_path = :new_path WHERE id = :tid"),
                    {'new_path': u['new_path'], 'tid': u['id']}
                )
    await engine.dispose()
    print(f"Updated {len(updates)} topics in the database.")


async def restore_from_backup(db_url: str, backup_path: str):
    """Restore topic names from backup."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    with open(backup_path) as f:
        backup = json.load(f)

    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        for topic in backup['topics']:
            await conn.execute(
                text("UPDATE topics SET topic_name = :name, semantic_path = :path WHERE id = :tid"),
                {'name': topic['topic_name'], 'path': topic['semantic_path'], 'tid': topic['id']}
            )
    await engine.dispose()
    print(f"Restored {len(backup['topics'])} topics from backup ({backup['created_at']})")


async def main():
    apply = '--apply' in sys.argv
    restore = '--restore' in sys.argv

    # Get DB URL
    db_url = DATABASE_URL
    if not db_url:
        # Try loading from .env
        env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    if line.startswith('DATABASE_URL='):
                        db_url = line.split('=', 1)[1].strip()
                        break

    if not db_url:
        print("ERROR: No DATABASE_URL found. Set it in .env or environment.")
        sys.exit(1)

    # ── Restore mode ──
    if restore:
        if not os.path.exists(BACKUP_FILE):
            print(f"ERROR: No backup file found at {BACKUP_FILE}")
            sys.exit(1)
        await restore_from_backup(db_url, BACKUP_FILE)
        return

    # ── Extract mappings from source JSON ──
    if not os.path.exists(SOURCE_JSON):
        print(f"ERROR: Source JSON not found at {SOURCE_JSON}")
        sys.exit(1)

    mappings = extract_mappings(SOURCE_JSON)
    print(f"Extracted {len(mappings)} full titles from source JSON\n")

    # ── Match against current DB topics ──
    topics = await get_current_topics(db_url)
    updates = []

    for topic in topics:
        name = topic['topic_name']
        if name in mappings:
            new_name = mappings[name]
            new_path = None
            # Update semantic_path too if it contains the truncated name
            if topic['semantic_path'] and name in topic['semantic_path']:
                new_path = topic['semantic_path'].replace(name, new_name)
            updates.append({
                'id': topic['id'],
                'old_name': name,
                'new_name': new_name,
                'old_path': topic['semantic_path'],
                'new_path': new_path,
            })

    print(f"Matched {len(updates)} topics in the database\n")
    print("=" * 100)
    for u in updates:
        print(f"  OLD: {u['old_name']}")
        print(f"  NEW: {u['new_name']}")
        if u['new_path']:
            print(f"  PATH: {u['new_path']}")
        print()

    if not apply:
        print("=" * 100)
        print(f"\nDRY RUN — {len(updates)} topics would be updated.")
        print("Run with --apply to update the database.")
        print("A backup will be created automatically before any changes.")
        return

    # ── Apply mode ──
    print("=" * 100)
    print(f"\nAPPLYING {len(updates)} updates...")

    # Backup first
    await backup_topics(db_url, BACKUP_FILE)

    # Apply
    await apply_updates(db_url, updates)

    print("\nDone! To restore original names, run:")
    print("  python scripts/fix_topic_names.py --restore")


if __name__ == '__main__':
    asyncio.run(main())
