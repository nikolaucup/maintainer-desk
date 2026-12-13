# maintainer-desk

[![CI](https://github.com/nikolaucup/maintainer-desk/actions/workflows/ci.yml/badge.svg)](https://github.com/nikolaucup/maintainer-desk/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20to%203.12-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)](pyproject.toml)

A small command line desk for open source maintainers. It answers the
four questions that eat a maintainer's week, from the public GitHub API,
with no dependencies beyond the Python standard library:

1. **Triage**: which open issues are unlabeled, stale, or missing the
   label their title already implies?
2. **Review queue**: which pull requests are approved and ready, which
   are waiting on changes, and which have no reviewer at all?
3. **Releases**: what changed since the last tag, grouped into a
   changelog a human can paste into a release?
4. **Health**: does the repository have the community files and CI that
   contributors and security reporters look for first?

## Why

Maintainers carry review, triage, releases, security, and code quality
for projects other people depend on. The work is rarely hard, it is
scattered across tabs. maintainer-desk pulls it into one terminal
report you can run in cron, in CI, or before your morning coffee.

## Quick start

```bash
pip install .
maintainer-desk triage psf/requests
maintainer-desk prs psf/requests
maintainer-desk health psf/requests
maintainer-desk release-notes psf/requests --output CHANGELOG-draft.md
maintainer-desk report psf/requests --output maintainer-report.md
```

No token is required for public repositories. To raise the GitHub rate
limit, set a token in the environment. It is only sent as an
Authorization header and is never stored:

```bash
export GITHUB_TOKEN=...   # optional, read-only scope is enough
maintainer-desk triage your-org/your-project
```

## Example output

From the mocked demo data in the test suite:

```text
$ maintainer-desk triage example/project
example/project: 2 open issues, 1 unlabeled, 1 stale (no update in 30 days)
  #1 Crash on startup with error [unlabeled; stale; suggested: bug]
  #2 Feature request: dark mode

$ maintainer-desk prs example/project
example/project: 2 open pull requests, 1 without a reviewer, 1 approved, 0 stale
  #4 feat: add export [approved, 12 days old]
  #5 fix: typo in parser [no reviews, 12 days old]

$ maintainer-desk health example/project
example/project: 4 ok, 3 missing, 1 unknown
  LICENSE: ok (LICENSE)
  README: ok (README.md)
  CONTRIBUTING: ok (CONTRIBUTING.md)
  SECURITY: missing (none of: SECURITY.md, .github/SECURITY.md, docs/SECURITY.md)
  CODE_OF_CONDUCT: missing (none of: CODE_OF_CONDUCT.md, .github/CODE_OF_CONDUCT.md)
  CHANGELOG: missing (none of: CHANGELOG.md, CHANGELOG, HISTORY.md)
  CI workflows: ok (ci.yml)
  Branch protection: unknown (not readable from the public API without admin access)
```

Release notes group conventional-commit style titles and keep plain
titles under Other changes:

```markdown
## Changes since v1.2.0

### Features

- Add export button (aaaaaaa) by @dev

### Bug fixes

- Handle empty input (bbbbbbb) by @dev
```

## Commands

| Command | What it does |
| --- | --- |
| `triage owner/repo` | Open issues, label suggestions from keywords, unlabeled and stale flags |
| `prs owner/repo` | Open pull requests, age, review state, stale and no-reviewer flags |
| `release-notes owner/repo` | Markdown changelog since the latest tag |
| `health owner/repo` | LICENSE, README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, CHANGELOG, CI |
| `report owner/repo` | All of the above as one markdown file |

Global flags: `--json` for machine readable output, `--config FILE` for
defaults, `--stale-days N` per command. Exit codes: `0` success, `2`
usage or config error, `3` GitHub API error.

A config file keeps the repository and stale threshold in one place,
see [examples/config.example.json](examples/config.example.json):

```bash
maintainer-desk --config examples/config.example.json report --output report.md
```

Run it weekly from cron and commit the report, or post it to your
maintainer channel:

```cron
0 8 * * 1 maintainer-desk report your-org/your-project --output ~/maintainer-report.md
```

## Design notes

- **Standard library only.** Nothing to audit, nothing to break on a
  dependency update. Python 3.10 or newer.
- **Explainable suggestions.** Label rules are a readable keyword table
  in `triage.py`, not a model. A maintainer can predict every hint.
- **Honest unknowns.** Branch protection cannot be read from the public
  API without admin access, so health reports it as unknown instead of
  guessing.
- **Read-only.** The tool never writes to GitHub. It suggests, you act.
- **Tested without network.** The HTTP transport is injectable and the
  whole test suite runs against canned payloads.

## Architecture

```text
src/maintainer_desk/
  github.py    REST client, pagination, optional token from environment
  models.py    Issue, PullRequest, HealthCheck, time helpers
  triage.py    label keyword rules, unlabeled and stale detection
  pulls.py     review state collapse, reviewer gaps
  releases.py  commit classification, grouped markdown notes
  health.py    community file and CI checks
  report.py    combined markdown report
  config.py    optional JSON config
  cli.py       argument parsing, text and JSON output, exit codes
tests/         unittest suite, mocked HTTP, no network
```

## Roadmap

- [ ] CODEOWNERS coverage check for changed paths in open pull requests
- [ ] First-response time for new issues and pull requests
- [ ] Label taxonomy audit: labels defined but never used, and the reverse
- [ ] Release readiness checklist combining health, stale, and approved counts
- [ ] Optional HTML report for sharing with a maintainer team

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports and feature requests
are welcome through the issue templates. Security reports follow
[SECURITY.md](SECURITY.md).

## License

MIT, see [LICENSE](LICENSE).
