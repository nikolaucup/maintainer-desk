# Changelog

## 0.1.0

First release.

- `triage`: open issues with keyword label suggestions, unlabeled and
  stale flags.
- `prs`: open pull requests with age, review state, stale and
  no-reviewer flags.
- `release-notes`: grouped markdown changelog since the latest tag.
- `health`: community file and CI presence checks, with branch
  protection reported as unknown from the public API.
- `report`: all of the above as one markdown file.
- Text and JSON output, optional JSON config, clear exit codes.
- Standard library only, tests run fully offline with mocked HTTP.
