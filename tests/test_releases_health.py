import unittest

from maintainer_desk.github import GitHubClient
from maintainer_desk.health import check_health, health_summary
from maintainer_desk.releases import (
    classify,
    entries_since_tag,
    group_entries,
    latest_tag,
    render_release_notes,
)
from tests.fakes import FakeTransport, full_routes


class ClassifyTest(unittest.TestCase):
    def test_feature_prefix(self):
        group, title = classify("feat: add export button")
        self.assertEqual("Features", group)
        self.assertEqual("Add export button", title)

    def test_scoped_fix_prefix(self):
        group, title = classify("fix(parser): handle empty input")
        self.assertEqual("Bug fixes", group)
        self.assertEqual("Handle empty input", title)

    def test_plain_title_is_other(self):
        group, title = classify("Tidy internals")
        self.assertEqual("Other changes", group)
        self.assertEqual("Tidy internals", title)

    def test_group_order(self):
        grouped = group_entries([
            {"title": "docs: update readme"},
            {"title": "feat: new thing"},
        ])
        self.assertEqual(["Features", "Documentation"], list(grouped))


class ReleaseNotesTest(unittest.TestCase):
    def setUp(self):
        self.client = GitHubClient(transport=FakeTransport(full_routes()), token=None)

    def test_latest_tag(self):
        self.assertEqual("v1.2.0", latest_tag(self.client, "example/project"))

    def test_merge_commits_skipped(self):
        entries = entries_since_tag(self.client, "example/project", "v1.2.0")
        self.assertEqual(4, len(entries))

    def test_render_groups_and_authors(self):
        entries = entries_since_tag(self.client, "example/project", "v1.2.0")
        notes = render_release_notes("example/project", "v1.2.0", entries)
        self.assertIn("## Changes since v1.2.0", notes)
        self.assertIn("### Features", notes)
        self.assertIn("- Add export button (aaaaaaa) by @dev", notes)
        self.assertIn("### Other changes", notes)


class HealthTest(unittest.TestCase):
    def setUp(self):
        self.client = GitHubClient(transport=FakeTransport(full_routes()), token=None)

    def test_present_and_missing_files(self):
        checks = {check.name: check for check in check_health(self.client, "example/project")}
        self.assertEqual("ok", checks["LICENSE"].status)
        self.assertEqual("ok", checks["README"].status)
        self.assertEqual("missing", checks["SECURITY"].status)
        self.assertEqual("ok", checks["CI workflows"].status)
        self.assertEqual("ci.yml", checks["CI workflows"].detail)

    def test_branch_protection_unknown_not_guessed(self):
        checks = {check.name: check for check in check_health(self.client, "example/project")}
        self.assertEqual("unknown", checks["Branch protection"].status)

    def test_summary(self):
        summary = health_summary(check_health(self.client, "example/project"))
        self.assertEqual(1, summary["unknown"])
        self.assertGreater(summary["ok"], 0)
        self.assertGreater(summary["missing"], 0)


if __name__ == "__main__":
    unittest.main()
