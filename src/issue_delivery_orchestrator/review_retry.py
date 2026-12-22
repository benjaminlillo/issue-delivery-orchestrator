from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import settings
from .github import GitHubClient
from .state import save_state
from .util import run

# The bot announces its own retry in a new comment right after the failed check closes.
SELF_RETRY_GRACE_SECONDS = 60
# The bot's longest own delay is 30 minutes; past this, the announced attempt is not coming.
STALLED_SECONDS = 2400

PENDING = {"running", "queued", "requested"}


def follow_failed_review(
    state: dict[str, Any],
    snapshot: dict[str, Any],
    *,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    """Ask the review bot for another attempt when its check failed on the current HEAD.

    Reads the check run, never the wording of the comments. Requests are counted per HEAD and
    kept in the run state, so a later round continues the same count and a push starts over.
    """
    rules = settings().failed_review_retry
    head = snapshot.get("headSha")
    if not rules or not head:
        return None
    worktree = Path(state["worktree"])
    check = _latest_check(worktree, head, rules["check"])
    if not check:
        return None

    record = state.get("reviewRetry") or {}
    requests = list(record.get("requests") or []) if record.get("headSha") == head else []
    title = str((check.get("output") or {}).get("title") or "")
    report = {
        "headSha": head,
        "checkTitle": title,
        "maximumRetries": rules["maximumRetries"],
        "requests": requests,
    }
    if check.get("status") != "completed":
        return {**report, "status": "running"}
    if title not in rules["commands"]:
        return {**report, "status": "finished"}

    now = now or datetime.now(timezone.utc)
    failed_at = _time(check["completed_at"])
    if (now - failed_at).total_seconds() < SELF_RETRY_GRACE_SECONDS:
        return {**report, "status": "queued"}
    signals = [
        _time(comment.get("updated_at") or comment["created_at"])
        for comment in snapshot.get("botGeneralComments", [])
        if rules["bot"] in str((comment.get("user") or {}).get("login") or "").lower()
        and _time(comment["created_at"]) > failed_at
    ]
    signals += [
        _time(item["requestedAt"]) for item in requests if _time(item["requestedAt"]) > failed_at
    ]
    if signals and (now - max(signals)).total_seconds() < STALLED_SECONDS:
        return {**report, "status": "queued"}
    if len(requests) >= rules["maximumRetries"]:
        return {**report, "status": "exhausted"}

    command = rules["stalledCommand"] if signals else rules["commands"][title]
    github = GitHubClient(worktree)
    github.verify_identity()
    url = github.comment(state["pr"]["url"], command)
    requests.append(
        {
            "command": command,
            "checkTitle": title,
            "requestedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "commentUrl": url,
        }
    )
    state["reviewRetry"] = {"headSha": head, "requests": requests}
    save_state(state)
    return {**report, "status": "requested"}


def _latest_check(worktree: Path, head: str, name: str) -> dict[str, Any] | None:
    result = run(
        [
            "gh", "api", "--method", "GET", f"repos/:owner/:repo/commits/{head}/check-runs",
            "-f", f"check_name={name}", "-f", "filter=all", "-f", "per_page=100",
        ],
        cwd=worktree,
    )
    checks = (json.loads(result.stdout or "null") or {}).get("check_runs") or []
    return max(checks, key=lambda item: (item.get("started_at") or "", item["id"]), default=None)


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
