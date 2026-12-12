"""One local gate: stale citations, `Enforce:` rules and undocumented additions."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .decision_context import ContextError, git_diff
from .decision_enforce import EnforceError, EnforceFinding, check_enforcement
from .decision_health import DecisionHealthError, DecisionHealthFinding, check_decision_health
from .decision_policy import DecisionHealthPolicy
from .decision_undocumented import Undocumented, candidates_from_diff, find_undocumented

# Tried in order when no --base is given: the branch's upstream, then the remote default branch.
BASE_CANDIDATES = ("@{upstream}", "origin/HEAD")


@dataclass
class GateResult:
    decisions: list[DecisionHealthFinding] = field(default_factory=list)
    blocking: list[DecisionHealthFinding] = field(default_factory=list)
    enforcement: list[EnforceFinding] = field(default_factory=list)
    undocumented: list[Undocumented] = field(default_factory=list)
    base: str | None = None
    errors: dict[str, str] = field(default_factory=dict)
    fail_on_undocumented: bool = False

    @property
    def undocumented_blocks(self) -> bool:
        return self.fail_on_undocumented and bool(self.undocumented)

    @property
    def exit_code(self) -> int:
        if self.errors:
            return 2
        if self.blocking or self.enforcement or self.undocumented_blocks:
            return 1
        return 0


def resolve_base(root: Path) -> str | None:
    """Commit to diff against when none is given, or None when the repository has neither ref."""

    for candidate in BASE_CANDIDATES:
        try:
            completed = subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "rev-parse",
                    "--verify",
                    "--quiet",
                    f"{candidate}^{{commit}}",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        sha = completed.stdout.strip()
        if completed.returncode == 0 and sha:
            return sha
    return None


def run_gate(
    session: Session,
    root: Path,
    policy: DecisionHealthPolicy,
    *,
    base: str | None,
    ignore: frozenset[str] = frozenset(),
    fail_on_undocumented: bool = False,
) -> GateResult:
    """Run the three checks; one check failing to run does not stop the others."""

    result = GateResult(base=base, fail_on_undocumented=fail_on_undocumented)
    try:
        result.decisions = check_decision_health(session)
        result.blocking = [
            item for item in result.decisions if item.reason in policy.fail_on_for(item.source_uri)
        ]
    except DecisionHealthError as exc:
        result.errors["decisions"] = exc.code
    except (OSError, SQLAlchemyError):
        result.errors["decisions"] = "database_unavailable"
    try:
        result.enforcement = check_enforcement(session, root)
    except EnforceError as exc:
        result.errors["enforcement"] = exc.code
    except (OSError, SQLAlchemyError):
        result.errors["enforcement"] = "database_unavailable"
    if base is not None:
        try:
            result.undocumented = find_undocumented(
                session, candidates_from_diff(git_diff(root, base)), ignore=ignore
            )
        except ContextError as exc:
            result.errors["undocumented"] = exc.code
        except (OSError, UnicodeError, SQLAlchemyError):
            result.errors["undocumented"] = "context_unavailable"
    return result
