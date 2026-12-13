"""Release notes from merged pull requests and commits since the last tag."""

from __future__ import annotations

import re
from typing import Any

from .github import GitHubClient

# Conventional-commit style prefixes, grouped the way readers scan notes.
GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Features", ("feat", "feature")),
    ("Bug fixes", ("fix", "bugfix", "hotfix")),
    ("Documentation", ("docs", "doc")),
    ("Performance", ("perf",)),
    ("Refactoring", ("refactor",)),
    ("Tests", ("test", "tests")),
    ("Chores", ("chore", "build", "ci", "style", "revert")),
)
_PREFIX = re.compile(r"^([a-z]+)(\([^)]*\))?!?:\s*(.+)$", re.IGNORECASE)


def classify(title: str) -> tuple[str, str]:
    """Return (group, cleaned title) for one commit or pull request title."""
    match = _PREFIX.match(title.strip())
    if not match:
        return "Other changes", title.strip()
    prefix = match.group(1).lower()
    cleaned = match.group(3).strip()
    cleaned = cleaned[:1].upper() + cleaned[1:] if cleaned else title.strip()
    for group, prefixes in GROUPS:
        if prefix in prefixes:
            return group, cleaned
    return "Other changes", cleaned


def group_entries(entries: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Group entries by classify(), keeping input order inside each group."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        group, cleaned = classify(str(entry.get("title", "")))
        grouped.setdefault(group, []).append({**entry, "title": cleaned})
    order = [name for name, _ in GROUPS] + ["Other changes"]
    return {name: grouped[name] for name in order if name in grouped}


def latest_tag(client: GitHubClient, repo: str) -> str | None:
    """The most recent tag name, or None when the repo has no tags."""
    tags = client.get_paginated(f"/repos/{repo}/tags", per_page=1, max_pages=1)
    if tags and isinstance(tags[0], dict):
        return str(tags[0].get("name") or "") or None
    return None


def entries_since_tag(client: GitHubClient, repo: str, tag: str | None) -> list[dict[str, Any]]:
    """Commits since ``tag`` (or recent commits when there is no tag)."""
    if tag:
        payload = client.get(f"/repos/{repo}/compare/{tag}...HEAD")
        commits = payload.get("commits", []) if isinstance(payload, dict) else []
    else:
        commits = client.get_paginated(f"/repos/{repo}/commits", per_page=50, max_pages=1)
    entries: list[dict[str, Any]] = []
    for commit in commits:
        message = str(((commit.get("commit") or {}).get("message") or "")).splitlines()
        title = message[0] if message else ""
        if title.lower().startswith("merge "):
            continue
        entries.append(
            {
                "title": title,
                "sha": str(commit.get("sha", ""))[:7],
                "url": str(commit.get("html_url", "")),
                "author": str((commit.get("author") or {}).get("login", "")),
            }
        )
    return entries


def render_release_notes(repo: str, tag: str | None, entries: list[dict[str, Any]]) -> str:
    """Render grouped entries as a markdown changelog section."""
    heading = f"## Changes since {tag}" if tag else "## Recent changes"
    lines = [heading, "", f"Repository: {repo}", ""]
    grouped = group_entries(entries)
    if not grouped:
        lines.append("No changes found.")
        return "\n".join(lines) + "\n"
    for group, items in grouped.items():
        lines.append(f"### {group}")
        lines.append("")
        for item in items:
            suffix = f" ({item['sha']})" if item.get("sha") else ""
            author = f" by @{item['author']}" if item.get("author") else ""
            lines.append(f"- {item['title']}{suffix}{author}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
