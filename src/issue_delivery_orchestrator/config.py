from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .errors import OrchestrationError


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = PLUGIN_ROOT / "profiles" / "turboshop.json"
DEFAULT_CONFIG_HOME = Path.home() / ".config" / "issue-delivery-orchestrator"
DEFAULT_BASE_BRANCH = "development"
DEFAULT_PR_TARGET_BRANCH = "test"


@dataclass(frozen=True)
class Settings:
    profile_name: str
    product_name: str
    profile_path: Path
    env_file: Path | None
    repository: Path | None
    default_base_branch: str
    pr_target_branch: str
    evidence_branch: str
    runtime_root: str
    runtime_namespace: str
    runtime_init_command: tuple[str, ...]
    runtime_cleanup_command: tuple[str, ...]
    linear_expected_email: str
    linear_expected_workspace: str
    github_expected_login: str
    bot_names: tuple[str, ...]
    blocker_bots: tuple[str, ...]
    review_repair_batch_size: int
    ready_label: str
    quiet_seconds: int
    maximum_wait_seconds: int
    poll_seconds: int
    linear_marker_prefix: str
    linear_ui_section: str
    browser_binary: str
    codex_worktree_roots: tuple[str, ...]
    superset_worktree_roots: tuple[str, ...]
    # Starts registered runtime services by name; `{services}` expands to one argument per service.
    runtime_services_command: tuple[str, ...] = ()
    # Starts shared infrastructure (database, cache) in Conductor Cloud after the VM restarts.
    runtime_cloud_services_command: tuple[str, ...] = ()
    # How to ask the review bot for another attempt when its check run fails.
    failed_review_retry: dict[str, Any] | None = None

    @property
    def blocker_bot(self) -> str:
        """Legacy singular accessor for profiles and integrations not yet migrated."""
        return self.blocker_bots[0]

    def public_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["profile_path"] = str(self.profile_path)
        payload["env_file"] = str(self.env_file) if self.env_file else None
        payload["repository"] = str(self.repository) if self.repository else None
        payload["blocker_bot"] = self.blocker_bot
        return payload


def settings() -> Settings:
    env_file = _load_environment()
    profile_path = Path(
        os.environ.get("ISSUE_DELIVERY_PROFILE", str(DEFAULT_PROFILE))
    ).expanduser().resolve()
    try:
        data = json.loads(profile_path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise OrchestrationError(
            f"Could not load issue-delivery profile {profile_path}: {error}"
        ) from error
    if not isinstance(data, dict):
        raise OrchestrationError(f"Profile must contain a JSON object: {profile_path}")

    git = _object(data, "git")
    runtime = _object(data, "runtime")
    identity = _object(data, "identity")
    review = _object(data, "review")
    linear = _object(data, "linear")
    repository_value = os.environ.get("ISSUE_DELIVERY_REPOSITORY", "").strip()
    repository = Path(repository_value).expanduser().resolve() if repository_value else None
    runtime_root = _required_string(runtime, "root")
    runtime_namespace = _required_string(runtime, "namespace")
    if Path(runtime_root).is_absolute() or ".." in Path(runtime_root).parts:
        raise OrchestrationError("runtime.root must be a safe relative path")
    if Path(runtime_namespace).is_absolute() or ".." in Path(runtime_namespace).parts:
        raise OrchestrationError("runtime.namespace must be a safe relative path")
    blocker_bots = _blocker_bots(review)
    bot_names = tuple(
        dict.fromkeys(
            name.lower()
            for name in (*_string_tuple(review, "botNames"), *blocker_bots)
        )
    )

    return Settings(
        profile_name=_required_string(data, "name"),
        product_name=_required_string(data, "productName"),
        profile_path=profile_path,
        env_file=env_file,
        repository=repository,
        default_base_branch=_required_string(git, "defaultBase"),
        pr_target_branch=_required_string(git, "prTarget"),
        evidence_branch=_required_string(git, "evidenceBranch"),
        runtime_root=runtime_root,
        runtime_namespace=runtime_namespace,
        runtime_init_command=_string_tuple(runtime, "initCommand"),
        runtime_cleanup_command=_string_tuple(runtime, "cleanupCommand"),
        linear_expected_email=(
            os.environ.get("LINEAR_EXPECTED_EMAIL", "").strip()
            or str(identity.get("linearExpectedEmail") or "").strip()
        ),
        linear_expected_workspace=os.environ.get("LINEAR_EXPECTED_WORKSPACE", "").strip().lower(),
        github_expected_login=(
            os.environ.get("GITHUB_EXPECTED_LOGIN", "").strip()
            or str(identity.get("githubExpectedLogin") or "").strip()
        ),
        bot_names=bot_names,
        blocker_bots=blocker_bots,
        review_repair_batch_size=_positive_integer(
            review,
            "repairBatchSize" if "repairBatchSize" in review else "maximumRounds",
        ),
        ready_label=str(review.get("readyLabel") or "").strip(),
        quiet_seconds=_positive_integer(review, "quietSeconds"),
        maximum_wait_seconds=_positive_integer(review, "maximumWaitSeconds"),
        poll_seconds=_positive_integer(review, "pollSeconds"),
        linear_marker_prefix=_required_string(linear, "markerPrefix"),
        linear_ui_section=_required_string(linear, "uiSection"),
        browser_binary=os.environ.get("ISSUE_DELIVERY_BROWSER", "").strip(),
        codex_worktree_roots=_environment_paths(
            "ISSUE_DELIVERY_CODEX_WORKTREE_ROOTS"
        ),
        superset_worktree_roots=_environment_paths(
            "ISSUE_DELIVERY_SUPERSET_WORKTREE_ROOTS"
        ),
        runtime_services_command=(
            _string_tuple(runtime, "servicesCommand") if "servicesCommand" in runtime else ()
        ),
        runtime_cloud_services_command=(
            _string_tuple(runtime, "cloudServicesCommand")
            if "cloudServicesCommand" in runtime
            else ()
        ),
        failed_review_retry=(
            _failed_review_retry(_object(review, "failedReviewRetry"))
            if "failedReviewRetry" in review
            else None
        ),
    )


def _load_environment() -> Path | None:
    explicit = os.environ.get("ISSUE_DELIVERY_ENV_FILE", "").strip()
    config_home = Path(
        os.environ.get("ISSUE_DELIVERY_CONFIG_HOME", str(DEFAULT_CONFIG_HOME))
    ).expanduser()
    candidates = [Path(explicit).expanduser()] if explicit else [config_home / ".env"]
    path = next((candidate.resolve() for candidate in candidates if candidate.is_file()), None)
    if not path:
        return None
    for number, raw_line in enumerate(path.read_text().splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line.removeprefix("export ").strip()
        key, separator, value = line.partition("=")
        if not separator or not key.strip():
            raise OrchestrationError(f"Invalid .env entry at {path}:{number}")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ.setdefault(key, value)
    return path


def _object(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise OrchestrationError(f"Profile field {key} must be an object")
    return value


def _required_string(data: dict[str, Any], key: str) -> str:
    value = str(data.get(key) or "").strip()
    if not value:
        raise OrchestrationError(f"Profile field {key} must be a non-empty string")
    return value


def _string_tuple(data: dict[str, Any], key: str) -> tuple[str, ...]:
    value = data.get(key)
    if not isinstance(value, list) or not value:
        raise OrchestrationError(f"Profile field {key} must be a non-empty array")
    items = tuple(str(item).strip() for item in value if str(item).strip())
    if len(items) != len(value):
        raise OrchestrationError(f"Profile field {key} contains an empty value")
    return items


def _blocker_bots(review: dict[str, Any]) -> tuple[str, ...]:
    if "blockerBots" in review:
        values = _string_tuple(review, "blockerBots")
    else:
        values = (_required_string(review, "blockerBot"),)
    return tuple(dict.fromkeys(value.lower() for value in values))


def _failed_review_retry(data: dict[str, Any]) -> dict[str, Any]:
    commands = _object(data, "commands")
    return {
        "bot": _required_string(data, "bot").lower(),
        "check": _required_string(data, "check"),
        "maximumRetries": _positive_integer(data, "maximumRetries"),
        "commands": {title: _required_string(commands, title) for title in commands},
        "stalledCommand": _required_string(data, "stalledCommand"),
    }


def _positive_integer(data: dict[str, Any], key: str) -> int:
    value = data.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise OrchestrationError(f"Profile field {key} must be a positive integer")
    return value


def _environment_paths(key: str) -> tuple[str, ...]:
    raw = os.environ.get(key, "").strip()
    if not raw:
        return ()
    values = [item.strip() for item in raw.split(os.pathsep)]
    if any(not item for item in values):
        raise OrchestrationError(
            f"{key} must contain non-empty paths separated by {os.pathsep!r}"
        )
    return tuple(str(Path(item).expanduser().resolve()) for item in values)
