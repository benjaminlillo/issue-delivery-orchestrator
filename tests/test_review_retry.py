import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from issue_delivery_orchestrator.review import wait_for_quiet_review
from issue_delivery_orchestrator.review_retry import follow_failed_review

FAILED_AT = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)
MODULE = "issue_delivery_orchestrator.review_retry"


def stamp(minutes):
    return (FAILED_AT + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(title, *, completed=0, status="completed", number=1):
    return {
        "id": number,
        "status": status,
        "started_at": stamp(completed - 30),
        "completed_at": stamp(completed) if status == "completed" else None,
        "output": {"title": title},
    }


def bot_comment(created, updated=None):
    return {
        "user": {"login": "turboreview[bot]"},
        "created_at": stamp(created),
        "updated_at": stamp(created if updated is None else updated),
    }


class FailedReviewRetryTests(unittest.TestCase):
    def setUp(self):
        self.state = {"worktree": "/tmp", "pr": {"url": "https://github.com/o/r/pull/1"}}
        self.github = Mock()
        self.github.comment.return_value = "https://github.com/o/r/pull/1#issuecomment-1"

    def follow(self, checks, *, at, comments=(), head="sha-1"):
        with (
            patch(f"{MODULE}.run", return_value=SimpleNamespace(stdout=json.dumps({"check_runs": checks}))),
            patch(f"{MODULE}.GitHubClient", return_value=self.github),
            patch(f"{MODULE}.save_state"),
        ):
            return follow_failed_review(
                self.state,
                {"headSha": head, "botGeneralComments": list(comments)},
                now=FAILED_AT + timedelta(minutes=at),
            )

    def commands(self):
        return [call.args[1] for call in self.github.comment.call_args_list]

    def test_picks_the_command_that_covers_each_failure(self):
        for title, command in (
            ("Code Review Failed", "@turboreview review"),
            ("Code Review Interrupted", "@turboreview review"),
            ("Code Review Incomplete", "@turboreview review-rest"),
        ):
            with self.subTest(title):
                self.setUp()
                self.assertEqual(self.follow([check(title)], at=2)["status"], "requested")
                self.assertEqual(self.commands(), [command])

    def test_does_not_retry_a_review_that_is_running_finished_or_replaced(self):
        for item, status in (
            (check("Code Review In Progress", status="in_progress"), "running"),
            (check("Code Review Complete"), "finished"),
            (check("Code Review Cancelled"), "finished"),
            (check("Code Review Completed with Warnings"), "finished"),
        ):
            with self.subTest(status):
                self.assertEqual(self.follow([item], at=2)["status"], status)
        self.assertIsNone(self.follow([], at=2))
        self.assertEqual(self.commands(), [])

    def test_leaves_the_retry_to_the_bot_when_it_announced_one(self):
        failed = [check("Code Review Failed")]

        self.assertEqual(self.follow(failed, at=0.5)["status"], "queued")
        self.assertEqual(self.follow(failed, at=30, comments=[bot_comment(0.1)])["status"], "queued")
        self.assertEqual(self.commands(), [])

    def test_ignores_the_status_comment_of_the_failed_attempt(self):
        result = self.follow(
            [check("Code Review Failed")], at=2, comments=[bot_comment(-30, updated=0.1)]
        )

        self.assertEqual(result["status"], "requested")

    def test_asks_for_a_full_review_when_the_announced_attempt_never_started(self):
        incomplete = [check("Code Review Incomplete")]
        self.follow(incomplete, at=2)

        result = self.follow(incomplete, at=43, comments=[bot_comment(2.1)])

        self.assertEqual(result["status"], "requested")
        self.assertEqual(self.commands(), ["@turboreview review-rest", "@turboreview review"])

    def test_stops_after_three_requests_and_starts_over_on_a_new_head(self):
        for attempt in range(3):
            failed = [check("Code Review Failed", completed=attempt * 60, number=attempt)]
            self.assertEqual(self.follow(failed, at=attempt * 60 + 2)["status"], "requested")
            self.assertEqual(self.follow(failed, at=attempt * 60 + 3)["status"], "queued")

        failed = [check("Code Review Failed", completed=180, number=9)]
        self.assertEqual(self.follow(failed, at=182)["status"], "exhausted")
        self.assertEqual(len(self.commands()), 3)

        self.assertEqual(self.follow(failed, at=182, head="sha-2")["status"], "requested")
        self.assertEqual(len(self.state["reviewRetry"]["requests"]), 1)

    def test_wait_review_does_not_go_quiet_while_an_attempt_is_pending(self):
        with tempfile.TemporaryDirectory() as raw:
            state = {**self.state, "worktree": raw, "runId": "run-1", "artifacts": {}}
            now = [0.0]
            statuses = iter(["requested", "running", "running", "finished", "finished", "finished"])
            with (
                patch("issue_delivery_orchestrator.review.GitHubClient"),
                patch(
                    "issue_delivery_orchestrator.review.review_snapshot",
                    side_effect=lambda *_: {"headSha": "sha-1", "botGeneralComments": []},
                ),
                patch(
                    "issue_delivery_orchestrator.review.follow_failed_review",
                    side_effect=lambda *_: {"status": next(statuses)},
                ),
            ):
                result = wait_for_quiet_review(
                    state,
                    quiet_seconds=20,
                    max_seconds=1000,
                    poll_seconds=10,
                    clock=lambda: now[0],
                    sleeper=lambda seconds: now.__setitem__(0, now[0] + seconds),
                )

        self.assertEqual(now[0], 40)
        self.assertEqual(result["reviewRetry"], {"status": "finished", "pending": False})


if __name__ == "__main__":
    unittest.main()
