"""Repository health signals a maintainer can fix in an afternoon."""

from __future__ import annotations

from .github import GitHubClient
from .models import HealthCheck

# Files checked through the contents API. Several spellings are accepted
# because real repositories use all of them.
FILE_CHECKS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("LICENSE", ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")),
    ("README", ("README.md", "README.rst", "README.txt", "README")),
    ("CONTRIBUTING", ("CONTRIBUTING.md", "CONTRIBUTING", ".github/CONTRIBUTING.md")),
    ("SECURITY", ("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md")),
    ("CODE_OF_CONDUCT", ("CODE_OF_CONDUCT.md", ".github/CODE_OF_CONDUCT.md")),
    ("CHANGELOG", ("CHANGELOG.md", "CHANGELOG", "HISTORY.md")),
)


def _exists(client: GitHubClient, repo: str, path: str) -> bool:
    return client.get_optional(f"/repos/{repo}/contents/{path}") is not None


def check_health(client: GitHubClient, repo: str) -> list[HealthCheck]:
    """Check community files and CI presence for ``owner/name``.

    Branch protection cannot be read from the public API without admin
    access, so it is reported as unknown instead of guessed.
    """
    checks: list[HealthCheck] = []
    for name, candidates in FILE_CHECKS:
        found = next((path for path in candidates if _exists(client, repo, path)), None)
        if found:
            checks.append(HealthCheck(name, "ok", found))
        else:
            checks.append(HealthCheck(name, "missing", f"none of: {', '.join(candidates)}"))

    workflows = client.get_optional(f"/repos/{repo}/contents/.github/workflows")
    if isinstance(workflows, list) and workflows:
        names = ", ".join(str(item.get("name", "")) for item in workflows if isinstance(item, dict))
        checks.append(HealthCheck("CI workflows", "ok", names))
    else:
        checks.append(HealthCheck("CI workflows", "missing", "no .github/workflows directory"))

    checks.append(
        HealthCheck(
            "Branch protection",
            "unknown",
            "not readable from the public API without admin access",
        )
    )
    return checks


def health_summary(checks: list[HealthCheck]) -> dict[str, int]:
    """Count checks by status."""
    summary = {"ok": 0, "missing": 0, "unknown": 0}
    for check in checks:
        summary[check.status] = summary.get(check.status, 0) + 1
    return summary
