"""Data models shared across maintainer-desk commands."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def parse_time(value: str | None) -> datetime | None:
    """Parse an ISO 8601 timestamp from the GitHub API, or return None."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def age_days(moment: datetime | None, now: datetime | None = None) -> int | None:
    """Whole days between ``moment`` and ``now`` (defaults to UTC now)."""
    if moment is None:
        return None
    now = now or datetime.now(timezone.utc)
    return max(0, (now - moment).days)


@dataclass
class Issue:
    """An open issue, with triage hints computed locally."""

    number: int
    title: str
    url: str
    author: str
    labels: list[str] = field(default_factory=list)
    comments: int = 0
    created_at: str | None = None
    updated_at: str | None = None
    suggested_labels: list[str] = field(default_factory=list)

    @property
    def unlabeled(self) -> bool:
        return not self.labels

    def stale(self, days: int, now: datetime | None = None) -> bool:
        age = age_days(parse_time(self.updated_at), now)
        return age is not None and age >= days

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PullRequest:
    """An open pull request, with review hints computed locally."""

    number: int
    title: str
    url: str
    author: str
    draft: bool = False
    labels: list[str] = field(default_factory=list)
    requested_reviewers: list[str] = field(default_factory=list)
    review_state: str = "unknown"
    created_at: str | None = None
    updated_at: str | None = None

    @property
    def without_reviewer(self) -> bool:
        return not self.requested_reviewers and self.review_state == "no reviews"

    def stale(self, days: int, now: datetime | None = None) -> bool:
        age = age_days(parse_time(self.updated_at), now)
        return age is not None and age >= days

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class HealthCheck:
    """One repository health signal."""

    name: str
    status: str  # "ok", "missing", or "unknown"
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
