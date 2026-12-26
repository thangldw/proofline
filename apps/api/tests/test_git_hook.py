import json
import os
import subprocess

import pytest
from proofline.cli import main
from proofline.git_hook import (
    HOOK_MARKER,
    PRE_PUSH_MARKER,
    HookError,
    install_hook,
    render_hook,
    uninstall_hook,
)


def _repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def test_install_writes_executable_marked_hook_and_uninstall_removes_it(tmp_path):
    repo = _repo(tmp_path)
    result = install_hook(repo)
    assert result.action == "installed"
    assert result.path.name == "pre-commit" and os.access(result.path, os.X_OK)
    text = result.path.read_text()
    assert HOOK_MARKER in text and "check-code-refs" in text and "check-decisions" not in text
    assert install_hook(repo, with_decisions=True).action == "installed"
    assert "check-decisions" in result.path.read_text()
    assert uninstall_hook(repo).action == "removed"
    assert not result.path.exists()
    assert uninstall_hook(repo).action == "absent"


def test_foreign_hook_is_never_overwritten_or_removed_without_force(tmp_path):
    repo = _repo(tmp_path)
    path = install_hook(repo).path
    path.write_text("#!/bin/sh\necho mine\n")
    with pytest.raises(HookError) as exists:
        install_hook(repo)
    assert exists.value.code == "hook_exists"
    with pytest.raises(HookError) as unmanaged:
        uninstall_hook(repo)
    assert unmanaged.value.code == "hook_not_managed"
    assert path.read_text().startswith("#!/bin/sh\necho mine")
    install_hook(repo, force=True)
    assert HOOK_MARKER in path.read_text()


def test_not_a_repository_and_custom_hooks_path(tmp_path):
    with pytest.raises(HookError) as caught:
        install_hook(tmp_path / "missing")
    assert caught.value.code == "not_a_git_repository"
    (tmp_path / "r").mkdir()
    repo = _repo(tmp_path / "r")
    subprocess.run(["git", "-C", str(repo), "config", "core.hooksPath", ".githooks"], check=True)
    assert install_hook(repo).path == repo / ".githooks" / "pre-commit"


def test_hook_script_runs_checks_and_skips_without_proofline(tmp_path):
    repo = _repo(tmp_path)
    path = install_hook(repo).path
    (repo / "a.py").write_text("x = 1\n")
    subprocess.run(["git", "-C", str(repo), "add", "a.py"], check=True)
    empty_path = {**os.environ, "PATH": "/usr/bin:/bin"}
    ran = subprocess.run([str(path)], cwd=repo, env=empty_path, capture_output=True, text=True)
    assert ran.returncode == 0 and "skipping" in ran.stderr
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "proofline").write_text('#!/bin/sh\necho "$@" >> "$0.log"\nexit 3\n')
    (stub / "proofline").chmod(0o755)
    with_stub = {**os.environ, "PATH": f"{stub}:/usr/bin:/bin"}
    failed = subprocess.run([str(path)], cwd=repo, env=with_stub, capture_output=True, text=True)
    assert failed.returncode == 1
    assert "check-code-refs a.py" in (stub / "proofline.log").read_text()
    assert render_hook(with_decisions=True).count("exit 1") == 3


def test_cli_hook_install_and_uninstall(tmp_path, capsys):
    repo = _repo(tmp_path)
    main(["hook", "install", "--repo", str(repo)])
    assert json.loads(capsys.readouterr().out)["action"] == "installed"
    main(["hook", "uninstall", "--repo", str(repo)])
    assert json.loads(capsys.readouterr().out)["action"] == "removed"
    with pytest.raises(SystemExit) as caught:
        main(["hook", "install", "--repo", str(repo / "nope")])
    assert caught.value.code == 2


def test_pre_push_hook_runs_sync_then_gate_and_is_managed_separately(tmp_path):
    repo = _repo(tmp_path)
    pre_commit = install_hook(repo).path
    result = install_hook(repo, stage="pre-push")
    assert result.path.name == "pre-push" and os.access(result.path, os.X_OK)
    text = result.path.read_text()
    assert PRE_PUSH_MARKER in text and HOOK_MARKER not in text
    assert "proofline gate --refresh --root" in text and "proofline sync" not in text
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "proofline").write_text('#!/bin/sh\necho "$1" >> "$0.log"\n[ "$1" != gate ]\n')
    (stub / "proofline").chmod(0o755)
    env = {**os.environ, "PATH": f"{stub}:/usr/bin:/bin"}
    ran = subprocess.run([str(result.path)], cwd=repo, env=env, capture_output=True, text=True)
    assert ran.returncode == 1
    assert (stub / "proofline.log").read_text().split() == ["gate"]
    assert uninstall_hook(repo, "pre-push").action == "removed"
    assert pre_commit.exists() and not result.path.exists()


def test_pre_push_refuses_a_foreign_hook_and_the_pre_commit_marker(tmp_path, capsys):
    repo = _repo(tmp_path)
    path = install_hook(repo).path.with_name("pre-push")
    path.write_text(f"#!/bin/sh\n{HOOK_MARKER}\necho mine\n")
    with pytest.raises(HookError) as exists:
        install_hook(repo, stage="pre-push")
    assert exists.value.code == "hook_exists"
    with pytest.raises(SystemExit) as caught:
        main(["hook", "install", "--stage", "pre-push", "--repo", str(repo)])
    assert caught.value.code == 2
    err = capsys.readouterr().err
    assert "proofline gate --refresh || exit 1" in err and "--force" in err
    assert "echo mine" in path.read_text()
    with pytest.raises(SystemExit) as invalid:
        main(["hook", "install", "--stage", "pre-push", "--with-decisions", "--repo", str(repo)])
    assert invalid.value.code == 2
    main(["hook", "install", "--stage", "pre-push", "--force", "--repo", str(repo)])
    assert PRE_PUSH_MARKER in path.read_text()
    capsys.readouterr()
    main(["hook", "uninstall", "--stage", "pre-push", "--repo", str(repo)])
    assert json.loads(capsys.readouterr().out)["action"] == "removed"


def test_pre_push_refuses_a_hooks_directory_shared_between_repositories(tmp_path, capsys):
    (tmp_path / "r").mkdir()
    repo = _repo(tmp_path / "r")
    shared = tmp_path / "shared"
    subprocess.run(["git", "-C", str(repo), "config", "core.hooksPath", str(shared)], check=True)
    with pytest.raises(SystemExit) as caught:
        main(["hook", "install", "--stage", "pre-push", "--repo", str(repo)])
    assert caught.value.code == 2
    assert "every repository" in capsys.readouterr().err
    assert not shared.exists()


def test_pre_push_installs_from_a_linked_worktree(tmp_path):
    (tmp_path / "r").mkdir()
    repo = _repo(tmp_path / "r")
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    git = ["git", "-C", str(repo), *identity]
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
    subprocess.run([*git, "worktree", "add", "-q", str(tmp_path / "w")], check=True)
    assert install_hook(tmp_path / "w", stage="pre-push").action == "installed"
