import json
import subprocess

from proofline.database import make_engine
from proofline.decision_policy import DecisionHealthPolicy, load_decision_policy
from proofline.git_hook import HOOK_MARKER, hook_path
from proofline.workspace_init import DEFAULT_POLICY, init_workspace
from sqlalchemy import inspect


def _repo(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def test_default_policy_file_matches_loader_defaults(tmp_path):
    path = tmp_path / "proofline.toml"
    path.write_text(DEFAULT_POLICY, encoding="utf-8")
    assert load_decision_policy(path) == DecisionHealthPolicy()


def test_init_creates_database_policy_and_hook_and_is_idempotent(tmp_path):
    repo = _repo(tmp_path)
    engine = make_engine(f"sqlite:///{tmp_path / 'home' / 'proofline.db'}")

    first = init_workspace(repo, engine)
    assert first["database"] == {
        "action": "ready",
        "path": str((tmp_path / "home" / "proofline.db").resolve()),
    }
    assert inspect(engine).get_table_names()
    assert first["policy"] == {
        "action": "created",
        "path": str((repo / "proofline.toml").resolve()),
    }
    assert first["hook"]["action"] == "installed"
    assert HOOK_MARKER in hook_path(repo).read_text()

    (repo / "proofline.toml").write_text(DEFAULT_POLICY + "# mine\n", encoding="utf-8")
    second = init_workspace(repo, engine, with_decisions=True)
    assert second["policy"]["action"] == "kept"
    assert (repo / "proofline.toml").read_text().endswith("# mine\n")
    assert "check-decisions" in hook_path(repo).read_text()
    engine.dispose()


def test_init_keeps_a_foreign_hook_unless_forced(tmp_path):
    repo = _repo(tmp_path)
    path = hook_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\necho mine\n")
    engine = make_engine(f"sqlite:///{tmp_path / 'p.db'}")

    result = init_workspace(repo, engine)
    assert result["hook"] == {"action": "skipped", "reason": "hook_exists"}
    assert path.read_text() == "#!/bin/sh\necho mine\n"

    forced = init_workspace(repo, engine, force=True)
    assert forced["hook"]["action"] == "installed" and forced["policy"]["action"] == "replaced"
    assert HOOK_MARKER in path.read_text()
    engine.dispose()


def test_init_outside_git_and_without_hook(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    folder = tmp_path / "plain"
    folder.mkdir()
    assert init_workspace(folder, engine)["hook"] == {
        "action": "skipped",
        "reason": "not_a_git_repository",
    }
    repo = _repo(tmp_path)
    assert init_workspace(repo, engine, hook=False)["hook"] == {
        "action": "skipped",
        "reason": "disabled",
    }
    assert not hook_path(repo).exists()
    engine.dispose()


def test_cli_init_prints_json(tmp_path, monkeypatch, capsys):
    import proofline.cli as cli

    engine = make_engine(f"sqlite:///{tmp_path / 'cli.db'}")
    monkeypatch.setattr(cli, "engine", engine)
    monkeypatch.setenv("PROOFLINE_HOME", str(tmp_path))
    repo = _repo(tmp_path)
    cli.main(["init", "--repo", str(repo), "--no-hook"])
    document = json.loads(capsys.readouterr().out)
    assert document["policy"]["action"] == "created"
    assert document["hook"]["reason"] == "disabled"
    engine.dispose()


def test_init_ignores_a_database_inside_the_repository(tmp_path):
    repo = _repo(tmp_path)
    (repo / ".gitignore").write_text("node_modules/", encoding="utf-8")
    engine = make_engine(f"sqlite:///{repo / '.proofline' / 'proofline.db'}")
    assert init_workspace(repo, engine)["gitignore"]["action"] == "added"
    assert (repo / ".gitignore").read_text() == (
        "node_modules/\n# Proofline local database\n/.proofline/\n"
    )
    assert init_workspace(repo, engine)["gitignore"] == {"action": "present"}
    outside = make_engine(f"sqlite:///{tmp_path / 'elsewhere.db'}")
    assert init_workspace(repo, outside)["gitignore"]["reason"] == "database_outside_repository"
    engine.dispose()
    outside.dispose()


def test_cli_init_defaults_to_the_repository_database(tmp_path, monkeypatch, capsys):
    import proofline.cli as cli

    monkeypatch.delenv("PROOFLINE_DATABASE_URL", raising=False)
    monkeypatch.delenv("PROOFLINE_HOME", raising=False)
    repo = _repo(tmp_path)
    cli.main(["init", "--repo", str(repo)])
    document = json.loads(capsys.readouterr().out)
    assert document["database"]["path"] == str((repo / ".proofline" / "proofline.db").resolve())
    assert document["gitignore"]["action"] == "added"
    assert document["hook"]["action"] == "installed"
