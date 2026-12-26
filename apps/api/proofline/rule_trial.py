"""`proofline try-rule`: dry-run one Enforce rule without writing anything."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from .decision_enforce import EnforceError, evaluate_rule, parse_rule, rule_files
from .decision_structured import SAMPLE_MANIFESTS


@dataclass(frozen=True)
class RuleTrial:
    rule: str
    valid: bool
    files_covered: int = 0
    current_problems: tuple[dict[str, str | int | None], ...] = ()
    sample_path: str | None = None
    sample_line: str | None = None
    sample_blocked: bool | None = None

    def model_dump(self) -> dict[str, object]:
        return {**asdict(self), "current_problems": list(self.current_problems)}


def try_rule(root: Path, text: str, line: str | None = None, path: str | None = None) -> RuleTrial:
    """Say whether the rule parses, whether today's code breaks it, and whether `line` would.

    A sample is judged for `forbid` rules only: whether one line breaks a `require` rule depends
    on the rest of the file, so the answer stays None.
    """

    if not root.is_dir():
        raise EnforceError("root_not_found")
    root = root.resolve()
    rule = parse_rule(text)
    if rule is None:
        return RuleTrial(text.strip(), False)
    problems = tuple(
        {"problem": problem, "path": found, "line": number}
        for problem, found, number in evaluate_rule(root, rule)
    )
    blocked: bool | None = None
    if line is not None and path is None and not any(char in rule.glob for char in "*?"):
        path = rule.glob
    if line is not None and rule.kind.startswith("forbid"):
        if path is not None:
            blocked = rule.covers(path) and rule.forbidden_line(path, line)
        elif rule.structured:  # the line shows which kind of file it belongs to
            samples = SAMPLE_MANIFESTS if rule.kind == "forbid_dependency" else ("example.py",)
            path = next((item for item in samples if rule.forbidden_line(item, line)), None)
            blocked = path is not None
    return RuleTrial(rule.text, True, len(rule_files(root, rule)), problems, path, line, blocked)


def render_trial(trial: RuleTrial) -> str:
    if not trial.valid:
        return (
            "Rule is not valid. Use one of:\n"
            "  forbid dependency NAME\n  forbid import MODULE [in path/glob.py]\n"
            '  forbid "text" in path/glob\n  require "text" in path/glob\n  require file path\n'
        )
    lines = [f"Rule is valid and covers {trial.files_covered} file(s) today."]
    if trial.current_problems:
        lines.append(f"Current code breaks it in {len(trial.current_problems)} place(s):")
        for item in trial.current_problems[:20]:
            where = f"{item['path']}:{item['line']}" if item["line"] else str(item["path"])
            lines.append(f"  {item['problem']} {where}")
    else:
        lines.append("Current code does not break it.")
    if trial.sample_blocked is not None:
        verdict = "BLOCKED" if trial.sample_blocked else "allowed"
        where = f" to {trial.sample_path}" if trial.sample_path else ""
        lines.append(f"Adding {trial.sample_line!r}{where}: {verdict}")
    return "\n".join(lines) + "\n"
