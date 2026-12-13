"""Fake GitHub transport: canned payloads, zero network."""

from __future__ import annotations

from typing import Any


def issue(number: int, title: str, labels: list[str] | None = None,
          updated: str = "2026-12-10T00:00:00Z", body: str = "") -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "body": body,
        "html_url": f"https://github.com/example/project/issues/{number}",
        "user": {"login": "reporter"},
        "labels": [{"name": name} for name in (labels or [])],
        "comments": 2,
        "created_at": "2026-11-01T00:00:00Z",
        "updated_at": updated,
    }


def pull(number: int, title: str, reviewers: list[str] | None = None,
         draft: bool = False) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "html_url": f"https://github.com/example/project/pull/{number}",
        "user": {"login": "contributor"},
        "draft": draft,
        "labels": [],
        "requested_reviewers": [{"login": name} for name in (reviewers or [])],
        "created_at": "2026-12-01T00:00:00Z",
        "updated_at": "2026-12-10T00:00:00Z",
    }


def commit(sha: str, message: str, author: str = "dev") -> dict[str, Any]:
    return {
        "sha": sha,
        "html_url": f"https://github.com/example/project/commit/{sha}",
        "commit": {"message": message},
        "author": {"login": author},
    }


class FakeTransport:
    """Maps URL fragments to (status, payload). First match wins."""

    def __init__(self, routes: list[tuple[str, int, Any]]) -> None:
        self.routes = routes
        self.seen: list[str] = []
        self.headers: list[dict[str, str]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> tuple[int, Any]:
        self.seen.append(url)
        self.headers.append(headers)
        for fragment, status, payload in self.routes:
            if fragment in url:
                return status, payload
        return 404, {"message": "Not Found"}


def full_routes() -> list[tuple[str, int, Any]]:
    """Routes covering every command for example/project."""
    return [
        ("/issues?state=open", 200, [
            issue(1, "Crash on startup with error", updated="2026-10-01T00:00:00Z"),
            issue(2, "Feature request: dark mode", labels=["enhancement"]),
            {**issue(3, "A pull request in disguise"), "pull_request": {"url": "x"}},
        ]),
        ("/pulls/4/reviews", 200, [
            {"user": {"login": "maintainer"}, "state": "APPROVED"},
        ]),
        ("/pulls/5/reviews", 200, []),
        ("/pulls?state=open", 200, [
            pull(4, "feat: add export", reviewers=["maintainer"]),
            pull(5, "fix: typo in parser"),
        ]),
        ("/tags", 200, [{"name": "v1.2.0"}]),
        ("/compare/v1.2.0...HEAD", 200, {"commits": [
            commit("aaaaaaa1111", "feat: add export button"),
            commit("bbbbbbb2222", "fix(parser): handle empty input"),
            commit("ccccccc3333", "docs: document export"),
            commit("ddddddd4444", "Merge pull request #4"),
            commit("eeeeeee5555", "Tidy internals"),
        ]}),
        ("/contents/.github/workflows", 200, [{"name": "ci.yml"}]),
        ("/contents/LICENSE", 200, {"name": "LICENSE"}),
        ("/contents/README.md", 200, {"name": "README.md"}),
        ("/contents/CONTRIBUTING.md", 200, {"name": "CONTRIBUTING.md"}),
    ]
