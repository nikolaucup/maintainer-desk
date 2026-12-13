"""Issue triage: label suggestions, unlabeled and stale detection."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from .github import GitHubClient
from .models import Issue

# Keyword rules are deliberately simple and explainable. A maintainer can
# read this table and predict every suggestion the tool makes.
LABEL_RULES: dict[str, tuple[str, ...]] = {
    "bug": ("bug", "crash", "error", "broken", "fails", "failure", "regression", "exception"),
    "enhancement": ("feature", "enhancement", "request", "support for", "add ability"),
    "documentation": ("docs", "documentation", "readme", "typo", "example"),
    "question": ("how to", "how do", "question", "help", "why does"),
    "security": ("security", "vulnerability", "cve", "xss", "injection", "leak"),
    "performance": ("slow", "performance", "memory", "timeout", "latency"),
    "good first issue": ("good first issue", "beginner", "easy fix"),
}


def suggest_labels(title: str, body: str | None, existing: list[str]) -> list[str]:
    """Suggest labels from keywords in the title and body.

    Labels the issue already has are not suggested again.
    """
    text = f"{title}\n{body or ''}".lower()
    suggestions: list[str] = []
    for label, keywords in LABEL_RULES.items():
        if label in existing:
            continue
        if any(re.search(rf"\b{re.escape(word)}\b", text) for word in keywords):
            suggestions.append(label)
    return suggestions


def issue_from_payload(payload: dict[str, Any]) -> Issue:
    """Build an Issue from one GitHub API issue object."""
    labels = [str(item.get("name", "")) for item in payload.get("labels", []) if isinstance(item, dict)]
    return Issue(
        number=int(payload.get("number", 0)),
        title=str(payload.get("title", "")),
        url=str(payload.get("html_url", "")),
        author=str((payload.get("user") or {}).get("login", "")),
        labels=[label for label in labels if label],
        comments=int(payload.get("comments", 0)),
        created_at=payload.get("created_at"),
        updated_at=payload.get("updated_at"),
        suggested_labels=suggest_labels(
            str(payload.get("title", "")), payload.get("body"), labels
        ),
    )


def fetch_issues(client: GitHubClient, repo: str) -> list[Issue]:
    """Fetch open issues for ``owner/name``, excluding pull requests."""
    payloads = client.get_paginated(f"/repos/{repo}/issues?state=open")
    return [issue_from_payload(p) for p in payloads if "pull_request" not in p]


def triage_summary(issues: list[Issue], stale_days: int, now: datetime | None = None) -> dict[str, Any]:
    """Counts a maintainer scans first: total, unlabeled, stale, suggested."""
    return {
        "total_open": len(issues),
        "unlabeled": sum(1 for issue in issues if issue.unlabeled),
        "stale": sum(1 for issue in issues if issue.stale(stale_days, now)),
        "with_suggestions": sum(1 for issue in issues if issue.suggested_labels),
        "stale_days": stale_days,
    }
