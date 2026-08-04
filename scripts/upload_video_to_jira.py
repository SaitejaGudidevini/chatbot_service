#!/usr/bin/env python3
"""
Auto-upload the most recently rendered Remotion video to Jira + Obsidian.

Usage:
  ./venv/bin/python3 scripts/upload_video_to_jira.py

Resolves the target ticket from (in order):
  1. .current-jira-ticket file in project root (e.g. "KAN-16")
  2. KAN-XX pattern in the video filename (e.g. out/KAN-16-chat-pipeline.mp4)

If neither is found, skips silently.
"""

import os
import re
import glob
import shutil
import requests

JIRA_SERVER = "https://saiusual8.atlassian.net"
JIRA_LOGIN = "saiusual8@gmail.com"
JIRA_TOKEN = os.environ["JIRA_API_TOKEN"]

VIDEO_DIR = "/Users/saiteja/my-video/out"
PROJECT_ROOT = "/Users/saiteja/Documents/Dev/StarshipChatbot/chatbot_service"
TICKET_FILE = os.path.join(PROJECT_ROOT, ".current-jira-ticket")
OBSIDIAN_VAULT = "/Users/saiteja/Documents/Obsidian Vault"
OBSIDIAN_ASSETS = os.path.join(OBSIDIAN_VAULT, "assets")

# Map Jira epic parents to Obsidian epic pages
TICKET_TO_EPIC_PAGE = {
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


def find_latest_video():
    """Find the most recently modified .mp4 in the Remotion output dir."""
    videos = glob.glob(os.path.join(VIDEO_DIR, "*.mp4"))
    if not videos:
        return None
    return max(videos, key=os.path.getmtime)


def resolve_ticket(video_path):
    """Resolve Jira ticket ID from .current-jira-ticket file or filename."""
    # Source 1: .current-jira-ticket file
    if os.path.exists(TICKET_FILE):
        ticket = open(TICKET_FILE).read().strip()
        if re.match(r"^KAN-\d+$", ticket):
            return ticket

    # Source 2: KAN-XX in the video filename
    if video_path:
        match = re.search(r"(KAN-\d+)", os.path.basename(video_path), re.IGNORECASE)
        if match:
            return match.group(1).upper()

    return None


def upload(video_path, ticket_id):
    """Attach video to Jira ticket."""
    url = f"{JIRA_SERVER}/rest/api/3/issue/{ticket_id}/attachments"
    with open(video_path, "rb") as f:
        resp = requests.post(
            url,
            auth=(JIRA_LOGIN, JIRA_TOKEN),
            headers={"X-Atlassian-Token": "no-check"},
            files={"file": (os.path.basename(video_path), f, "video/mp4")},
        )
    if resp.status_code in (200, 201):
        print(f"Uploaded {os.path.basename(video_path)} to {ticket_id}")
    else:
        print(f"Upload failed ({resp.status_code}): {resp.text[:200]}")


def resolve_epic_page(ticket_id):
    """Look up the Jira ticket's parent epic and map to an Obsidian page."""
    try:
        resp = requests.get(
            f"{JIRA_SERVER}/rest/api/3/issue/{ticket_id}",
            auth=(JIRA_LOGIN, JIRA_TOKEN),
            params={"fields": "parent,summary"},
        )
        if resp.status_code != 200:
            return None
        fields = resp.json().get("fields", {})
        # Check parent epic name
        parent = fields.get("parent", {})
        if parent:
            parent_summary = parent.get("fields", {}).get("summary", "")
            if parent_summary in TICKET_TO_EPIC_PAGE:
                return TICKET_TO_EPIC_PAGE[parent_summary]
            # Check grandparent (subtask → story → epic)
            parent_id = parent.get("key")
            if parent_id:
                resp2 = requests.get(
                    f"{JIRA_SERVER}/rest/api/3/issue/{parent_id}",
                    auth=(JIRA_LOGIN, JIRA_TOKEN),
                    params={"fields": "parent"},
                )
                if resp2.status_code == 200:
                    grandparent = resp2.json().get("fields", {}).get("parent", {})
                    gp_summary = grandparent.get("fields", {}).get("summary", "")
                    if gp_summary in TICKET_TO_EPIC_PAGE:
                        return TICKET_TO_EPIC_PAGE[gp_summary]
    except Exception as e:
        print(f"Epic lookup failed: {e}")
    return None


def copy_to_obsidian(video_path, ticket_id):
    """Copy video to Obsidian assets and append embed link to the epic page."""
    filename = os.path.basename(video_path)
    dest = os.path.join(OBSIDIAN_ASSETS, filename)

    # Copy video file
    shutil.copy2(video_path, dest)
    print(f"Copied {filename} to Obsidian assets")

    # Find the relevant epic page
    epic_page = resolve_epic_page(ticket_id)
    if not epic_page:
        print(f"No Obsidian epic page found for {ticket_id} — video copied but not linked")
        return

    page_path = os.path.join(OBSIDIAN_VAULT, "Epics", f"{epic_page}.md")
    if not os.path.exists(page_path):
        print(f"Obsidian page not found: {page_path}")
        return

    # Check if video is already embedded
    content = open(page_path).read()
    if filename in content:
        print(f"Video already embedded in {epic_page}.md")
        return

    # Append video embed before "## Related" or at the end
    embed_block = f"\n\n### Demo: {ticket_id}\n![[{filename}]]\n"
    if "## Related" in content:
        content = content.replace("## Related", f"{embed_block}\n---\n\n## Related")
    else:
        content += embed_block

    with open(page_path, "w") as f:
        f.write(content)
    print(f"Embedded {filename} in Epics/{epic_page}.md")


def main():
    video = find_latest_video()
    if not video:
        return

    ticket = resolve_ticket(video)
    if not ticket:
        print("No ticket found — set .current-jira-ticket or use KAN-XX in filename")
        return

    upload(video, ticket)
    copy_to_obsidian(video, ticket)


if __name__ == "__main__":
    main()
