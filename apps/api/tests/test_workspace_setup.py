import json
import os
import subprocess

import pytest
from proofline.cli import main
from proofline.decision_enforce import check_enforcement
from proofline.models import Decision
from proofline.workspace_setup import find_adr_files, refresh_decisions, setup_workspace
from sqlalchemy import func, select

RULE = 'Enforce: forbid "pymongo" in pyproject.toml'


def _adr(root, status="Accepted", rule="", extra=""):
    path = root / "docs" / "adr" / "0001-postgres.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# 1. Use Postgres\n\n## Status\n\n{status}\n\n## Context\n\nMoney.{extra}\n\n"
        f"## Decision\n\nUse PostgreSQL. Do not use MongoDB.\n\n{rule}\n"
    )
    return path


def _violating(root):
    (root / "pyproject.toml").write_text('[project]\ndependencies = [\n  "pymongo",\n]\n')


def _problems(session, root):
    refresh_decisions(session, root)
    return [(f.path, f.line) for f in check_enforcement(session, root)]


def test_adr_files_come_from_conventional_and_configured_directories(tmp_path):
    _adr(tmp_path)
    for name in ("docs/adr/README.md", "docs/adr/template.md", "docs/guide.md", "notes/a.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("# x\n")
    assert [p.name for p in find_adr_files(tmp_path)] == ["0001-postgres.md"]
    (tmp_path / ".adr-dir").write_text("notes\n")
    assert [p.name for p in find_adr_files(tmp_path)] == ["0001-postgres.md", "a.md"]


def test_setup_lists_decisions_in_place_and_is_repeatable(session, tmp_path):
    _violating(tmp_path)
    path = _adr(tmp_path, rule=RULE)
    before = path.read_text()
    first = setup_workspace(session, tmp_path)
    [item] = first["decisions"]
    assert (item["path"], item["line"]) == ("docs/adr/0001-postgres.md", 11)
    assert item["status"] == "accepted" and item["rules"] == [RULE.removeprefix("Enforce: ")]
    assert [m["name"] for m in first["undocumented"]] == ["pymongo"]
    count = session.scalar(select(func.count()).select_from(Decision))
    second = setup_workspace(session, tmp_path)
    assert second["decisions"] == first["decisions"]
    assert session.scalar(select(func.count()).select_from(Decision)) == count
    assert path.read_text() == before


def test_setup_without_any_adr_still_answers(session, tmp_path):
    _violating(tmp_path)
    result = setup_workspace(session, tmp_path)
    assert result["decisions"] == [] and result["undocumented_total"] == 1


def test_rules_follow_the_current_document(session, tmp_path):
    _violating(tmp_path)
    _adr(tmp_path)
    assert _problems(session, tmp_path) == []
    _adr(tmp_path, rule=RULE)
    assert _problems(session, tmp_path) == [("pyproject.toml", 3)]
    _adr(tmp_path, rule=RULE, extra=" More context.")
    assert _problems(session, tmp_path) == [("pyproject.toml", 3)], "reported once, not per version"
    _adr(tmp_path, rule=RULE, status="Superseded by 2")
    assert _problems(session, tmp_path) == []
    _adr(tmp_path, rule=RULE)
    assert _problems(session, tmp_path) == [("pyproject.toml", 3)]
    _adr(tmp_path)
    assert _problems(session, tmp_path) == []


def test_a_rule_is_off_on_a_branch_without_its_adr(session, tmp_path):
    _violating(tmp_path)
    path = _adr(tmp_path, rule=RULE)
    assert _problems(session, tmp_path) == [("pyproject.toml", 3)]
    path.unlink()
    assert _problems(session, tmp_path) == []


def test_approval_given_in_proofline_survives_an_unrelated_edit(session, tmp_path):
    _violating(tmp_path)
    _adr(tmp_path, status="Proposed", rule=RULE)
    assert _problems(session, tmp_path) == []
    session.scalar(select(Decision)).status = "accepted"
    session.commit()
    _adr(tmp_path, status="Proposed", rule=RULE, extra=" More context.")
    assert _problems(session, tmp_path) == [("pyproject.toml", 3)]


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    monkeypatch.delenv("PROOFLINE_DATABASE_URL", raising=False)
    monkeypatch.delenv("PROOFLINE_HOME", raising=False)
    return root


def test_cli_setup_uses_the_repository_database_and_leaves_git_hooks_alone(repo, capsys):
    _adr(repo, rule=RULE)
    main(["setup", "--repo", str(repo), "--format", "json"])
    document = json.loads(capsys.readouterr().out)
    assert document["init"]["database"]["path"] == str(repo / ".proofline" / "proofline.db")
    assert document["init"]["hook"] == {"action": "skipped", "reason": "disabled"}
    assert not (repo / ".git" / "hooks" / "pre-commit").exists()
    main(["setup", "--repo", str(repo)])
    assert "1 approved, 1 rule(s)" in capsys.readouterr().out


def test_known_files_are_read_again_only_when_touched(session, tmp_path):
    path = _adr(tmp_path)
    assert refresh_decisions(session, tmp_path).created == 1
    os.utime(path, (1, 1))
    summary = refresh_decisions(session, tmp_path)
    assert (summary.created, summary.updated, summary.unchanged) == (0, 0, 1)
