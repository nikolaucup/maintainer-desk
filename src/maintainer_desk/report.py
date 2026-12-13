"""One markdown report combining triage, pulls, health, and releases."""

from __future__ import annotations

from datetime import datetime, timezone

from .github import GitHubClient
from .health import check_health, health_summary
from .models import age_days, parse_time
from .pulls import fetch_pulls, pulls_summary
from .releases import entries_since_tag, latest_tag, render_release_notes
from .triage import fetch_issues, triage_summary


def build_report(client: GitHubClient, repo: str, stale_days: int = 30) -> str:
    """Build the full maintainer report for ``owner/name`` as markdown."""
    now = datetime.now(timezone.utc)
    issues = fetch_issues(client, repo)
    pulls = fetch_pulls(client, repo)
    checks = check_health(client, repo)
    tag = latest_tag(client, repo)
    entries = entries_since_tag(client, repo, tag)

    issue_counts = triage_summary(issues, stale_days, now)
    pull_counts = pulls_summary(pulls, stale_days, now)
    health_counts = health_summary(checks)

    lines = [
        f"# Maintainer report: {repo}",
        "",
        f"Generated {now.date().isoformat()} by maintainer-desk. "
        f"Stale means no update in {stale_days} days.",
        "",
        "## At a glance",
        "",
        f"- Open issues: {issue_counts['total_open']} "
        f"({issue_counts['unlabeled']} unlabeled, {issue_counts['stale']} stale)",
        f"- Open pull requests: {pull_counts['total_open']} "
        f"({pull_counts['without_reviewer']} without a reviewer, "
        f"{pull_counts['approved']} approved, {pull_counts['stale']} stale)",
        f"- Repository health: {health_counts['ok']} ok, "
        f"{health_counts['missing']} missing, {health_counts['unknown']} unknown",
        "",
        "## Issue triage",
        "",
    ]
    if issues:
        for issue in issues:
            hints = []
            if issue.unlabeled:
                hints.append("unlabeled")
            if issue.stale(stale_days, now):
                hints.append("stale")
            if issue.suggested_labels:
                hints.append("suggested: " + ", ".join(issue.suggested_labels))
            suffix = f" [{'; '.join(hints)}]" if hints else ""
            lines.append(f"- #{issue.number} {issue.title}{suffix}")
    else:
        lines.append("No open issues.")

    lines += ["", "## Pull request queue", ""]
    if pulls:
        for pull in pulls:
            age = age_days(parse_time(pull.created_at), now)
            age_text = f", {age} days old" if age is not None else ""
            draft = ", draft" if pull.draft else ""
            lines.append(
                f"- #{pull.number} {pull.title} "
                f"[{pull.review_state}{draft}{age_text}]"
            )
    else:
        lines.append("No open pull requests.")

    lines += ["", "## Repository health", ""]
    for check in checks:
        lines.append(f"- {check.name}: {check.status} ({check.detail})")

    lines += ["", render_release_notes(repo, tag, entries).rstrip(), ""]
    return "\n".join(lines)
