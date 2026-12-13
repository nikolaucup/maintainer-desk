"""Command line interface.

Exit codes: 0 success, 2 usage or config error, 3 GitHub API error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .config import load_config
from .github import GitHubClient, GitHubError
from .health import check_health, health_summary
from .models import age_days, parse_time
from .pulls import fetch_pulls, pulls_summary
from .releases import entries_since_tag, group_entries, latest_tag, render_release_notes
from .report import build_report
from .triage import fetch_issues, triage_summary

_REPO_PATTERN = re.compile(r"^[\w.-]+/[\w.-]+$")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="maintainer-desk",
        description="Triage issues, review pull requests, draft release notes, "
        "and check repository health from the public GitHub API.",
    )
    parser.add_argument("--version", action="version", version=f"maintainer-desk {__version__}")
    parser.add_argument("--config", help="path to a JSON config file")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in (
        ("triage", "open issues with label suggestions, unlabeled and stale flags"),
        ("prs", "open pull requests with age and review state"),
        ("release-notes", "markdown changelog since the latest tag"),
        ("health", "community files and CI presence"),
        ("report", "all of the above as one markdown report"),
    ):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("repo", nargs="?", help="repository as owner/name")
        command.add_argument("--stale-days", type=int, default=None,
                               help="days without an update before stale (default 30)")
        if name in {"release-notes", "report"}:
            command.add_argument("--output", help="write markdown to this file")
        if name == "prs":
            command.add_argument("--no-reviews", action="store_true",
                                 help="skip per pull request review lookups")
    return parser


def _emit(payload: dict[str, Any], text: str, as_json: bool) -> None:
    print(json.dumps(payload, indent=2) if as_json else text)


def main(argv: list[str] | None = None, client: GitHubClient | None = None) -> int:
    """Run the CLI. ``client`` is injectable for tests."""
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
    except (OSError, ValueError) as error:
        print(f"error: cannot load config: {error}", file=sys.stderr)
        return 2

    repo = args.repo or config.repo
    if not repo or not _REPO_PATTERN.match(repo):
        print("error: give a repository as owner/name, or set repo in config", file=sys.stderr)
        return 2
    stale_days = args.stale_days if args.stale_days is not None else config.stale_days
    client = client or GitHubClient()
    now = datetime.now(timezone.utc)

    try:
        if args.command == "triage":
            issues = fetch_issues(client, repo)
            summary = triage_summary(issues, stale_days, now)
            lines = [
                f"{repo}: {summary['total_open']} open issues, "
                f"{summary['unlabeled']} unlabeled, {summary['stale']} stale "
                f"(no update in {stale_days} days)"
            ]
            for issue in issues:
                hints = []
                if issue.unlabeled:
                    hints.append("unlabeled")
                if issue.stale(stale_days, now):
                    hints.append("stale")
                if issue.suggested_labels:
                    hints.append("suggested: " + ", ".join(issue.suggested_labels))
                suffix = f" [{'; '.join(hints)}]" if hints else ""
                lines.append(f"  #{issue.number} {issue.title}{suffix}")
            _emit({"repo": repo, "summary": summary,
                   "issues": [issue.to_dict() for issue in issues]},
                  "\n".join(lines), args.json)

        elif args.command == "prs":
            pulls = fetch_pulls(client, repo, with_reviews=not args.no_reviews)
            summary = pulls_summary(pulls, stale_days, now)
            lines = [
                f"{repo}: {summary['total_open']} open pull requests, "
                f"{summary['without_reviewer']} without a reviewer, "
                f"{summary['approved']} approved, {summary['stale']} stale"
            ]
            for pull in pulls:
                age = age_days(parse_time(pull.created_at), now)
                age_text = f", {age} days old" if age is not None else ""
                draft = ", draft" if pull.draft else ""
                lines.append(f"  #{pull.number} {pull.title} [{pull.review_state}{draft}{age_text}]")
            _emit({"repo": repo, "summary": summary,
                   "pull_requests": [pull.to_dict() for pull in pulls]},
                  "\n".join(lines), args.json)

        elif args.command == "health":
            checks = check_health(client, repo)
            summary = health_summary(checks)
            lines = [f"{repo}: {summary['ok']} ok, {summary['missing']} missing, "
                     f"{summary['unknown']} unknown"]
            lines += [f"  {check.name}: {check.status} ({check.detail})" for check in checks]
            _emit({"repo": repo, "summary": summary,
                   "checks": [check.to_dict() for check in checks]},
                  "\n".join(lines), args.json)

        elif args.command == "release-notes":
            tag = latest_tag(client, repo)
            entries = entries_since_tag(client, repo, tag)
            notes = render_release_notes(repo, tag, entries)
            if args.output:
                Path(args.output).write_text(notes, encoding="utf-8")
                print(f"wrote {args.output}")
            else:
                _emit({"repo": repo, "since_tag": tag,
                       "groups": {name: items for name, items in group_entries(entries).items()}},
                      notes.rstrip(), args.json)

        elif args.command == "report":
            report = build_report(client, repo, stale_days)
            if args.output:
                Path(args.output).write_text(report, encoding="utf-8")
                print(f"wrote {args.output}")
            elif args.json:
                print(json.dumps({"repo": repo, "report_markdown": report}, indent=2))
            else:
                print(report.rstrip())
    except GitHubError as error:
        print(f"error: {error}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
