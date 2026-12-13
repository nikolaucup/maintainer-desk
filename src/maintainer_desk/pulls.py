"""Pull request queue: age, review state, stale and reviewer gaps."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .github import GitHubClient
from .models import PullRequest


def review_state(reviews: list[dict[str, Any]]) -> str:
    """Collapse a review list into one state a maintainer can act on.

    The latest review per reviewer wins, matching how GitHub presents
    approval state. Changes requested beats approval, because that is
    the pull request that needs the author, not the maintainer.
    """
    latest: dict[str, str] = {}
    for review in reviews:
        author = str((review.get("user") or {}).get("login", ""))
        state = str(review.get("state", "")).upper()
        if author and state in {"APPROVED", "CHANGES_REQUESTED", "COMMENTED", "DISMISSED"}:
            latest[author] = state
    if not latest:
        return "no reviews"
    states = set(latest.values())
    if "CHANGES_REQUESTED" in states:
        return "changes requested"
    if "APPROVED" in states:
        return "approved"
    return "commented"


def pull_from_payload(payload: dict[str, Any], state: str = "unknown") -> PullRequest:
    """Build a PullRequest from one GitHub API pull object."""
    labels = [str(item.get("name", "")) for item in payload.get("labels", []) if isinstance(item, dict)]
    reviewers = [
        str(item.get("login", ""))
        for item in payload.get("requested_reviewers", [])
        if isinstance(item, dict)
    ]
    return PullRequest(
        number=int(payload.get("number", 0)),
        title=str(payload.get("title", "")),
        url=str(payload.get("html_url", "")),
        author=str((payload.get("user") or {}).get("login", "")),
        draft=bool(payload.get("draft", False)),
        labels=[label for label in labels if label],
        requested_reviewers=[name for name in reviewers if name],
        review_state=state,
        created_at=payload.get("created_at"),
        updated_at=payload.get("updated_at"),
    )


def fetch_pulls(client: GitHubClient, repo: str, with_reviews: bool = True) -> list[PullRequest]:
    """Fetch open pull requests, optionally with their review state."""
    payloads = client.get_paginated(f"/repos/{repo}/pulls?state=open")
    pulls: list[PullRequest] = []
    for payload in payloads:
        state = "unknown"
        if with_reviews:
            reviews = client.get_paginated(
                f"/repos/{repo}/pulls/{payload.get('number')}/reviews"
            )
            state = review_state(reviews)
        pulls.append(pull_from_payload(payload, state))
    return pulls


def pulls_summary(pulls: list[PullRequest], stale_days: int, now: datetime | None = None) -> dict[str, Any]:
    """Counts for the review queue: total, drafts, stale, waiting, ready."""
    return {
        "total_open": len(pulls),
        "drafts": sum(1 for pull in pulls if pull.draft),
        "stale": sum(1 for pull in pulls if pull.stale(stale_days, now)),
        "without_reviewer": sum(1 for pull in pulls if pull.without_reviewer and not pull.draft),
        "approved": sum(1 for pull in pulls if pull.review_state == "approved"),
        "changes_requested": sum(1 for pull in pulls if pull.review_state == "changes requested"),
        "stale_days": stale_days,
    }
