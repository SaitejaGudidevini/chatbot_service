#!/usr/bin/env python3
"""
Populate Jira KAN project with Epics -> Tasks (Stories) -> Subtasks
for the Starship Chatbot Service codebase.
"""

import os
import requests
import json
import time

JIRA_SERVER = "https://saiusual8.atlassian.net"
JIRA_LOGIN = "saiusual8@gmail.com"
JIRA_TOKEN = os.environ["JIRA_API_TOKEN"]
PROJECT_KEY = "KAN"

# Issue type IDs
EPIC_TYPE = "10002"
TASK_TYPE = "10001"
SUBTASK_TYPE = "10003"

session = requests.Session()
session.auth = (JIRA_LOGIN, JIRA_TOKEN)
session.headers.update({"Content-Type": "application/json"})

def create_issue(issue_type_id, summary, description, parent_key=None, labels=None):
    """Create a Jira issue and return its key."""
    payload = {
        "fields": {
            "project": {"key": PROJECT_KEY},
            "summary": summary,
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}]
                    }
                ]
            },
            "issuetype": {"id": issue_type_id},
        }
    }
    if parent_key:
        payload["fields"]["parent"] = {"key": parent_key}
    if labels:
        payload["fields"]["labels"] = labels

    resp = session.post(f"{JIRA_SERVER}/rest/api/3/issue", json=payload)
    if resp.status_code in (200, 201):
        key = resp.json()["key"]
        print(f"  Created {key}: {summary}")
        return key
    else:
        print(f"  FAILED ({resp.status_code}): {summary}")
        print(f"    {resp.text[:200]}")
        return None


# ============================================================
# STRUCTURE: Epic -> Story (Task) -> Task (Subtask)
# ============================================================

STRUCTURE = [
    {
        "epic": "RAG Chat Engine",
        "description": "Core conversational AI pipeline - three-tier retrieval with LLM reranking, conversation management, source transparency, and user feedback.",
        "labels": ["core"],
        "stories": [
            {
                "summary": "Three-Tier Retrieval Pipeline",
                "description": "Implement cosine similarity search (Tier 1), HyDE query rephrasing fallback (Tier 2), and generic fallback response (Tier 3) with LLM reranking at each tier.",
                "labels": ["implemented"],
                "tasks": [
                    "Cosine similarity search via pgvector (top 10 candidates, threshold 0.55)",
                    "LLM reranker integration - Gemini 2.5 Flash picks best candidate from search results",
                    "HyDE query rephrasing via Gemini (Tier 2 fallback when Tier 1 misses)",
                    "Fallback response handling (Tier 3) - return configurable fallback_answer at confidence 0.0",
                    "Wire three tiers together in POST /api/v1/chat endpoint",
                ]
            },
            {
                "summary": "Conversation Management",
                "description": "Persist every chat turn (question, answer, confidence, matched source) and provide session-based conversation history.",
                "labels": ["implemented"],
                "tasks": [
                    "Save conversation turn to DB with session_id, confidence, matched_by, source metadata",
                    "GET /api/v1/conversations/{session_id} - paginated conversation history",
                    "Link matched_qa_id foreign key to QAPair for traceability",
                ]
            },
            {
                "summary": "Source Transparency (GOV-13)",
                "description": "In admin Chat tab, display clickable source count badge showing all sources that met confidence threshold, with ranked list including confidence score, preview, and edit link.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "Add include_sources flag to ChatRequest schema",
                    "Return ranked SourceCandidate list in ChatResponse (qa_id, similarity, preview, is_selected)",
                    "Sources panel UI in Chat tab - expand/collapse, ordered by confidence descending",
                    "Edit link per source to jump to QA pair in Editor tab",
                ]
            },
            {
                "summary": "Chat Feedback (GOV-6)",
                "description": "Thumbs up/down feedback on chat responses with satisfaction stats endpoint.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "ChatFeedback model (conversation_id FK, rating +1/-1, unique constraint)",
                    "POST /api/v1/chat/feedback - submit rating per conversation turn",
                    "GET /api/v1/chat/feedback/stats - total, thumbs_up, thumbs_down, satisfaction %",
                    "Feedback buttons in Chat tab UI (thumbs up/down icons)",
                ]
            },
        ]
    },
    {
        "epic": "Content Ingestion Pipeline",
        "description": "JSON upload pipeline: parse, deduplicate topics, diff QA pairs by hash, embed new pairs via Gemini, atomic commit with version bump. Includes async progress tracking.",
        "labels": ["core"],
        "stories": [
            {
                "summary": "JSON Upload & Parsing",
                "description": "Accept JSON file upload via POST endpoint, validate format (array or {topics:[...]}), run ingestion as async background job with real-time progress updates.",
                "labels": ["implemented"],
                "tasks": [
                    "POST /api/v1/admin/clients/{cid}/upload - file upload endpoint",
                    "Support both [{topics}] and {topics:[...]} JSON formats",
                    "Async background job execution with job_id tracking",
                    "GET /api/v1/admin/upload-status/{job_id} - poll progress (queued/parsing/dedup/embedding/committing/complete)",
                    "Upload UI in Admin tab - drag-drop zone, file picker, progress bar",
                ]
            },
            {
                "summary": "Deduplication Engine",
                "description": "Auto-deduplicate topics by (name + URL), merge QA pairs by question text, and diff against existing DB records using MD5 combined_hash.",
                "labels": ["implemented"],
                "tasks": [
                    "Topic dedup - group by (topic_name, original_url), keep shortest semantic_path",
                    "QA pair dedup within topics - merge by question text",
                    "Diff against existing QAPairs by combined_hash (MD5 of question+answer)",
                    "Soft-delete removed pairs (is_active=False) that are not in new upload",
                ]
            },
            {
                "summary": "Batch Embedding & Version Management",
                "description": "Embed all new QA pairs via Gemini embedding-001 in sequential batches with progress tracking. Atomic commit with client version bump.",
                "labels": ["implemented"],
                "tasks": [
                    "Batch embedding via Gemini (sequential, progress range 40-95%)",
                    "Atomic transaction commit - all-or-nothing with version bump",
                    "Upload stats reporting (version, topics_total, qa_total, qa_new, qa_unchanged, qa_removed)",
                ]
            },
            {
                "summary": "Scoped Ingestion (GOV-11)",
                "description": "Target specific URL paths (e.g., /leadership/*) instead of whole site scrape. Reduces noise, produces fewer and more relevant QA pairs. User feedback: 'overwhelmed with editing'.",
                "labels": ["not-started", "governance"],
                "tasks": [
                    "URL path filter parameter on upload endpoint",
                    "Path matching logic (glob/regex patterns on original_url)",
                    "UI for specifying target URL paths before upload",
                ]
            },
            {
                "summary": "Junk Data Detection (GOV-10)",
                "description": "Automated scan to flag/archive scraped junk: error pages, 404s, boilerplate, login forms. Approaches: heuristic rules, confidence threshold, LLM batch scoring, embedding outlier detection.",
                "labels": ["not-started", "governance"],
                "tasks": [
                    "Heuristic junk detection rules (short content, error keywords, boilerplate patterns)",
                    "LLM-based junk scoring via Gemini batch evaluation",
                    "Embedding outlier detection (flag QA pairs far from cluster centroids)",
                    "Auto-flag junk pairs with review_status=pending for human review",
                    "Junk detection report in Admin tab",
                ]
            },
        ]
    },
    {
        "epic": "Content Governance",
        "description": "Quality control and lifecycle management: topic status workflow, QA review pipeline, bulk operations, freshness tracking, and comprehensive audit logging.",
        "labels": ["governance"],
        "stories": [
            {
                "summary": "Topic Lifecycle (GOV-4)",
                "description": "Three-state topic status: draft (hidden from chat), published (live), archived (soft-removed). Status changes logged to audit trail.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "Topic.status field (draft/published/archived) with default='published'",
                    "PATCH /api/v1/admin/clients/{cid}/topics/{tid}/status - change status endpoint",
                    "Filter search.py to only return topics with status='published'",
                    "Status badges in Editor tab (color-coded: green/yellow/gray)",
                ]
            },
            {
                "summary": "QA Review Workflow (GOV-8)",
                "description": "Three-state review pipeline for QA pairs: approved (live in chat), pending (needs review), rejected (excluded). New uploads default to pending.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "QAPair.review_status field (approved/pending/rejected)",
                    "PATCH /api/v1/admin/clients/{cid}/qa-pairs/{qid}/review - single review",
                    "PATCH /api/v1/admin/clients/{cid}/qa-pairs/bulk-review - bulk review status change",
                    "Filter search.py to only return qa_pairs with review_status='approved'",
                    "Review status badges in Editor tab (approved/pending/rejected)",
                ]
            },
            {
                "summary": "Bulk Archive & Restore (GOV-14/GOV-17)",
                "description": "Archive entire topics and/or individual QA pairs in bulk from search results. Restore archived items. Checkboxes on every item, select-all, smart confirmation dialog.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "POST /api/v1/admin/clients/{cid}/bulk-archive - accepts topic_ids + qa_pair_ids",
                    "Topics get status='archived', QA pairs get is_active=False",
                    "GET /api/v1/admin/clients/{cid}/archived - list all archived QA pairs",
                    "POST /api/v1/admin/clients/{cid}/bulk-restore - restore archived pairs",
                    "Checkbox UX in Editor: per-item, per-topic-group, select-all",
                    "Smart confirmation dialog (counts topics vs QA pairs separately)",
                ]
            },
            {
                "summary": "Freshness Tracking (GOV-7)",
                "description": "Track when topics were last reviewed. Display fresh/stale/critical badges based on reviewed_at timestamp age.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "Topic.reviewed_at nullable timestamp field",
                    "POST /api/v1/admin/clients/{cid}/topics/{tid}/review - mark as reviewed (set reviewed_at=now)",
                    "Freshness badges in Editor: fresh (<30d), stale (30-90d), critical (>90d or never)",
                ]
            },
            {
                "summary": "Audit Logging (GOV-5)",
                "description": "Comprehensive audit trail for all mutations: QA edits, deletes, uploads, status changes, reviews. Paginated viewer in Settings tab.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "AuditLog model (client_id, action, entity_type, entity_id, details JSON, created_at)",
                    "Auto-log on every mutation in admin.py (qa_edit, qa_delete, upload, status_change, review, bulk_archive, bulk_restore)",
                    "GET /api/v1/admin/clients/{cid}/audit-log - paginated (50 per page)",
                    "Audit log viewer UI in Settings tab",
                ]
            },
        ]
    },
    {
        "epic": "Search & Discovery",
        "description": "All search capabilities: keyword ILIKE, pgvector cosine similarity, RRF hybrid fusion, and smart highlight with Levenshtein fuzzy matching.",
        "labels": ["core"],
        "stories": [
            {
                "summary": "Keyword Search",
                "description": "ILIKE-based keyword search across question, answer, and topic_name fields. Snippet highlighting of matched terms.",
                "labels": ["implemented"],
                "tasks": [
                    "GET /api/v1/admin/clients/{cid}/search?q=... - keyword search endpoint",
                    "ILIKE matching on question, answer, topic_name fields",
                    "Snippet highlighting of matched terms in results",
                ]
            },
            {
                "summary": "Semantic Search (pgvector)",
                "description": "Embed query via Gemini, find nearest neighbors by cosine similarity in pgvector. Threshold filtering and top-K ranking.",
                "labels": ["implemented"],
                "tasks": [
                    "Embed search query via Gemini embed_query()",
                    "pgvector cosine similarity operator (<=> distance)",
                    "Threshold filtering (default 0.55) and top-K selection",
                    "Group results by topic with per-topic confidence average",
                ]
            },
            {
                "summary": "RRF Hybrid Search (GOV-9)",
                "description": "Reciprocal Rank Fusion combining keyword ILIKE + pgvector semantic search. RRF formula: score = 1/(60+keyword_rank) + 1/(60+semantic_rank). Relative cutoff at 60% of top fused score.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "Keyword search stage: ILIKE on question+answer, return ALL exact matches",
                    "Semantic search stage: pgvector cosine similarity, top 200 candidates",
                    "RRF fusion: score = 1/(60+kr) + 1/(60+sr), items in both get highest scores",
                    "Relative score cutoff: filter results below 60% of top fused score",
                    "POST /api/v1/admin/clients/{cid}/semantic-search endpoint (Editor toolbar)",
                ]
            },
            {
                "summary": "Smart Highlight (GOV-15)",
                "description": "Fuzzy query-to-result matching using Levenshtein edit distance. Highlights actual matched terms from results, not just raw query words. Solves typo/NL query highlighting.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "Backend _levenshtein() distance function",
                    "Backend _extract_highlight_terms() - fuzzy match query words against top 15 results",
                    "Match threshold: edit distance <= 30% of word length",
                    "Return highlight_terms array in SemanticSearchResponse",
                    "Frontend smartHighlight() uses backend terms, falls back to raw query",
                ]
            },
        ]
    },
    {
        "epic": "Admin Dashboard",
        "description": "Single-page admin application (static/index.html, ~3700 lines). Password-gated, 5 tabs: Chat, Admin, Editor, Browse, Settings. localStorage-based session.",
        "labels": ["frontend"],
        "stories": [
            {
                "summary": "Auth & Login Flow",
                "description": "Password login screen. POST /api/v1/auth/login exchanges CHAT_PASSWORD for admin_key + client_key + client_id. Stored in localStorage, auto-configures all tabs.",
                "labels": ["implemented"],
                "tasks": [
                    "Login screen UI with password field",
                    "POST /api/v1/auth/login endpoint (password -> keys exchange)",
                    "localStorage persistence of admin_api_key, client_api_key, client_id",
                    "Auto-configure all tabs on login (no manual key entry needed)",
                ]
            },
            {
                "summary": "Chat Testing Tab",
                "description": "Interactive chat interface for directors to test bot responses. Shows confidence badges, source links, feedback buttons, and expandable sources panel.",
                "labels": ["implemented"],
                "tasks": [
                    "Chat message input and response display",
                    "Confidence badge (color-coded: high green, medium yellow, low red)",
                    "Source count badge with expand/collapse sources panel",
                    "Edit link per source (jump to Editor tab)",
                    "Thumbs up/down feedback buttons per response",
                    "Session ID field (default 'web-ui-1')",
                ]
            },
            {
                "summary": "Admin Tab (Client & Upload Management)",
                "description": "Client CRUD operations, API key rotation, and JSON file upload with real-time progress tracking.",
                "labels": ["implemented"],
                "tasks": [
                    "Create client form (name input -> generates sk- API key)",
                    "Client list table with refresh and rotate-key button",
                    "Upload drag-drop zone with file picker",
                    "Real-time upload progress bar with phase descriptions",
                    "Upload stats grid (total/new/unchanged/removed counts)",
                ]
            },
            {
                "summary": "Editor Tab (QA Management)",
                "description": "Three-panel QA editor: topic list (left), QA pairs (center), search toolbar (top). Inline editing, bulk operations, archived view toggle.",
                "labels": ["implemented"],
                "tasks": [
                    "Left panel: sorted topic list with QA pair counts (active + archived)",
                    "Center panel: QA pairs for selected topic with inline edit/delete",
                    "Review status badges per QA pair (approved/pending/rejected)",
                    "Search toolbar with AI semantic search + clear button",
                    "Archived view toggle button",
                    "Bulk select checkboxes (per-item, per-topic, select-all)",
                ]
            },
            {
                "summary": "Smart Add Modal (GOV-12)",
                "description": "Three-tier QA creation: inline add per topic, Smart Add with AI-suggested topic placement (top 5 by embedding similarity), and Miller columns browser for manual selection.",
                "labels": ["implemented", "governance"],
                "tasks": [
                    "Smart Add modal UI (question + answer input fields)",
                    "AI topic suggestion: POST /api/v1/admin/clients/{cid}/suggest-topic (top 5 by cosine similarity)",
                    "Miller columns browser for manual topic selection",
                    "Unsorted inbox fallback (__unsorted__ topic per client)",
                    "New QA pairs default to review_status=pending",
                ]
            },
            {
                "summary": "Browse Tab (Tree View)",
                "description": "4-column Miller drill-down: Root -> Semantic Paths -> Topics -> QA Pairs. Preview panel floats in on QA selection.",
                "labels": ["implemented"],
                "tasks": [
                    "Miller columns UI (4 levels deep)",
                    "Semantic path hierarchy from crawler data",
                    "QA preview panel (floats in on selection)",
                ]
            },
            {
                "summary": "Settings Tab",
                "description": "Manual API key entry + validation, session ID override, health check, feedback stats display, and paginated audit log viewer.",
                "labels": ["implemented"],
                "tasks": [
                    "API key validation input with verify button",
                    "Health check button (GET /api/v1/health)",
                    "Feedback stats display (total, thumbs up/down, satisfaction %)",
                    "Audit log viewer (paginated, 50 per page)",
                ]
            },
        ]
    },
    {
        "epic": "Embedding Infrastructure",
        "description": "Three-layer embedding cache (in-memory LRU -> PostgreSQL -> Gemini API) with hash-based deduplication to minimize API calls and cost.",
        "labels": ["infrastructure"],
        "stories": [
            {
                "summary": "Gemini Embedding Service",
                "description": "Integration with Gemini embedding-001 model (3072 dimensions). Separate embed_document() and embed_query() functions for retrieval tasks.",
                "labels": ["implemented"],
                "tasks": [
                    "embed_document(text) - retrieval_document task type",
                    "embed_query(text) - retrieval_query task type",
                    "embed_documents_batch(texts) - sequential batch processing with progress logging",
                    "Max chars truncation (2000 chars) before embedding",
                ]
            },
            {
                "summary": "Three-Layer Embedding Cache",
                "description": "In-memory LRU cache (1000 entries, thread-safe) -> PostgreSQL embedding_cache table (persistent) -> Gemini API fallback. Cache stats endpoint.",
                "labels": ["implemented"],
                "tasks": [
                    "In-memory LRU cache (OrderedDict, 1000 entries, thread-safe with locks)",
                    "PostgreSQL embedding_cache table (MD5 hash key, persistent across restarts)",
                    "Cache lookup chain: memory -> postgres -> gemini API",
                    "get_cache_stats() - hit/miss counts for both cache layers",
                ]
            },
            {
                "summary": "Hash-Based Deduplication",
                "description": "MD5 hash of (question + answer) truncated to 2000 chars. Used during upload to skip re-embedding unchanged QA pairs.",
                "labels": ["implemented"],
                "tasks": [
                    "compute_combined_hash(question, answer) - MD5 of combined text",
                    "Hash comparison during upload diff to detect unchanged pairs",
                    "Skip embedding for pairs with matching hash (reuse existing embedding)",
                ]
            },
        ]
    },
    {
        "epic": "Client Management & Auth",
        "description": "Multi-tenant architecture with two auth audiences: end-users (widget, client API key) and directors (dashboard, admin API key). API key generation with sk- prefix.",
        "labels": ["core"],
        "stories": [
            {
                "summary": "Client CRUD",
                "description": "Create, list, and manage client accounts. Each client gets a unique API key (sk- prefix, secrets.token_urlsafe(32)).",
                "labels": ["implemented"],
                "tasks": [
                    "POST /api/v1/admin/clients - create client with auto-generated API key",
                    "GET /api/v1/admin/clients - list all clients (keys partially hidden)",
                    "Client model with name, api_key, is_active, active_version",
                ]
            },
            {
                "summary": "API Key Rotation",
                "description": "Rotate a client's API key on demand. Old key is immediately invalidated.",
                "labels": ["implemented"],
                "tasks": [
                    "POST /api/v1/admin/clients/{cid}/rotate-key endpoint",
                    "Generate new sk- key, invalidate old immediately",
                ]
            },
            {
                "summary": "Two-Audience Auth Model",
                "description": "Admin auth (env var ADMIN_API_KEY for dashboard/management) and Client auth (DB-lookup API key for widget/chat). Bearer token in Authorization header.",
                "labels": ["implemented"],
                "tasks": [
                    "Admin auth dependency - verify Bearer token matches ADMIN_API_KEY env var",
                    "Client auth dependency - lookup Bearer token in clients table",
                    "GET /api/v1/verify-key - lightweight client key validation",
                ]
            },
        ]
    },
    {
        "epic": "Search Quality & Testing",
        "description": "IQ benchmark framework: gold set generation, baseline/rephrase/rerank/full pipeline tests, LLM-as-a-Judge evaluation, lab reports, and running scoreboard.",
        "labels": ["quality"],
        "stories": [
            {
                "summary": "Gold Set Management",
                "description": "Generate reference question sets from existing QA pairs for benchmarking retrieval quality.",
                "labels": ["implemented"],
                "tasks": [
                    "generate_gold_set.py - build reference set from DB QA pairs",
                    "Gold set variants: 101 questions (gold_set.json), 300 questions (gold_set_300.json)",
                    "Gold set format: question, expected_answer, expected_topic, expected_qa_id",
                ]
            },
            {
                "summary": "IQ Benchmark Tests",
                "description": "Four test scripts measuring retrieval quality at each tier: baseline cosine, rephrase fallback, LLM reranker, and full three-tier pipeline.",
                "labels": ["implemented"],
                "tasks": [
                    "iq_baseline.py - measure cosine-only search quality on gold set",
                    "iq_rephrase.py - measure HyDE rephrase tier effectiveness",
                    "iq_rerank.py - measure LLM reranker improvement over baseline",
                    "iq_full.py - end-to-end three-tier pipeline test",
                    "Report: hit rate, MRR, avg confidence, per-question results",
                ]
            },
            {
                "summary": "LLM Judge Evaluation",
                "description": "Gemini-based answer evaluation on 4 dimensions (relevance, completeness, accuracy, intent_match) scored 1-5 each.",
                "labels": ["implemented"],
                "tasks": [
                    "llm_judge.py - judge_answer() with 4-dimension scoring",
                    "Gemini 2.5 Flash with JSON mode for structured evaluation output",
                    "Batch evaluation with JSON result export (judge_results_*.json)",
                ]
            },
            {
                "summary": "Lab Reports & Scoreboard",
                "description": "Structured lab reports for each retrieval experiment. Running scoreboard in diary/ tracking all IQ test results over time.",
                "labels": ["implemented"],
                "tasks": [
                    "Lab report template: hypothesis, tech stack, test set, results, strengths, weaknesses, analysis, next steps",
                    "diary/scoreboard.md - running table with all IQ test metrics",
                    "Never delete old rows - full progression history",
                ]
            },
        ]
    },
    {
        "epic": "Embeddable Chat Widget",
        "description": "JavaScript widget (widget.js) embeddable on client websites via script tag with data-client-key attribute. Shadow DOM isolation for style encapsulation.",
        "labels": ["frontend"],
        "stories": [
            {
                "summary": "Chat Widget (widget.js)",
                "description": "Shadow DOM isolated chat widget. Embed via <script src='widget.js' data-client-key='sk-...'> on any website. Cross-origin requests to chatbot API.",
                "labels": ["implemented"],
                "tasks": [
                    "Shadow DOM encapsulation (styles don't leak in or out)",
                    "data-client-key attribute for API key injection",
                    "Cross-origin request handling (CORS configured in main.py)",
                    "Chat UI: floating button, expandable chat window, message history",
                    "Widget styling (matches client branding, #E8845C accent)",
                ]
            },
        ]
    },
]


def main():
    created = {"epics": 0, "stories": 0, "tasks": 0}

    for epic_data in STRUCTURE:
        # Create Epic
        epic_key = create_issue(
            EPIC_TYPE,
            epic_data["epic"],
            epic_data["description"],
            labels=epic_data.get("labels", [])
        )
        if not epic_key:
            continue
        created["epics"] += 1
        time.sleep(0.3)

        for story_data in epic_data.get("stories", []):
            # Create Story (as Task under Epic)
            story_key = create_issue(
                TASK_TYPE,
                story_data["summary"],
                story_data["description"],
                parent_key=epic_key,
                labels=story_data.get("labels", [])
            )
            if not story_key:
                continue
            created["stories"] += 1
            time.sleep(0.3)

            for task_desc in story_data.get("tasks", []):
                # Create Task (as Subtask under Story)
                subtask_key = create_issue(
                    SUBTASK_TYPE,
                    task_desc,
                    task_desc,
                    parent_key=story_key,
                )
                if subtask_key:
                    created["tasks"] += 1
                time.sleep(0.2)

    print(f"\nDone! Created {created['epics']} epics, {created['stories']} stories, {created['tasks']} tasks")
    print(f"Total: {sum(created.values())} issues")


if __name__ == "__main__":
    main()
