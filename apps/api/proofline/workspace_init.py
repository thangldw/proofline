"""`proofline init`: set up a repository in one step (database, policy file, git hook)."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.engine import Engine

from .database import initialize_database
from .git_hook import HookError, install_hook

DEFAULT_POLICY = """\
# Proofline decision policy. Schema: `proofline policy-schema`.
# Used by `proofline check-decisions --policy proofline.toml` and `proofline doctor`.
version = 1

[decision_health]
# Anchor states that fail the check.
fail_on = ["moved", "ambiguous", "changed", "deleted"]
acknowledged_is_blocking = true
allow_waiver = true
max_open_age_days = 14
# Per-directory blocking lists, longest match wins:
# overrides = [{path = "notes", fail_on = []}]
"""


@dataclass(frozen=True)
class InitStep:
    action: str
    path: str | None = None
    reason: str | None = None

    def as_dict(self) -> dict[str, str]:
        return {
            key: value
            for key, value in (
                ("action", self.action),
                ("path", self.path),
                ("reason", self.reason),
            )
            if value is not None
        }


def sqlite_path(target: Engine) -> Path | None:
    url = target.url
    if url.get_backend_name() == "sqlite" and url.database not in (None, "", ":memory:"):
        return Path(str(url.database)).resolve()
    return None


def _database_step(target: Engine) -> InitStep:
    initialize_database(target)
    path = sqlite_path(target)
    # Never echo a server URL: it can carry a password.
    return InitStep("ready", str(path)) if path else InitStep("ready", reason="external_database")


def _policy_step(path: Path, *, force: bool) -> InitStep:
    if path.exists() and not force:
        return InitStep("kept", str(path))
    action = "replaced" if path.exists() else "created"
    path.write_text(DEFAULT_POLICY, encoding="utf-8")
    return InitStep(action, str(path))


def _gitignore_step(repo: Path, database: Path | None) -> InitStep:
    """Keep a database inside the repository out of git (it holds indexed source text)."""

    if database is None or not database.is_relative_to(repo):
        return InitStep("skipped", reason="database_outside_repository")
    relative = database.relative_to(repo).as_posix()
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), "check-ignore", "-q", relative],
            capture_output=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return InitStep("skipped", reason="git_unavailable")
    if completed.returncode == 0:
        return InitStep("present")
    if completed.returncode != 1:
        return InitStep("skipped", reason="not_a_git_repository")
    entry = f"/{database.parent.relative_to(repo).as_posix()}/"
    path = repo / ".gitignore"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    separator = "" if not existing or existing.endswith("\n") else "\n"
    path.write_text(f"{existing}{separator}# Proofline local database\n{entry}\n", encoding="utf-8")
    return InitStep("added", str(path))


def _hook_step(repo: Path, *, with_decisions: bool, force: bool) -> InitStep:
    try:
        result = install_hook(repo, with_decisions=with_decisions, force=force)
    except HookError as exc:
        # A repository's own hook is kept; init still succeeds.
        return InitStep("skipped", reason=exc.code)
    return InitStep(result.action, str(result.path))


def init_workspace(
    repo: Path,
    target: Engine,
    *,
    policy_name: str = "proofline.toml",
    hook: bool = True,
    with_decisions: bool = False,
    force: bool = False,
) -> dict[str, dict[str, str]]:
    """Create or migrate the database, write a default policy file, keep a database that lives
    in the repository out of git, and install the hook.

    Safe to run again: the database is only migrated, an existing policy file is kept and the
    hook is rewritten only when Proofline wrote it (or with ``force``).
    """

    repo = repo.resolve()
    return {
        "database": _database_step(target).as_dict(),
        "policy": _policy_step(repo / policy_name, force=force).as_dict(),
        "gitignore": _gitignore_step(repo, sqlite_path(target)).as_dict(),
        "hook": (
            _hook_step(repo, with_decisions=with_decisions, force=force)
            if hook
            else InitStep("skipped", reason="disabled")
        ).as_dict(),
    }
