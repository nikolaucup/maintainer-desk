import unittest
from datetime import datetime, timezone

from maintainer_desk.github import GitHubClient
from maintainer_desk.pulls import fetch_pulls, pulls_summary, review_state
from tests.fakes import FakeTransport, full_routes

NOW = datetime(2026, 12, 13, tzinfo=timezone.utc)


class ReviewStateTest(unittest.TestCase):
    def test_no_reviews(self):
        self.assertEqual("no reviews", review_state([]))

    def test_approved(self):
        reviews = [{"user": {"login": "a"}, "state": "APPROVED"}]
        self.assertEqual("approved", review_state(reviews))

    def test_changes_requested_beats_approval(self):
        reviews = [
            {"user": {"login": "a"}, "state": "APPROVED"},
            {"user": {"login": "b"}, "state": "CHANGES_REQUESTED"},
        ]
        self.assertEqual("changes requested", review_state(reviews))

    def test_latest_review_per_reviewer_wins(self):
        reviews = [
            {"user": {"login": "a"}, "state": "CHANGES_REQUESTED"},
            {"user": {"login": "a"}, "state": "APPROVED"},
        ]
        self.assertEqual("approved", review_state(reviews))


class FetchPullsTest(unittest.TestCase):
    def setUp(self):
        self.client = GitHubClient(transport=FakeTransport(full_routes()), token=None)

    def test_review_states_attached(self):
        pulls = fetch_pulls(self.client, "example/project")
        self.assertEqual("approved", pulls[0].review_state)
        self.assertEqual("no reviews", pulls[1].review_state)

    def test_without_reviewer_flag(self):
        pulls = fetch_pulls(self.client, "example/project")
        self.assertFalse(pulls[0].without_reviewer)
        self.assertTrue(pulls[1].without_reviewer)

    def test_summary_counts(self):
        summary = pulls_summary(fetch_pulls(self.client, "example/project"), 30, NOW)
        self.assertEqual(2, summary["total_open"])
        self.assertEqual(1, summary["approved"])
        self.assertEqual(1, summary["without_reviewer"])

    def test_skip_reviews(self):
        pulls = fetch_pulls(self.client, "example/project", with_reviews=False)
        self.assertEqual("unknown", pulls[0].review_state)


if __name__ == "__main__":
    unittest.main()
