import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from maintainer_desk.cli import main
from maintainer_desk.github import GitHubClient, GitHubError
from tests.fakes import FakeTransport, full_routes


def run_cli(argv, routes=None, token=None):
    transport = FakeTransport(routes if routes is not None else full_routes())
    client = GitHubClient(transport=transport, token=token)
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv, client=client)
    return code, out.getvalue(), err.getvalue(), transport


class CliTest(unittest.TestCase):
    def test_triage_text(self):
        code, out, _, _ = run_cli(["triage", "example/project"])
        self.assertEqual(0, code)
        self.assertIn("2 open issues", out)
        self.assertIn("suggested: bug", out)

    def test_triage_json(self):
        code, out, _, _ = run_cli(["--json", "triage", "example/project"])
        self.assertEqual(0, code)
        payload = json.loads(out)
        self.assertEqual(2, payload["summary"]["total_open"])

    def test_prs_text(self):
        code, out, _, _ = run_cli(["prs", "example/project"])
        self.assertEqual(0, code)
        self.assertIn("without a reviewer", out)
        self.assertIn("[approved", out)

    def test_health_text(self):
        code, out, _, _ = run_cli(["health", "example/project"])
        self.assertEqual(0, code)
        self.assertIn("SECURITY: missing", out)

    def test_release_notes_text(self):
        code, out, _, _ = run_cli(["release-notes", "example/project"])
        self.assertEqual(0, code)
        self.assertIn("## Changes since v1.2.0", out)

    def test_report_markdown(self):
        code, out, _, _ = run_cli(["report", "example/project"])
        self.assertEqual(0, code)
        self.assertIn("# Maintainer report: example/project", out)
        self.assertIn("## Issue triage", out)
        self.assertIn("## Pull request queue", out)
        self.assertIn("## Repository health", out)

    def test_bad_repo_is_usage_error(self):
        code, _, err, _ = run_cli(["triage", "not-a-repo"])
        self.assertEqual(2, code)
        self.assertIn("owner/name", err)

    def test_api_error_exit_code(self):
        code, _, err, _ = run_cli(["triage", "example/project"], routes=[])
        self.assertEqual(3, code)
        self.assertIn("404", err)


class GitHubClientTest(unittest.TestCase):
    def test_token_sent_as_header_only(self):
        transport = FakeTransport([("/repos/example/project", 200, {})])
        client = GitHubClient(transport=transport, token="secret-token")
        client.get("/repos/example/project")
        self.assertEqual("Bearer secret-token", transport.headers[0]["Authorization"])

    def test_no_token_no_auth_header(self):
        transport = FakeTransport([("/x", 200, {})])
        client = GitHubClient(transport=transport, token="")
        client.get("/x")
        self.assertNotIn("Authorization", transport.headers[0])

    def test_optional_returns_none_on_404(self):
        client = GitHubClient(transport=FakeTransport([]), token=None)
        self.assertIsNone(client.get_optional("/repos/example/project/contents/LICENSE"))

    def test_get_raises_on_error(self):
        client = GitHubClient(transport=FakeTransport([]), token=None)
        with self.assertRaises(GitHubError):
            client.get("/repos/example/project")


if __name__ == "__main__":
    unittest.main()
