import unittest
from datetime import datetime, timezone

from maintainer_desk.github import GitHubClient
from maintainer_desk.triage import fetch_issues, suggest_labels, triage_summary
from tests.fakes import FakeTransport, full_routes

NOW = datetime(2026, 12, 13, tzinfo=timezone.utc)


class SuggestLabelsTest(unittest.TestCase):
    def test_bug_keywords(self):
        self.assertIn("bug", suggest_labels("App crash on startup", "", []))

    def test_existing_label_not_resuggested(self):
        self.assertNotIn("bug", suggest_labels("crash bug", "", ["bug"]))

    def test_body_is_searched(self):
        self.assertIn("security", suggest_labels("Report", "possible xss hole", []))

    def test_no_match_no_suggestion(self):
        self.assertEqual([], suggest_labels("Hello there", "just saying hi", []))


class FetchIssuesTest(unittest.TestCase):
    def setUp(self):
        self.client = GitHubClient(transport=FakeTransport(full_routes()), token=None)

    def test_pull_requests_excluded(self):
        issues = fetch_issues(self.client, "example/project")
        self.assertEqual([1, 2], [issue.number for issue in issues])

    def test_unlabeled_and_stale_flags(self):
        issues = fetch_issues(self.client, "example/project")
        first = issues[0]
        self.assertTrue(first.unlabeled)
        self.assertTrue(first.stale(30, NOW))
        self.assertIn("bug", first.suggested_labels)

    def test_summary_counts(self):
        summary = triage_summary(fetch_issues(self.client, "example/project"), 30, NOW)
        self.assertEqual(2, summary["total_open"])
        self.assertEqual(1, summary["unlabeled"])
        self.assertEqual(1, summary["stale"])


if __name__ == "__main__":
    unittest.main()
