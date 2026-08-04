#!/usr/bin/env python3
"""
Sync Jira KAN project → Obsidian vault.
Pulls all epics/stories/tasks from Jira and updates:
  - 00 - Home.md (epic status table)
  - Product/Progress Tracker.md (shipped/in-progress/planned checklists)

Run manually or via cron:
  */30 * * * * cd /Users/saiteja/Documents/Dev/StarshipChatbot/chatbot_service && ./venv/bin/python3 scripts/sync_jira_to_obsidian.py
"""

import os
import requests
import json
from datetime import datetime
from collections import defaultdict

JIRA_SERVER = "https://saiusual8.atlassian.net"
JIRA_LOGIN = "saiusual8@gmail.com"
JIRA_TOKEN = os.environ["JIRA_API_TOKEN"]
VAULT = "/Users/saiteja/Documents/Obsidian Vault"

session = requests.Session()
session.auth = (JIRA_LOGIN, JIRA_TOKEN)

# ── Map epic names to Obsidian page names ──
EPIC_TO_PAGE = {
    "RAG Chat Engine": "Intelligent Chat",
    "Content Ingestion Pipeline": "Content Management",
    "Content Governance": "Quality & Governance",
    "Search & Discovery": "Smart Search",
    "Admin Dashboard": "Dashboard",
    "Embedding Infrastructure": "Embedding Infrastructure",
    "Client Management & Auth": "Client Management",
    "Search Quality & Testing": "Answer Quality Program",
    "Embeddable Chat Widget": "Chat Widget",
}


def fetch_all_issues():
    """Fetch all KAN issues (epics, tasks, subtasks)."""
    issues = []
    next_token = None
    while True:
        params = {
            "jql": "project=KAN ORDER BY created ASC",
            "maxResults": 100,
            "fields": "summary,status,issuetype,parent,labels",
        }
        if next_token:
            params["nextPageToken"] = next_token
        resp = session.get(f"{JIRA_SERVER}/rest/api/3/search/jql", params=params)
        if resp.status_code != 200:
            print(f"Error fetching issues: {resp.status_code}")
            return []
        data = resp.json()
        issues.extend(data.get("issues", []))
        if data.get("isLast", True):
            break
        next_token = data.get("nextPageToken")
        if not next_token:
            break
    return issues


def build_hierarchy(issues):
    """Organize issues into epics → stories → tasks."""
    epics = {}
    stories = {}
    tasks = []

    for issue in issues:
        f = issue["fields"]
        itype = f["issuetype"]["name"]
        status = f["status"]["name"]
        summary = f["summary"]
        key = issue["key"]
        parent_key = f.get("parent", {}).get("key") if f.get("parent") else None
        labels = f.get("labels", [])

        item = {
            "key": key,
            "summary": summary,
            "status": status,
            "type": itype,
            "parent": parent_key,
            "labels": labels,
            "children": [],
        }

        if itype == "Epic":
            epics[key] = item
        elif itype == "Task":
            stories[key] = item
        elif itype == "Subtask":
            tasks.append(item)

    # Link tasks → stories
    for task in tasks:
        if task["parent"] in stories:
            stories[task["parent"]]["children"].append(task)

    # Link stories → epics
    for story in stories.values():
        if story["parent"] in epics:
            epics[story["parent"]]["children"].append(story)

    return epics


def epic_status_emoji(status):
    if status == "Done":
        return "Done"
    elif status == "In Progress":
        return "In Progress"
    elif status == "Parked":
        return "Parked"
    return "To Do"


def count_statuses(epic):
    """Count Done/In Progress/To Do across all children recursively."""
    counts = {"Done": 0, "In Progress": 0, "To Do": 0, "Parked": 0, "total": 0}
    for story in epic["children"]:
        for task in story["children"]:
            counts[task["status"]] = counts.get(task["status"], 0) + 1
            counts["total"] += 1
        # Count story itself
        counts[story["status"]] = counts.get(story["status"], 0) + 1
        counts["total"] += 1
    return counts


def generate_home(epics):
    """Generate the 00 - Home.md file."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        "# Starship Chatbot — Product Overview",
        "",
        "> An intelligent Q&A chatbot platform that helps organizations deliver instant, accurate answers to their customers — powered by AI.",
        "",
        "---",
        "",
        "## What We're Building",
        "",
        "A chatbot platform where businesses can:",
        "- Upload their website content and get an AI chatbot instantly",
        "- Embed a chat widget on their website with one line of code",
        "- Manage, curate, and govern their knowledge base through a dashboard",
        "- Track answer quality and user satisfaction in real time",
        "",
        "---",
        "",
        "## Product Areas",
        "",
        "| Area | Status | Progress | Jira |",
        "|------|--------|----------|------|",
    ]

    for key in sorted(epics.keys(), key=lambda k: int(k.split("-")[1])):
        epic = epics[key]
        page = EPIC_TO_PAGE.get(epic["summary"], epic["summary"])
        status = epic_status_emoji(epic["status"])
        counts = count_statuses(epic)
        done = counts.get("Done", 0)
        total = counts.get("total", 0)
        pct = f"{done}/{total}" if total > 0 else "—"
        lines.append(
            f"| [[{page}]] | {status} | {pct} done | [{key}](https://saiusual8.atlassian.net/browse/{key}) |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Roadmap",
        "",
        "| Initiative | Status | Impact |",
        "|------------|--------|--------|",
        "| Smart Answer Matching (3-tier) | In Progress | Better answers for tricky questions |",
        "| Junk Content Detection | Planned | Cleaner knowledge base, less manual work |",
        "| Targeted Content Import | Planned | Import only what matters, not the whole site |",
        "",
        "---",
        "",
        "## Key Metrics",
        "",
        "| Metric | Where to find |",
        "|--------|--------------|",
        "| User satisfaction | Dashboard → Settings → Feedback Stats |",
        "| Answer confidence | Dashboard → Chat tab (per response) |",
        "| Content freshness | Dashboard → Editor tab (badges per topic) |",
        "| Audit trail | Dashboard → Settings → Audit Log |",
        "",
        "---",
        "",
        "## For Clients",
        "- [[What Clients Get]] — capabilities overview",
        "- [[How It Works]] — simplified product flow",
        "- [[Progress Tracker]] — what's shipped vs coming next",
        "",
        f"*Last synced from Jira: {now}*",
    ])

    return "\n".join(lines)


def generate_progress_tracker(epics):
    """Generate the Product/Progress Tracker.md file."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    shipped = []      # Stories that are Done
    in_progress = []   # Stories that are In Progress
    planned = []       # Stories that are To Do

    for key in sorted(epics.keys(), key=lambda k: int(k.split("-")[1])):
        epic = epics[key]
        page = EPIC_TO_PAGE.get(epic["summary"], epic["summary"])

        for story in epic["children"]:
            entry = {
                "summary": story["summary"],
                "key": story["key"],
                "epic": page,
                "status": story["status"],
                "tasks_done": sum(1 for t in story["children"] if t["status"] == "Done"),
                "tasks_total": len(story["children"]),
            }

            if story["status"] == "Done":
                shipped.append(entry)
            elif story["status"] == "In Progress":
                in_progress.append(entry)
            else:
                planned.append(entry)

    lines = [
        "# Progress Tracker",
        "",
        f"> What's shipped, what's in progress, and what's coming next.",
        "",
        "---",
        "",
        f"## Shipped ({len(shipped)} stories)",
        "",
    ]

    # Group shipped by epic
    shipped_by_epic = defaultdict(list)
    for s in shipped:
        shipped_by_epic[s["epic"]].append(s)

    for epic_name, stories in shipped_by_epic.items():
        lines.append(f"### {epic_name}")
        for s in stories:
            lines.append(f"- [x] {s['summary']} ({s['tasks_done']}/{s['tasks_total']} tasks) — [{s['key']}](https://saiusual8.atlassian.net/browse/{s['key']})")
        lines.append("")

    lines.extend([
        "---",
        "",
        f"## In Progress ({len(in_progress)} stories)",
        "",
    ])

    for s in in_progress:
        lines.append(f"- [ ] **{s['summary']}** ({s['tasks_done']}/{s['tasks_total']} tasks) — [{s['key']}](https://saiusual8.atlassian.net/browse/{s['key']}) ([[{s['epic']}]])")

    lines.extend([
        "",
        "---",
        "",
        f"## Planned ({len(planned)} stories)",
        "",
    ])

    planned_by_epic = defaultdict(list)
    for s in planned:
        planned_by_epic[s["epic"]].append(s)

    for epic_name, stories in planned_by_epic.items():
        lines.append(f"### {epic_name}")
        for s in stories:
            lines.append(f"- [ ] {s['summary']} ({s['tasks_total']} tasks) — [{s['key']}](https://saiusual8.atlassian.net/browse/{s['key']})")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## Related",
        "- [[What Clients Get]] — full capabilities",
        "- [[How It Works]] — product flow",
        "- [[00 - Home]] — main overview",
        "",
        f"*Last synced from Jira: {now}*",
    ])

    return "\n".join(lines)


def main():
    print("Fetching Jira issues...")
    issues = fetch_all_issues()
    if not issues:
        print("No issues found or error fetching.")
        return

    print(f"  Found {len(issues)} issues")
    epics = build_hierarchy(issues)
    print(f"  {len(epics)} epics with stories and tasks")

    # Generate and write Home
    home_content = generate_home(epics)
    home_path = f"{VAULT}/00 - Home.md"
    with open(home_path, "w") as f:
        f.write(home_content)
    print(f"  Updated: {home_path}")

    # Generate and write Progress Tracker
    tracker_content = generate_progress_tracker(epics)
    tracker_path = f"{VAULT}/Product/Progress Tracker.md"
    with open(tracker_path, "w") as f:
        f.write(tracker_content)
    print(f"  Updated: {tracker_path}")

    print("Sync complete!")


if __name__ == "__main__":
    main()
