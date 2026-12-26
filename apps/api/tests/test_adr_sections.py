import pytest
from proofline.adr_sections import find_adr_decision
from proofline.decision_enforce import check_enforcement
from proofline.ingestion import extract_memories, ingest_source
from proofline.schemas import SourceCreate

NYGARD = """# 1. Use Postgres

Date: 2026-01-02

## Status

{status}

## Context

Payments need transactions.

## Decision

Use PostgreSQL for payments. Do not use MongoDB.

```sh
# not a heading
```

Enforce: forbid "pymongo" in pyproject.toml

## Consequences

More operations work.
"""


def _decisions(content):
    return [item for item in extract_memories(content) if item["kind"] == "decision"]


def test_standard_adr_becomes_one_decision_cited_in_place():
    content = NYGARD.format(status="Accepted")
    [item] = _decisions(content)
    assert item["status"] == "accepted" and item["title"] == "Use Postgres"
    assert "Do not use MongoDB" in item["statement"] and "Enforce" not in item["statement"]
    assert item["rationale"] == "Payments need transactions."
    assert item["quote"] == content[item["start_offset"] : item["end_offset"]]
    assert item["quote"].startswith("## Decision\n") and item["quote"].endswith("pyproject.toml")
    assert content.splitlines()[item["start_line"] - 1] == "## Decision"
    assert content.splitlines()[item["end_line"] - 1].startswith("Enforce:")


@pytest.mark.parametrize(
    ("status", "expected"),
    [("Rejected", "rejected"), ("Proposed", "candidate"), ("Superseded by ADR 9", "obsolete")],
)
def test_only_an_accepted_adr_enforces(session, tmp_path, status, expected):
    (tmp_path / "pyproject.toml").write_text('dependencies = ["pymongo"]\n')
    content = NYGARD.format(status=status)
    ingest_source(session, SourceCreate(title="a", uri="file:///r/a.md", content=content))
    assert [item["status"] for item in _decisions(content)] == [expected]
    assert check_enforcement(session, tmp_path) == []


def test_accepted_adr_enforces(session, tmp_path):
    (tmp_path / "pyproject.toml").write_text('dependencies = ["pymongo"]\n')
    ingest_source(
        session,
        SourceCreate(title="a", uri="file:///r/a.md", content=NYGARD.format(status="Accepted")),
    )
    [finding] = check_enforcement(session, tmp_path)
    assert (finding.problem, finding.path, finding.line) == ("violated", "pyproject.toml", 1)


def test_madr_front_matter_and_decision_outcome():
    content = (
        "---\nstatus: accepted\n---\n# Pick a queue\n\n## Context and Problem Statement\n\n"
        "Jobs get lost.\n\n## Decision Outcome\n\nChosen option: SQS, because it is managed.\n\n"
        "### Consequences\n\nVendor lock-in.\n\n## More Information\n\nNone.\n"
    )
    [item] = _decisions(content)
    assert item["statement"].startswith("Pick a queue: SQS, because it is managed.")
    assert item["quote"].endswith("Vendor lock-in.") and item["status"] == "accepted"


def test_madr_without_a_status_is_one_real_decision():
    content = (
        "---\ndecision-makers: Ana\n---\n# Name files\n\n## Decision Drivers <!-- optional -->\n\n"
        "* Speed\n\n## Decision Outcome\n\nChosen option: dashes.\n<!-- note -->\n"
    )
    [item] = _decisions(content)
    assert (item["statement"], item["status"]) == ("Name files: dashes.", "active")


def test_other_documents_keep_their_existing_extraction():
    assert find_adr_decision("# Notes\n\n## Decision\n\nShip it.\n") is None
    marked = "# A\n\nStatus: accepted\n\nDecision: Use X.\nStatus: accepted\n"
    assert find_adr_decision(marked) is None
    assert [item["statement"] for item in _decisions(marked)] == ["Use X."]
    assert find_adr_decision("# A\n\n## Status\n\nAccepted\n\n## Decision\n\n") is None


def test_crlf_offsets_stay_exact():
    content = NYGARD.format(status="Accepted").replace("\n", "\r\n")
    [item] = _decisions(content)
    assert item["quote"].startswith("## Decision\r\n") and item["quote"].endswith("pyproject.toml")
