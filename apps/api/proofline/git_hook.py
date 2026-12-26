from __future__ import annotations

import os
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

HOOK_MARKER = "# proofline-managed pre-commit hook"
PRE_PUSH_MARKER = "# proofline-managed pre-push hook"
STAGES = ("pre-commit", "pre-push")

_BASE = f"""#!/bin/sh
{HOOK_MARKER} (remove with `proofline hook uninstall`)
if ! command -v proofline >/dev/null 2>&1; then
  echo "proofline not on PATH; skipping decision checks" >&2
  exit 0
fi
files=$(git diff --cached --name-only --diff-filter=ACM)
if [ -n "$files" ]; then
  git diff --cached --name-only -z --diff-filter=ACM | xargs -0 proofline check-code-refs || exit 1
fi
"""

_DECISIONS = """proofline sync "$(git rev-parse --show-toplevel)" --format json >/dev/null || exit 1
proofline check-decisions || exit 1
"""

_PRE_PUSH = f"""#!/bin/sh
{PRE_PUSH_MARKER} (remove with `proofline hook uninstall --stage pre-push`)
if ! command -v proofline >/dev/null 2>&1; then
  echo "proofline not on PATH; skipping decision gate" >&2
  exit 0
fi
top=$(git rev-parse --show-toplevel) || exit 1
cd "$top" || exit 1
proofline gate --refresh --root "$top" || exit 1
"""


class HookError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class HookResult:
    path: Path
    action: str


def render_hook(*, with_decisions: bool, stage: str = "pre-commit") -> str:
    if stage == "pre-push":
        return _PRE_PUSH
    return _BASE + (_DECISIONS if with_decisions else "")


def _marker(stage: str) -> str:
    return PRE_PUSH_MARKER if stage == "pre-push" else HOOK_MARKER


def hook_path(repo: Path, stage: str = "pre-commit") -> Path:
    if stage not in STAGES:
        raise HookError("hook_stage_invalid")
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--git-path", f"hooks/{stage}"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HookError("git_unavailable") from exc
    if completed.returncode != 0 or not completed.stdout.strip():
        raise HookError("not_a_git_repository")
    path = Path(completed.stdout.strip())
    return path if path.is_absolute() else repo / path


def _shared_between_repositories(repo: Path, path: Path) -> bool:
    """True when `core.hooksPath` points outside this repository, e.g. a machine-wide directory."""

    completed = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--show-toplevel", "--git-common-dir"],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    homes = [(repo / line).resolve() for line in completed.stdout.splitlines() if line]
    target = path.parent.resolve()
    return not any(target.is_relative_to(home) for home in homes)


def _ours(path: Path, stage: str) -> bool:
    try:
        return _marker(stage) in path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False


def install_hook(
    repo: Path, *, with_decisions: bool = False, force: bool = False, stage: str = "pre-commit"
) -> HookResult:
    path = hook_path(repo, stage)
    if stage == "pre-push" and _shared_between_repositories(repo, path):
        raise HookError("hooks_path_shared")
    if path.exists() and not _ours(path, stage) and not force:
        raise HookError("hook_exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_hook(with_decisions=with_decisions, stage=stage), encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return HookResult(path, "installed")


def uninstall_hook(repo: Path, stage: str = "pre-commit") -> HookResult:
    path = hook_path(repo, stage)
    if not path.exists():
        return HookResult(path, "absent")
    if not _ours(path, stage):
        raise HookError("hook_not_managed")
    os.remove(path)
    return HookResult(path, "removed")
