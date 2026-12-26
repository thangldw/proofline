import json
import os
import sqlite3
import subprocess
import sys

import proofline.cli as cli_module
import pytest
from proofline.cli import main
from proofline.decision_gate import resolve_base
from proofline.ingestion import ingest_source
from proofline.models import Decision
from proofline.schemas import SourceCreate
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

ADR = 'Decision: The core must stay offline.\nEnforce: forbid "import requests" in src/*.py\n'


@pytest.fixture()
def cli_session(session, monkeypatch):
    monkeypatch.setattr(
        cli_module, "SessionLocal", sessionmaker(bind=session.get_bind(), expire_on_commit=False)
    )
    return session


def _approve(session, content, uri="file:///adr.md"):
    source, _ = ingest_source(session, SourceCreate(title="adr.md", uri=uri, content=content))
    decision = session.scalar(
        select(Decision).where(Decision.source_version_id == source.current_version_id)
    )
    decision.status = "accepted"
    session.commit()
    return source


def _git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _repo(root):
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    (root / "src").mkdir()
    (root / "src" / "core.py").write_text("import json\n")
    (root / "requirements.txt").write_text("flask==3.0\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "checkout", "-q", "-b", "topic")
    return root


def _gate(*args):
    try:
        main(["gate", *args])
    except SystemExit as exc:
        return exc.code
    return 0


def test_clean_tree_passes_and_skips_undocumented_without_a_base(cli_session, tmp_path, capsys):
    _approve(cli_session, ADR)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "core.py").write_text("import json\n")
    assert _gate("--root", str(tmp_path)) == 0
    out = capsys.readouterr().out
    assert "enforcement: passed" in out and "undocumented: skipped" in out
    assert out.rstrip().endswith("Gate passed.")


def test_violation_fails_and_every_check_still_reports(cli_session, tmp_path, capsys):
    _approve(cli_session, ADR)
    root = _repo(tmp_path / "repo")
    (root / "src" / "core.py").write_text("import requests\n")
    (root / "requirements.txt").write_text("flask==3.0\nredis==5.0\n")
    _git(root, "commit", "-qam", "add redis")
    assert _gate("--root", str(root), "--base", "main", "--format", "json") == 1
    document = json.loads(capsys.readouterr().out)
    checks = document["checks"]
    assert document["valid"] is False
    assert checks["decisions"]["status"] == "passed"
    assert checks["enforcement"]["status"] == "failed"
    assert checks["enforcement"]["findings"][0]["path"] == "src/core.py"
    assert "rule" not in checks["enforcement"]["findings"][0]
    assert checks["undocumented"]["status"] == "warning"
    assert checks["undocumented"]["items"][0]["name"] == "redis"
    assert _gate("--root", str(root), "--base", "main") == 1
    out = capsys.readouterr().out
    assert "src/core.py:1" in out and "`redis`" in out and "Gate failed." in out


def test_undocumented_is_a_warning_unless_asked_to_fail(cli_session, tmp_path, capsys):
    root = _repo(tmp_path / "repo")
    (root / "requirements.txt").write_text("flask==3.0\nredis==5.0\n")
    _git(root, "commit", "-qam", "add redis")
    assert _gate("--root", str(root), "--base", "main") == 0
    assert "undocumented: warning" in capsys.readouterr().out
    assert _gate("--root", str(root), "--base", "main", "--fail-on-undocumented") == 1
    assert _gate("--root", str(root), "--base", "main", "--ignore", "redis") == 0
    assert "undocumented: passed" in capsys.readouterr().out.splitlines()[-2]


def test_stale_citation_blocks_unless_the_root_policy_allows_it(cli_session, tmp_path, capsys):
    source = _approve(cli_session, "Decision: Use SQLite for the queue.\nReason: offline.")
    ingest_source(
        cli_session,
        SourceCreate(title="adr.md", uri=source.uri, content="Decision: Use NATS for the queue."),
    )
    assert _gate("--root", str(tmp_path)) == 1
    assert "changed after this decision was approved" in capsys.readouterr().out
    (tmp_path / "proofline.toml").write_text("version = 1\n[decision_health]\nfail_on = []\n")
    assert _gate("--root", str(tmp_path)) == 0
    assert "decisions: passed (1 non-blocking findings)" in capsys.readouterr().out
    assert _gate("--root", str(tmp_path), "--policy", str(tmp_path / "missing.toml")) == 2


def test_a_check_that_cannot_run_exits_2_without_hiding_the_others(cli_session, tmp_path, capsys):
    _approve(cli_session, ADR)
    assert _gate("--root", str(tmp_path / "missing"), "--base", "..x", "--format", "json") == 2
    checks = json.loads(capsys.readouterr().out)["checks"]
    assert checks["decisions"]["status"] == "passed"
    assert checks["enforcement"] == {"status": "error", "error": "root_not_found", "findings": []}
    assert checks["undocumented"]["error"] == "base_ref_invalid"


def test_resolve_base_prefers_upstream_then_origin_head(tmp_path):
    assert resolve_base(tmp_path) is None
    remote = _repo(tmp_path / "remote")
    _git(remote, "checkout", "-q", "main")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    main_sha = _git(clone, "rev-parse", "origin/main")
    assert resolve_base(clone) == main_sha
    _git(clone, "checkout", "-q", "-b", "local")
    assert resolve_base(clone) == main_sha
    _git(clone, "config", "user.email", "t@example.com")
    _git(clone, "config", "user.name", "t")
    _git(clone, "commit", "-q", "--allow-empty", "-m", "x")
    _git(clone, "push", "-q", "origin", "local")
    _git(clone, "branch", "-q", "--set-upstream-to", "origin/local")
    assert resolve_base(clone) == _git(clone, "rev-parse", "origin/local")


def test_refresh_reads_adrs_only_and_a_reworded_adr_does_not_block(tmp_path):
    """The real pre-push path, in a process of its own so the database is the repository's."""

    root = _repo(tmp_path / "repo")
    adr = root / "docs" / "decisions" / "0007-postgres.md"
    adr.parent.mkdir(parents=True)
    text = "# 7. Use PostgreSQL\n\n## Status\n\nAccepted\n\n## Decision\n\nStore data in {}.\n"
    adr.write_text(text.format("PostgreSQL"))
    (root / "notes.md").write_text("Decision: maybe use Redis some day.\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PROOFLINE_")}

    def gate(*extra):
        return subprocess.run(
            [sys.executable, "-m", "proofline.runtime", "gate", *extra],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
        )

    assert gate("--refresh").returncode == 0
    with sqlite3.connect(root / ".proofline" / "proofline.db") as database:
        titles = [row[0] for row in database.execute("select title from decisions")]
    assert titles == ["Use PostgreSQL"]
    adr.write_text(text.format("PostgreSQL 17"))
    reworded = gate("--refresh")
    assert reworded.returncode == 0, reworded.stdout
    assert "1 non-blocking" in reworded.stdout
    adr.write_text(text.format("PostgreSQL 17") + '\nEnforce: forbid "flask" in requirements.txt\n')
    assert "enforcement: failed" in gate("--refresh").stdout
