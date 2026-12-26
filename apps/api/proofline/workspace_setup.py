"""`proofline setup`: find what a repository has already decided and index it in place."""

from __future__ import annotations

import hashlib
from datetime import UTC
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from .decision_enforce import rules_in_quote
from .decision_undocumented import candidates_from_files, find_undocumented
from .ingestion import extract_decisions
from .models import Source
from .workspace_sync import SyncSummary, discover_documents, discover_files, sync_folder

ADR_DIRECTORIES = frozenset(
    {"adr", "adrs", "decisions", "architecture-decisions", "architecture_decisions"}
)
NOT_ADRS = ("readme", "index", "template", "adr-template", "0000-template")
MAX_CANDIDATES = 20


def find_adr_files(root: Path) -> list[Path]:
    """Markdown files in directories that conventionally hold ADRs (or named by `.adr-dir`)."""

    root = root.resolve()
    configured: Path | None = None
    marker = root / ".adr-dir"
    if marker.is_file():
        try:
            configured = (root / marker.read_text(encoding="utf-8").strip()).resolve()
        except (OSError, UnicodeError):
            configured = None
    found = []
    for path in discover_documents(root):
        parents = path.relative_to(root).parts[:-1]
        in_adr_directory = any(part.casefold() in ADR_DIRECTORIES for part in parents) or (
            configured is not None and configured != root and configured in path.parents
        )
        if (
            in_adr_directory
            and path.suffix.casefold() in {".md", ".markdown"}
            and path.stem.casefold() not in NOT_ADRS
            and not path.is_symlink()
        ):
            found.append(path)
    return found


def _describe(root: Path, files: list[Path]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    decisions: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        try:
            extracted = extract_decisions(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            skipped.append({"path": relative, "reason": "unreadable"})
            continue
        if not extracted:
            skipped.append({"path": relative, "reason": "no_decision_found"})
        for item in extracted:
            decisions.append(
                {
                    "path": relative,
                    "line": item["start_line"],
                    "end_line": item["end_line"],
                    "title": item["title"],
                    "statement": item["statement"],
                    "status": item["status"],
                    "rules": rules_in_quote(item["quote"]),
                }
            )
    return decisions, skipped


def known_files(session: Session, root: Path) -> list[Path]:
    """Files under root that are already indexed and were touched since."""

    changed = []
    for source in session.scalars(select(Source).where(Source.uri.like("file:///%"))):
        path = Path(unquote(urlparse(source.uri or "").path))
        if root not in path.parents or not path.is_file():
            continue
        indexed = source.indexed_at
        if indexed is not None and indexed.tzinfo is None:
            indexed = indexed.replace(tzinfo=UTC)
        if indexed is None or path.stat().st_mtime >= indexed.timestamp():
            changed.append(path)
    return changed


def refresh_decisions(session: Session, root: Path) -> SyncSummary:
    """Index ADRs in place and re-read indexed files that changed, e.g. after `git pull`."""

    root = root.resolve()
    files = sorted({*find_adr_files(root), *known_files(session, root)})
    return sync_folder(session, root, documents=files)


def setup_workspace(session: Session, root: Path) -> dict[str, Any]:
    root = root.resolve()
    files = find_adr_files(root)
    summary = refresh_decisions(session, root)
    decisions, skipped = _describe(root, files)
    missing = find_undocumented(session, candidates_from_files(root, discover_files(root)))
    missing.sort(key=lambda item: (item.kind != "infrastructure", item.path, item.name))
    return {
        "decisions": decisions,
        "skipped": skipped,
        "sync": summary.model_dump(),
        "undocumented": [item.model_dump() for item in missing[:MAX_CANDIDATES]],
        "undocumented_total": len(missing),
    }


def render_setup(result: dict[str, Any]) -> str:
    decisions = result["decisions"]
    approved = [item for item in decisions if item["status"] in ("active", "accepted")]
    rules = sum(len(item["rules"]) for item in approved)
    lines = [f"Found {len(decisions)} decision(s), {len(approved)} approved, {rules} rule(s)."]
    for item in decisions:
        lines.append(f"- {item['path']}:{item['line']} [{item['status']}] {item['title']}")
        lines.extend(f"    Enforce: {rule}" for rule in item["rules"])
    lines.extend(f"- skipped {item['path']}: {item['reason']}" for item in result["skipped"])
    if approved and not rules:
        lines.append(
            "No approved decision has a rule yet, so nothing is blocked. "
            "Check a rule with `proofline try-rule`, then add it to the Decision section."
        )
    if result["undocumented_total"]:
        names = ", ".join(item["name"] for item in result["undocumented"][:5])
        lines.append(f"{result['undocumented_total']} addition(s) have no decision, e.g. {names}.")
    return "\n".join(lines) + "\n"


def suggestion_marker(root: Path) -> Path:
    base = Path.home() / ".proofline" / "suggested"
    return base / hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:32]
