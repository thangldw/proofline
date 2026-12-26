"""Locate the decision of a standard Markdown ADR (Nygard, MADR) with exact offsets.

A "Decision Outcome" section (MADR) always counts. A plain "Decision" section counts only when the
document also has a readable status, so ordinary notes keep their existing extraction.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .decision_enforce import ENFORCE_LINE
from .decision_expiry import REVIEW_LINE
from .decision_import import (
    AdrImportError,
    _clean,
    has_status,
    parse_adr,
)

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_FENCE = re.compile(r"^\s{0,3}(```+|~~~+)")
_SECTION_NAMES = frozenset({"decision", "decision outcome"})
_INLINE_DECISION = re.compile(r"^(?:decision(?!-makers?)|quy(?:ế|e)t định)\s*[:\-]\s*\S", re.I)


@dataclass(frozen=True)
class AdrDecision:
    title: str
    statement: str
    rationale: str | None
    status: str
    start_offset: int
    end_offset: int


def _section_span(content: str) -> tuple[int, int] | None:
    """Offsets from the Decision heading to the last non-blank character of its section."""

    cursor = 0
    fence: str | None = None
    start: int | None = None
    level = 0
    end = 0
    body = False
    for raw in content.splitlines(keepends=True):
        line = raw.rstrip("\r\n")
        fence_match = _FENCE.match(line)
        if fence_match:
            mark = fence_match.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence):
                fence = None
        elif fence is None:
            if start is None and _INLINE_DECISION.match(line.strip()):
                return None
            heading = _HEADING.match(line)
            if heading and start is not None and len(heading.group(1)) <= level:
                break
            name = heading.group(2).strip().casefold().rstrip(":") if heading else ""
            if heading and start is None and len(heading.group(1)) > 1 and name in _SECTION_NAMES:
                start, level = cursor, len(heading.group(1))
                cursor += len(raw)
                continue
        if start is not None and line.strip():
            end, body = cursor + len(line.rstrip()), True
        cursor += len(raw)
    return (start, end) if start is not None and body else None


def _statement(section: str) -> str:
    """The section's prose without its heading and its machine-readable lines."""

    kept = [
        line
        for line in section.splitlines()[1:]
        if not ENFORCE_LINE.match(line.strip()) and not REVIEW_LINE.match(line.strip())
    ]
    text = _clean(re.sub(r"<!--.*?-->", " ", " ".join(kept)))
    return re.sub(r"^chosen option\s*[:\-]\s*", "", text, flags=re.I)


def find_adr_decision(content: str) -> AdrDecision | None:
    span = _section_span(content)
    if span is None:
        return None
    stated = has_status(content)
    section = content[span[0] : span[1]]
    if not stated and "outcome" not in section.splitlines()[0].casefold():
        return None
    try:
        parsed = parse_adr(content, "")
    except AdrImportError:
        return None
    statement = _statement(section)
    if not statement:
        return None
    title = parsed.title or statement
    return AdrDecision(
        title=title[:300],
        statement=(
            statement
            if not parsed.title or statement.casefold().startswith(title.casefold())
            else f"{title}: {statement}"
        ),
        rationale=parsed.rationale,
        # MADR leaves the status optional; other decisions without one are `active` too.
        status=parsed.status if stated else "active",
        start_offset=span[0],
        end_offset=span[1],
    )
