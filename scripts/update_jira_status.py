#!/usr/bin/env python3
"""
Update Jira KAN issue statuses based on what's actually live on main branch.

Main branch analysis (2026-03-20):
- Chat: simple cosine search only (no three-tier, no reranker, no rephrase)
- Editor: RRF hybrid search + smart highlight live
- All governance (GOV-4 through GOV-8, GOV-9, GOV-12, GOV-13, GOV-14, GOV-15) live
- Embedding service with caching: live
- Widget: live
- Dashboard: all 5 tabs live
- Client management + auth: live
- NOT on main: three-tier chat, llm_reranker.py, search_hyde.py, search_rrf.py (as service),
  GOV-10, GOV-11, advanced IQ tests, gold sets, lab reports, bulk-restore
"""

import os
import requests
import time

JIRA_SERVER = "https://saiusual8.atlassian.net"
JIRA_LOGIN = "saiusual8@gmail.com"
JIRA_TOKEN = os.environ["JIRA_API_TOKEN"]

DONE = "31"
IN_PROGRESS = "21"
TO_DO = "11"

session = requests.Session()
session.auth = (JIRA_LOGIN, JIRA_TOKEN)
session.headers.update({"Content-Type": "application/json"})


def transition(key, transition_id, status_name):
    resp = session.post(
        f"{JIRA_SERVER}/rest/api/3/issue/{key}/transitions",
        json={"transition": {"id": transition_id}}
    )
    if resp.status_code == 204:
        print(f"  {key} -> {status_name}")
    else:
        print(f"  FAILED {key} -> {status_name}: {resp.status_code} {resp.text[:100]}")
    time.sleep(0.15)


# =============================================================
# EPIC 1: RAG Chat Engine (KAN-15) -> IN PROGRESS
#   Main has cosine search + feedback + conversations + sources
#   But NOT three-tier retrieval (no reranker, no rephrase in chat)
# =============================================================

updates = [
    # --- EPIC 1: RAG Chat Engine ---
    ("KAN-15", IN_PROGRESS, "In Progress"),  # Epic: partial (no three-tier)

    # Story: Three-Tier Retrieval Pipeline -> In Progress
    ("KAN-16", IN_PROGRESS, "In Progress"),
    ("KAN-17", DONE, "Done"),       # Cosine search IS on main (simple search.py)
    ("KAN-18", TO_DO, "To Do"),     # LLM reranker NOT wired to chat on main
    ("KAN-19", TO_DO, "To Do"),     # HyDE rephrase NOT on main
    ("KAN-20", DONE, "Done"),       # Fallback IS on main (fallback_answer in config)
    ("KAN-21", TO_DO, "To Do"),     # Three tiers NOT wired on main

    # Story: Conversation Management -> Done
    ("KAN-22", DONE, "Done"),
    ("KAN-23", DONE, "Done"),       # Save conversation turn
    ("KAN-24", DONE, "Done"),       # GET conversations
    ("KAN-25", DONE, "Done"),       # matched_qa_id FK

    # Story: Source Transparency GOV-13 -> Done
    ("KAN-26", DONE, "Done"),
    ("KAN-27", DONE, "Done"),       # include_sources flag
    ("KAN-28", DONE, "Done"),       # SourceCandidate list
    ("KAN-29", DONE, "Done"),       # Sources panel UI
    ("KAN-30", DONE, "Done"),       # Edit link per source

    # Story: Chat Feedback GOV-6 -> Done
    ("KAN-31", DONE, "Done"),
    ("KAN-32", DONE, "Done"),       # ChatFeedback model
    ("KAN-33", DONE, "Done"),       # POST feedback
    ("KAN-34", DONE, "Done"),       # GET feedback stats
    ("KAN-35", DONE, "Done"),       # Feedback buttons UI

    # --- EPIC 2: Content Ingestion Pipeline ---
    ("KAN-36", IN_PROGRESS, "In Progress"),  # Epic: GOV-10/11 not started

    # Story: JSON Upload & Parsing -> Done
    ("KAN-37", DONE, "Done"),
    ("KAN-38", DONE, "Done"),       # Upload endpoint
    ("KAN-39", DONE, "Done"),       # Both JSON formats
    ("KAN-40", DONE, "Done"),       # Async background job
    ("KAN-41", DONE, "Done"),       # Upload status polling
    ("KAN-42", DONE, "Done"),       # Upload UI

    # Story: Deduplication Engine -> Done
    ("KAN-43", DONE, "Done"),
    ("KAN-44", DONE, "Done"),       # Topic dedup
    ("KAN-45", DONE, "Done"),       # QA dedup
    ("KAN-46", DONE, "Done"),       # Hash diff
    ("KAN-47", DONE, "Done"),       # Soft-delete removed

    # Story: Batch Embedding & Version Mgmt -> Done
    ("KAN-48", DONE, "Done"),
    ("KAN-49", DONE, "Done"),       # Batch embedding
    ("KAN-50", DONE, "Done"),       # Atomic commit
    ("KAN-51", DONE, "Done"),       # Upload stats

    # Story: Scoped Ingestion GOV-11 -> To Do
    ("KAN-52", TO_DO, "To Do"),
    ("KAN-53", TO_DO, "To Do"),     # URL path filter
    ("KAN-54", TO_DO, "To Do"),     # Path matching
    ("KAN-55", TO_DO, "To Do"),     # UI for URL paths

    # Story: Junk Data Detection GOV-10 -> To Do
    ("KAN-56", TO_DO, "To Do"),
    ("KAN-57", TO_DO, "To Do"),     # Heuristic rules
    ("KAN-58", TO_DO, "To Do"),     # LLM scoring
    ("KAN-59", TO_DO, "To Do"),     # Embedding outliers
    ("KAN-60", TO_DO, "To Do"),     # Auto-flag
    ("KAN-61", TO_DO, "To Do"),     # Junk report UI

    # --- EPIC 3: Content Governance ---
    ("KAN-62", DONE, "Done"),       # Epic: all governance live

    # Story: Topic Lifecycle GOV-4 -> Done
    ("KAN-63", DONE, "Done"),
    ("KAN-64", DONE, "Done"),       # status field
    ("KAN-65", DONE, "Done"),       # status endpoint
    ("KAN-66", DONE, "Done"),       # search filter
    ("KAN-67", DONE, "Done"),       # status badges

    # Story: QA Review Workflow GOV-8 -> Done
    ("KAN-68", DONE, "Done"),
    ("KAN-69", DONE, "Done"),       # review_status field
    ("KAN-70", DONE, "Done"),       # single review
    ("KAN-71", DONE, "Done"),       # bulk review
    ("KAN-72", DONE, "Done"),       # search filter
    ("KAN-73", DONE, "Done"),       # review badges

    # Story: Bulk Archive & Restore GOV-14/17 -> In Progress
    ("KAN-74", IN_PROGRESS, "In Progress"),  # bulk-restore not confirmed on main
    ("KAN-75", DONE, "Done"),       # bulk-archive endpoint
    ("KAN-76", DONE, "Done"),       # status/is_active toggles
    ("KAN-77", TO_DO, "To Do"),     # GET archived endpoint - not confirmed on main
    ("KAN-78", TO_DO, "To Do"),     # bulk-restore endpoint - not confirmed on main
    ("KAN-79", DONE, "Done"),       # Checkbox UX
    ("KAN-80", DONE, "Done"),       # Confirmation dialog

    # Story: Freshness Tracking GOV-7 -> Done
    ("KAN-81", DONE, "Done"),
    ("KAN-82", DONE, "Done"),       # reviewed_at field
    ("KAN-83", DONE, "Done"),       # review endpoint
    ("KAN-84", DONE, "Done"),       # freshness badges

    # Story: Audit Logging GOV-5 -> Done
    ("KAN-85", DONE, "Done"),
    ("KAN-86", DONE, "Done"),       # AuditLog model
    ("KAN-87", DONE, "Done"),       # Auto-log mutations
    ("KAN-88", DONE, "Done"),       # GET audit-log
    ("KAN-89", DONE, "Done"),       # Audit log UI

    # --- EPIC 4: Search & Discovery ---
    ("KAN-90", DONE, "Done"),       # Epic: all search live

    # Story: Keyword Search -> Done
    ("KAN-91", DONE, "Done"),
    ("KAN-92", DONE, "Done"),       # search endpoint
    ("KAN-93", DONE, "Done"),       # ILIKE matching
    ("KAN-94", DONE, "Done"),       # snippet highlighting

    # Story: Semantic Search -> Done
    ("KAN-95", DONE, "Done"),
    ("KAN-96", DONE, "Done"),       # embed query
    ("KAN-97", DONE, "Done"),       # cosine operator
    ("KAN-98", DONE, "Done"),       # threshold + top-K
    ("KAN-99", DONE, "Done"),       # group by topic

    # Story: RRF Hybrid Search GOV-9 -> Done
    ("KAN-100", DONE, "Done"),
    ("KAN-101", DONE, "Done"),      # keyword stage
    ("KAN-102", DONE, "Done"),      # semantic stage
    ("KAN-103", DONE, "Done"),      # RRF fusion
    ("KAN-104", DONE, "Done"),      # relative cutoff
    ("KAN-105", DONE, "Done"),      # semantic-search endpoint

    # Story: Smart Highlight GOV-15 -> Done
    ("KAN-106", DONE, "Done"),
    ("KAN-107", DONE, "Done"),      # levenshtein
    ("KAN-108", DONE, "Done"),      # extract_highlight_terms
    ("KAN-109", DONE, "Done"),      # match threshold
    ("KAN-110", DONE, "Done"),      # highlight_terms response
    ("KAN-111", DONE, "Done"),      # frontend smartHighlight

    # --- EPIC 5: Admin Dashboard ---
    ("KAN-112", DONE, "Done"),      # Epic: all tabs live

    # Story: Auth & Login -> Done
    ("KAN-113", DONE, "Done"),
    ("KAN-114", DONE, "Done"),      # login UI
    ("KAN-115", DONE, "Done"),      # login endpoint
    ("KAN-116", DONE, "Done"),      # localStorage
    ("KAN-117", DONE, "Done"),      # auto-configure

    # Story: Chat Testing Tab -> Done
    ("KAN-118", DONE, "Done"),
    ("KAN-119", DONE, "Done"),      # chat input/response
    ("KAN-120", DONE, "Done"),      # confidence badge
    ("KAN-121", DONE, "Done"),      # source count badge
    ("KAN-122", DONE, "Done"),      # edit link
    ("KAN-123", DONE, "Done"),      # feedback buttons
    ("KAN-124", DONE, "Done"),      # session ID field

    # Story: Admin Tab -> Done
    ("KAN-125", DONE, "Done"),
    ("KAN-126", DONE, "Done"),      # create client form
    ("KAN-127", DONE, "Done"),      # client list table
    ("KAN-128", DONE, "Done"),      # upload drag-drop
    ("KAN-129", DONE, "Done"),      # progress bar
    ("KAN-130", DONE, "Done"),      # upload stats

    # Story: Editor Tab -> Done
    ("KAN-131", DONE, "Done"),
    ("KAN-132", DONE, "Done"),      # topic list panel
    ("KAN-133", DONE, "Done"),      # inline edit/delete
    ("KAN-134", DONE, "Done"),      # review badges
    ("KAN-135", DONE, "Done"),      # search toolbar
    ("KAN-136", DONE, "Done"),      # archived view
    ("KAN-137", DONE, "Done"),      # bulk checkboxes

    # Story: Smart Add Modal GOV-12 -> Done
    ("KAN-138", DONE, "Done"),
    ("KAN-139", DONE, "Done"),      # modal UI
    ("KAN-140", DONE, "Done"),      # AI suggest-topic
    ("KAN-141", DONE, "Done"),      # Miller columns
    ("KAN-142", DONE, "Done"),      # unsorted inbox
    ("KAN-143", DONE, "Done"),      # pending default

    # Story: Browse Tab -> Done
    ("KAN-144", DONE, "Done"),
    ("KAN-145", DONE, "Done"),      # Miller columns UI
    ("KAN-146", DONE, "Done"),      # semantic paths
    ("KAN-147", DONE, "Done"),      # QA preview panel

    # Story: Settings Tab -> Done
    ("KAN-148", DONE, "Done"),
    ("KAN-149", DONE, "Done"),      # API key validation
    ("KAN-150", DONE, "Done"),      # health check
    ("KAN-151", DONE, "Done"),      # feedback stats
    ("KAN-152", DONE, "Done"),      # audit log viewer

    # --- EPIC 6: Embedding Infrastructure ---
    ("KAN-153", DONE, "Done"),      # Epic: fully live

    # Story: Gemini Embedding Service -> Done
    ("KAN-154", DONE, "Done"),
    ("KAN-155", DONE, "Done"),      # embed_document
    ("KAN-156", DONE, "Done"),      # embed_query
    ("KAN-157", DONE, "Done"),      # batch embedding
    ("KAN-158", DONE, "Done"),      # max chars truncation

    # Story: Three-Layer Cache -> Done
    ("KAN-159", DONE, "Done"),
    ("KAN-160", DONE, "Done"),      # in-memory LRU
    ("KAN-161", DONE, "Done"),      # postgres cache
    ("KAN-162", DONE, "Done"),      # cache chain
    ("KAN-163", DONE, "Done"),      # cache stats

    # Story: Hash-Based Dedup -> Done
    ("KAN-164", DONE, "Done"),
    ("KAN-165", DONE, "Done"),      # combined_hash
    ("KAN-166", DONE, "Done"),      # hash comparison
    ("KAN-167", DONE, "Done"),      # skip re-embedding

    # --- EPIC 7: Client Management & Auth ---
    ("KAN-168", DONE, "Done"),      # Epic: fully live

    # Story: Client CRUD -> Done
    ("KAN-169", DONE, "Done"),
    ("KAN-170", DONE, "Done"),      # create client
    ("KAN-171", DONE, "Done"),      # list clients
    ("KAN-172", DONE, "Done"),      # Client model

    # Story: API Key Rotation -> Done
    ("KAN-173", DONE, "Done"),
    ("KAN-174", DONE, "Done"),      # rotate-key endpoint
    ("KAN-175", DONE, "Done"),      # generate new key

    # Story: Two-Audience Auth -> Done
    ("KAN-176", DONE, "Done"),
    ("KAN-177", DONE, "Done"),      # admin auth
    ("KAN-178", DONE, "Done"),      # client auth
    ("KAN-179", DONE, "Done"),      # verify-key

    # --- EPIC 8: Search Quality & Testing ---
    ("KAN-180", TO_DO, "To Do"),    # Epic: test files NOT on main

    # Story: Gold Set Management -> To Do (not on main)
    ("KAN-181", TO_DO, "To Do"),
    ("KAN-182", TO_DO, "To Do"),    # generate_gold_set.py
    ("KAN-183", TO_DO, "To Do"),    # gold set variants
    ("KAN-184", TO_DO, "To Do"),    # gold set format

    # Story: IQ Benchmark Tests -> To Do (not on main)
    ("KAN-185", TO_DO, "To Do"),
    ("KAN-186", TO_DO, "To Do"),    # iq_baseline
    ("KAN-187", TO_DO, "To Do"),    # iq_rephrase
    ("KAN-188", TO_DO, "To Do"),    # iq_rerank
    ("KAN-189", TO_DO, "To Do"),    # iq_full
    ("KAN-190", TO_DO, "To Do"),    # report metrics

    # Story: LLM Judge Evaluation -> In Progress (service deployed, not integrated)
    ("KAN-191", IN_PROGRESS, "In Progress"),
    ("KAN-192", DONE, "Done"),      # llm_judge.py exists on main
    ("KAN-193", DONE, "Done"),      # Gemini Flash JSON mode
    ("KAN-194", TO_DO, "To Do"),    # Batch evaluation export (files not on main)

    # Story: Lab Reports & Scoreboard -> To Do (not on main)
    ("KAN-195", TO_DO, "To Do"),
    ("KAN-196", TO_DO, "To Do"),    # lab report template
    ("KAN-197", TO_DO, "To Do"),    # scoreboard
    ("KAN-198", TO_DO, "To Do"),    # never delete rows

    # --- EPIC 9: Embeddable Chat Widget ---
    ("KAN-199", DONE, "Done"),      # Epic: widget live

    # Story: Chat Widget -> Done
    ("KAN-200", DONE, "Done"),
    ("KAN-201", DONE, "Done"),      # Shadow DOM
    ("KAN-202", DONE, "Done"),      # data-client-key
    ("KAN-203", DONE, "Done"),      # CORS
    ("KAN-204", DONE, "Done"),      # chat UI
    ("KAN-205", DONE, "Done"),      # widget styling
]


def main():
    counts = {"Done": 0, "In Progress": 0, "To Do": 0}

    for key, transition_id, status_name in updates:
        # Skip To Do since that's the default status
        if transition_id == TO_DO:
            counts["To Do"] += 1
            continue
        transition(key, transition_id, status_name)
        counts[status_name] += 1

    print(f"\nUpdate complete!")
    print(f"  Done: {counts['Done']}")
    print(f"  In Progress: {counts['In Progress']}")
    print(f"  To Do: {counts['To Do']} (already default, skipped)")
    print(f"  Total: {sum(counts.values())}")


if __name__ == "__main__":
    main()
