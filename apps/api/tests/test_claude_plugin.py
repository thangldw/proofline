import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest
from proofline.cli import main

ROOT = Path(__file__).resolve().parents[3]


def _json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def test_plugin_and_marketplace_agree_with_the_package_version():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    plugin = _json("plugins/proofline/.claude-plugin/plugin.json")
    marketplace = _json(".claude-plugin/marketplace.json")
    assert plugin["name"] == "proofline" and plugin["version"] == version
    [entry] = marketplace["plugins"]
    assert entry["name"] == plugin["name"] and entry["version"] == version
    assert entry["source"] == "./plugins/proofline"
    assert "hooks" not in plugin, "hooks/hooks.json is loaded by convention; naming it duplicates"


def test_hooks_only_call_the_agent_hook_and_never_fail_the_session():
    hooks = _json("plugins/proofline/hooks/hooks.json")["hooks"]
    phases = {"SessionStart": "session", "PreToolUse": "pre", "PostToolUse": "post"}
    assert set(hooks) == set(phases)
    for event, groups in hooks.items():
        [group] = groups
        edits = "Edit|Write|MultiEdit|apply_patch"
        assert group["matcher"] == ("startup|resume" if event == "SessionStart" else edits)
        [hook] = group["hooks"]
        assert hook["type"] == "command" and hook["timeout"] <= 30
        assert hook["command"] == "${CLAUDE_PLUGIN_ROOT}/hooks/" + phases[event] + ".sh"
        script = (ROOT / "plugins/proofline/hooks" / f"{phases[event]}.sh").read_text()
        assert f"proofline agent-hook {phases[event]} || true" in script
        assert "command -v proofline" in script


def test_registered_hook_commands_exist_in_the_cli(capsys):
    with pytest.raises(SystemExit) as caught:
        main(["agent-hook", "sideways"])
    assert caught.value.code == 2
    capsys.readouterr()
    for phase in ("pre", "post", "session"):
        with pytest.raises(SystemExit):
            main(["agent-hook", phase, "--help"])
        assert "usage:" in capsys.readouterr().out


@pytest.mark.parametrize("phase", ["pre", "post", "session"])
def test_hook_command_is_silent_without_the_cli_and_forwards_when_present(phase, tmp_path):
    script = ROOT / "plugins/proofline/hooks" / f"{phase}.sh"
    assert os.access(script, os.X_OK)
    command = str(script)
    bare = {**os.environ, "PATH": "/usr/bin:/bin"}
    absent = subprocess.run(
        [command], capture_output=True, text=True, env=bare, input="{}", cwd=tmp_path
    )
    assert absent.returncode == 0 and absent.stdout == "" and absent.stderr == ""
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "proofline").write_text('#!/bin/sh\necho "called $@"\nexit 7\n')
    (stub / "proofline").chmod(0o755)
    present = subprocess.run(
        [command],
        capture_output=True,
        text=True,
        env={**bare, "PATH": f"{stub}:/usr/bin:/bin"},
        input="{}",
        cwd=tmp_path,
    )
    assert present.returncode == 0 and present.stdout.strip() == f"called agent-hook {phase}"


def test_session_hook_says_the_cli_is_missing_only_where_it_matters(tmp_path):
    script = str(ROOT / "plugins/proofline/hooks/session.sh")
    bare = {**os.environ, "PATH": "/usr/bin:/bin"}
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    done = subprocess.run([script], capture_output=True, text=True, env=bare, cwd=tmp_path)
    output = json.loads(done.stdout)["hookSpecificOutput"]
    assert done.returncode == 0 and output["hookEventName"] == "SessionStart"
    assert "pipx install proofline-evidence" in output["additionalContext"]


def test_the_openai_bundle_has_no_hooks():
    manifest = _json(".codex-plugin/plugin.json")
    assert "hooks" not in manifest and "mcpServers" not in manifest
    assert not (ROOT / "hooks").exists()


def test_plugin_skill_copy_matches_the_shared_skill():
    shared = ROOT / "skills"
    bundled = ROOT / "plugins/proofline/skills"

    def files(base):
        return sorted(
            p.relative_to(base) for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store"
        )

    names = files(shared)
    assert names == files(bundled)
    for name in names:
        assert (shared / name).read_bytes() == (bundled / name).read_bytes(), name


def test_directory_plugin_holds_only_files_the_claude_directory_accepts():
    # Claude's directory takes hooks and scripts only from Verified organizations.
    base = ROOT / "plugins/adrlock"
    manifest = _json("plugins/adrlock/.claude-plugin/plugin.json")
    assert manifest["name"] == "adrlock"
    assert not {"hooks", "mcpServers"} & set(manifest)
    files = [p for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store"]
    for path in files:
        assert path.suffix in {".md", ".json", ".png"} or path.name == "LICENSE", path
        assert path.name != "hooks.json" and not path.read_bytes().startswith(b"#!"), path
    skills = sorted(p.parent.name for p in base.glob("skills/*/SKILL.md"))
    assert skills == ["check-changes", "setup"]
    # The directory refused a version that ran our CLI and installed a git hook.
    text = "".join(p.read_text(encoding="utf-8") for p in base.glob("skills/*/SKILL.md"))
    assert "hook install" not in text and "`proofline" not in text and "pip" not in text
