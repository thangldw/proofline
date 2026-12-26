from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .decision_structured import (
    SAMPLE_MANIFESTS,
    dependency_line,
    dependency_lines,
    import_line,
    import_lines,
    manifest_type,
)
from .models import Decision, Source, SourceVersion

ENFORCE_LINE = re.compile(r"^enforce\s*:\s*(.+?)\s*$", re.I)
_FORBID = re.compile(r'^(forbid|require)\s+"([^"\n]{1,200})"\s+in\s+(\S+)$', re.I)
_FORBID_NAME = re.compile(
    r"^forbid\s+(?:(dependency)\s+(@?[A-Za-z0-9][A-Za-z0-9._/-]{0,199})"
    r"|(import)\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*))(?:\s+in\s+(\S+))?$",
    re.I,
)
_REQUIRE_FILE = re.compile(r"^require\s+file\s+(\S+)$", re.I)
SKIP_DIRECTORIES = frozenset({".git", "node_modules", ".venv", "__pycache__", "dist", "build"})
MAX_FILE_BYTES = 1_000_000
MAX_FILES = 20_000


class EnforceError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Rule:
    kind: str  # forbid | forbid_dependency | forbid_import | require | require_file
    pattern: str
    glob: str
    text: str

    @property
    def structured(self) -> bool:
        return self.kind in ("forbid_dependency", "forbid_import")

    def covers(self, path: str) -> bool:
        """Whether the rule looks at this repository-relative file."""

        if not glob_regex(self.glob).match(path):
            return False
        if not self.structured:
            return True
        if any(part in SKIP_DIRECTORIES for part in path.split("/")):
            return False
        if self.kind == "forbid_import":
            return path.endswith((".py", ".pyi"))
        return manifest_type(path) is not None

    def forbidden_line(self, path: str, line: str) -> bool:
        """Judge one line without the rest of its file."""

        if self.kind == "forbid_dependency":
            return dependency_line(path, line, self.pattern)
        if self.kind == "forbid_import":
            return import_line(line, self.pattern)
        return self.kind == "forbid" and self.pattern in line

    def forbidden_lines(self, path: str, text: str) -> list[int]:
        """Line numbers in the whole file that break the rule."""

        if self.kind == "forbid_dependency":
            return dependency_lines(path, text, self.pattern)
        if self.kind == "forbid_import":
            return import_lines(text, self.pattern)
        return [n for n, line in enumerate(text.splitlines(), 1) if self.forbidden_line(path, line)]


@dataclass(frozen=True)
class EnforceFinding:
    decision_id: str
    rule_index: int
    rule: str
    problem: str  # violated | missing | rule_invalid
    path: str | None = None
    line: int | None = None

    def model_dump(self) -> dict[str, str | int | None]:
        return asdict(self)

    def content_free_model_dump(self) -> dict[str, str | int | None]:
        document = self.model_dump()
        document.pop("rule")
        return document


def _safe_glob(value: str) -> bool:
    parts = value.replace("\\", "/").split("/")
    return bool(value) and not value.startswith("/") and ".." not in parts and ":" not in value


def parse_rule(text: str) -> Rule | None:
    """Parse one declarative rule; None when the syntax or the glob is not acceptable.

    Patterns are literal, case-sensitive substrings, or whole dependency and module names: a
    decision's text must never be able to run code or a regular expression on the repository.
    """

    text = text.strip()
    match = _FORBID.match(text)
    if match and _safe_glob(match.group(3)):
        verb = match.group(1).casefold()
        return Rule(verb, match.group(2), match.group(3), text)
    match = _FORBID_NAME.match(text)
    if match:
        glob = match.group(5) or "**/*"
        rule = Rule(
            "forbid_dependency" if match.group(1) else "forbid_import",
            match.group(2) or match.group(4),
            glob,
            text,
        )
        return rule if _safe_glob(glob) and _can_match(rule) else None
    match = _REQUIRE_FILE.match(text)
    if match and _safe_glob(match.group(1)):
        return Rule("require_file", "", match.group(1), text)
    return None


def _can_match(rule: Rule) -> bool:
    """Refuse a glob such as `src/**/*.ts` that a name rule would silently never check."""

    name = rule.glob.rsplit("/", 1)[-1]
    if rule.kind == "forbid_import":
        return name.endswith((".py", ".pyi", "*"))
    if not any(char in name for char in "*?"):
        return manifest_type(rule.glob) is not None
    last = glob_regex(name)
    return any(last.match(sample.rsplit("/", 1)[-1]) for sample in SAMPLE_MANIFESTS)


def glob_regex(pattern: str) -> re.Pattern[str]:
    out = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            out.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            out.append(".*")
            index += 2
        elif pattern[index] == "*":
            out.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            out.append("[^/]")
            index += 1
        else:
            out.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(out) + r"\Z")


def rules_in_quote(quote: str) -> list[str]:
    return [m.group(1) for line in quote.splitlines() if (m := ENFORCE_LINE.match(line.strip()))]


def _files(root: Path, pattern: str) -> list[Path]:
    found: list[Path] = []
    for path in sorted(root.glob(pattern)):
        relative = path.relative_to(root).parts
        if path.is_symlink() or not path.is_file() or any(p in SKIP_DIRECTORIES for p in relative):
            continue
        found.append(path)
        if len(found) > MAX_FILES:
            raise EnforceError("too_many_files")
    return found


def rule_files(root: Path, rule: Rule) -> list[Path]:
    """Files of the checkout the rule looks at."""

    if not rule.structured:
        return _files(root, rule.glob)
    found: list[Path] = []
    for directory, names, files in os.walk(root):
        names[:] = sorted(name for name in names if name not in SKIP_DIRECTORIES)
        for file in sorted(files):
            path = Path(directory, file)
            if rule.covers(path.relative_to(root).as_posix()) and not path.is_symlink():
                found.append(path)
                if len(found) > MAX_FILES:
                    raise EnforceError("too_many_files")
    return found


def _read(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def evaluate_rule(
    root: Path, rule: Rule, *, only_path: str | None = None
) -> list[tuple[str, str, int | None]]:
    """Return (problem, path, line) tuples; an empty list means the rule holds.

    `only_path` lets a name rule read one file instead of walking the repository.
    """

    if rule.kind == "require_file":
        matches = _files(root, rule.glob)
        return [] if matches else [("missing", rule.glob, None)]
    if rule.structured:
        files = rule_files(root, rule) if only_path is None else [root / only_path]
        return [
            ("violated", relative, number)
            for path in files
            if (text := _read(path)) is not None
            for relative in [path.relative_to(root).as_posix()]
            for number in rule.forbidden_lines(relative, text)
        ]
    outcomes: list[tuple[str, str, int | None]] = []
    present = False
    for path in _files(root, rule.glob):
        text = _read(path)
        if text is None:
            continue
        relative = path.relative_to(root).as_posix()
        for number, line in enumerate(text.splitlines(), start=1):
            if rule.pattern in line:
                present = True
                if rule.kind == "forbid":
                    outcomes.append(("violated", relative, number))
    if rule.kind == "require" and not present:
        return [("missing", rule.glob, None)]
    return outcomes


def _file_is_gone(source: Source, root: Path | None) -> bool:
    """True when the source is a file of this checkout that this checkout does not have."""

    if root is None or not (source.uri or "").startswith("file:///"):
        return False
    path = Path(unquote(urlparse(source.uri or "").path))
    return root.resolve() in path.parents and not path.exists()


def _still_declared(quote: str, start: int, cited: str, current: str) -> bool:
    """Whether the current text still holds the cited decision with the status it had.

    A status a person set in Proofline survives unrelated edits: only a change to the status
    written in the document, or to the cited text itself, hands over to the current version.
    """

    from .ingestion import extract_memories  # ingestion imports this module

    before = next(
        (item["status"] for item in extract_memories(cited) if item["start_offset"] == start), None
    )
    if before is None:  # recorded by hand or by a model, not read from a marker
        return quote in current
    return before in [
        item["status"] for item in extract_memories(current) if item["quote"] == quote
    ]


def governing_rules(session: Session, root: Path | None = None) -> list[tuple[Decision, list[str]]]:
    """Approved decisions with the `Enforce:` texts that apply to the current documents.

    History keeps every version of a decision. A rule applies only while the current version of
    its document still says it, so superseding an ADR or dropping a rule takes effect on sync.
    The replaced decision is still reported by `check-decisions` for review.
    """

    rows = session.execute(
        select(Decision, Source, SourceVersion)
        .join(Source, Source.id == Decision.source_id)
        .join(SourceVersion, SourceVersion.id == Decision.source_version_id)
        .options(selectinload(Decision.evidence))
        .where(Decision.status.in_(("active", "accepted")))
        .order_by(SourceVersion.version_number, Decision.id)
    ).all()
    governing: list[tuple[Decision, list[str]]] = []
    seen: set[tuple[str, str]] = set()
    for decision, source, cited in rows:
        texts: list[str] = []
        for evidence in decision.evidence:
            if evidence.binding_state != "active":
                continue
            rules = rules_in_quote(evidence.quote)
            if not rules or (source.id, evidence.quote) in seen or _file_is_gone(source, root):
                continue
            if source.current_version_id not in (None, cited.id):
                current = session.get(SourceVersion, source.current_version_id)
                if current is not None and not _still_declared(
                    evidence.quote, evidence.start_offset, cited.content, current.content
                ):
                    continue
            seen.add((source.id, evidence.quote))
            texts.extend(rules)
        if texts:
            governing.append((decision, list(dict.fromkeys(texts))))
    return sorted(governing, key=lambda item: item[0].id)


def check_enforcement(
    session: Session, root: Path, *, only_path: str | None = None
) -> list[EnforceFinding]:
    """Check declarative `Enforce:` rules of approved decisions against the files under root."""

    if not root.is_dir():
        raise EnforceError("root_not_found")
    root = root.resolve()
    findings: list[EnforceFinding] = []
    for decision, texts in governing_rules(session, root):
        for index, text in enumerate(texts, start=1):
            rule = parse_rule(text)
            if rule is None:
                findings.append(EnforceFinding(decision.id, index, text, "rule_invalid"))
                continue
            if only_path is not None and rule.kind != "require_file" and not rule.covers(only_path):
                continue
            findings.extend(
                EnforceFinding(decision.id, index, text, problem, path, line)
                for problem, path, line in evaluate_rule(root, rule, only_path=only_path)
            )
    return findings
