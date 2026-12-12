import io
import json
import shutil
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from pathlib import Path

import pytest
from proofline import __version__
from proofline.cli import main


def repository_root() -> Path:
    return Path(__file__).resolve().parents[3]


def test_release_metadata_matches_current_prerelease(capsys):
    web = json.loads((repository_root() / "apps/web/package.json").read_text(encoding="utf-8"))
    tag = f"v{web['version']}"

    completed = subprocess.run(
        [sys.executable, "scripts/release_check.py", "--tag", tag],
        cwd=repository_root(),
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == {"status": "ready", "tag": tag}

    with pytest.raises(SystemExit, match="0"):
        main(["--version"])
    assert capsys.readouterr().out.strip() == f"proofline {__version__}"


def test_release_check_rejects_a_tag_that_does_not_match_metadata():
    completed = subprocess.run(
        [sys.executable, "scripts/release_check.py", "--tag", "v9.9.9"],
        cwd=repository_root(),
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 1
    assert "release check failed" in completed.stderr


def test_release_check_rejects_stale_desktop_cargo_lock(tmp_path):
    root = repository_root()
    candidate = tmp_path / "candidate"
    required = (
        "pyproject.toml",
        "package-lock.json",
        "CHANGELOG.md",
        ".codex-plugin/plugin.json",
        "plugins/proofline/.claude-plugin/plugin.json",
        ".kimi-plugin/plugin.json",
        ".claude-plugin/marketplace.json",
        "apps/api/proofline/__init__.py",
        "apps/web/package.json",
        "apps/desktop/package.json",
        "apps/desktop/src-tauri/tauri.conf.json",
        "apps/desktop/src-tauri/Cargo.toml",
        "apps/desktop/src-tauri/Cargo.lock",
        "docs/releases/v2.11.1.md",
        "scripts/release_check.py",
    )
    for relative in required:
        target = candidate / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, target)

    cargo_lock = candidate / "apps/desktop/src-tauri/Cargo.lock"
    cargo_lock.write_text(
        cargo_lock.read_text(encoding="utf-8").replace(
            'name = "proofline-desktop"\nversion = "2.11.1"',
            'name = "proofline-desktop"\nversion = "2.0.1"',
            1,
        ),
        encoding="utf-8",
    )

    completed = subprocess.run(
        [sys.executable, "scripts/release_check.py", "--tag", "v2.11.1"],
        cwd=candidate,
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 1
    assert "Cargo.lock proofline-desktop is '2.0.1'; expected '2.11.1'" in completed.stderr


@pytest.mark.parametrize(
    "message",
    [
        "release: local build [skip ci]",
        "release: local build [CI SKIP]",
        "release: local build [no ci]",
        "release: local build [skip actions]",
        "release: local build [actions skip]",
        "release: local build\n\nskip-checks: true",
    ],
)
def test_ci_skip_check_accepts_github_instructions(message):
    completed = subprocess.run(
        [sys.executable, "scripts/check_ci_skip.py", "--message", message],
        cwd=repository_root(),
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_ci_skip_check_rejects_an_ordinary_commit_message():
    completed = subprocess.run(
        [sys.executable, "scripts/check_ci_skip.py", "--message", "release: local build"],
        cwd=repository_root(),
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 1
    assert "must contain a GitHub CI skip instruction" in completed.stderr


def test_ci_workflow_runs_release_critical_commands():
    root = repository_root()
    workflow = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    makefile = (root / "Makefile").read_text(encoding="utf-8")

    for command in (
        "npm ci",
        "npx playwright install --with-deps chromium",
        "make test",
        "make check",
        "make audit",
        "npm audit --omit=dev --audit-level=high",
        "npm run test:e2e",
        "verify_release_artifacts.py",
        "proofline verify-package",
        "proofline verify-review-receipt",
        "proofline verify-attestation",
        "proofline check-decisions --format sarif",
        "proofline check-impacts --format sarif",
    ):
        assert command in workflow
    assert "verify-package-conformance:" in makefile
    assert "pip-audit --local --skip-editable" in makefile
    assert "spec/signed-attestation/v1/test-vectors/valid-ed25519.json" in makefile
    assert workflow.index("npx playwright install --with-deps chromium") < workflow.index(
        "npm run test:e2e"
    )


def test_release_toolchain_pins_non_vulnerable_pip_floor():
    project = tomllib.loads((repository_root() / "pyproject.toml").read_text(encoding="utf-8"))

    assert "pip>=26.2,<27" in project["project"]["optional-dependencies"]["dev"]


def test_release_toolchain_pins_non_vulnerable_setuptools_floor():
    project = tomllib.loads((repository_root() / "pyproject.toml").read_text(encoding="utf-8"))

    assert "setuptools>=83,<85" in project["project"]["optional-dependencies"]["dev"]


def test_pypi_distribution_uses_available_name_without_renaming_runtime():
    project = tomllib.loads((repository_root() / "pyproject.toml").read_text(encoding="utf-8"))

    assert project["project"]["name"] == "proofline-evidence"
    assert project["project"]["scripts"]["proofline"] == "proofline.runtime:main"


def test_release_entrypoints_require_full_gates_and_both_python_artifacts():
    root = repository_root()
    local = (root / "scripts/release_local.sh").read_text(encoding="utf-8")
    windows = (root / "scripts/release_windows.ps1").read_text(encoding="utf-8")

    for script in (local, windows):
        for command in (
            "test:e2e",
            "verify_release_artifacts.py",
            "qualify_python_artifact.py",
            "publish_pypi.py",
        ):
            assert command in script
        assert ".whl" in script
        assert ".tar.gz" in script
        assert script.index("publish_pypi.py") < script.index("git tag")
    assert "make audit" in local
    assert "verify-package-conformance" in local
    assert "pip_audit" in windows
    assert "verify_attestation_vector.py" in windows
    assert 'if ($Tag -like "v0.*" -or $Tag.Contains("-"))' in windows
    assert "gh release create @ReleaseArgs" in windows
    assert "select_release_assets.py" in local
    assert "select_release_assets.py" in windows


def test_release_asset_selection_excludes_unsigned_desktop_packages(tmp_path):
    names = (
        "proofline_evidence-2.11.1-py3-none-any.whl",
        "proofline_evidence-2.11.1.tar.gz",
        "proofline-web-v2.11.1.tar.gz",
        "proofline-platform-v2.11.1-darwin-arm64.json",
        "proofline-desktop-v2.11.1-macos-arm64.dmg",
        "proofline-desktop-v2.11.1-macos-arm64.json",
    )
    for name in names:
        (tmp_path / name).write_bytes(b"artifact")

    completed = subprocess.run(
        [
            sys.executable,
            "scripts/select_release_assets.py",
            "--dist-dir",
            str(tmp_path),
            "--tag",
            "v2.11.1",
            "--web-format",
            "tar.gz",
            "--platform-slug",
            "darwin-arm64",
        ],
        cwd=repository_root(),
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.splitlines() == [
        str(tmp_path / "proofline_evidence-2.11.1-py3-none-any.whl"),
        str(tmp_path / "proofline_evidence-2.11.1.tar.gz"),
        str(tmp_path / "proofline-web-v2.11.1.tar.gz"),
        str(tmp_path / "proofline-platform-v2.11.1-darwin-arm64.json"),
    ]


def test_trusted_publisher_workflow_separates_build_publish_and_public_verification():
    workflow = (repository_root() / ".github/workflows/publish-pypi.yml").read_text(
        encoding="utf-8"
    )

    assert "workflow_dispatch:" in workflow
    assert "environment:" in workflow
    assert "name: pypi" in workflow
    assert "id-token: write" in workflow
    assert "pypa/gh-action-pypi-publish@" in workflow
    assert "proofline_evidence-2.11.1-py3-none-any.whl" in workflow
    assert "proofline_evidence-2.11.1.tar.gz" in workflow
    assert "--verify-only" in workflow
    assert "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9" in workflow
    assert "actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333" in workflow
    assert workflow.index("actions/upload-artifact@") < workflow.index(
        "pypa/gh-action-pypi-publish@"
    )


def test_desktop_artifact_workflow_is_manual_gated_and_never_publishes():
    workflow = (repository_root() / ".github/workflows/desktop-artifacts.yml").read_text(
        encoding="utf-8"
    )

    for contract in (
        "workflow_dispatch:",
        "source_ref:",
        "release_grade:",
        "ref: ${{ inputs.source_ref }}",
        "platform: macos",
        "platform: windows",
        "scripts/desktop_release_gate.py",
        "scripts/desktop_release_receipt.py",
        "scripts/windows_desktop_receipt.py",
        '"--signed-executable"',
        "codesign --verify --deep --strict",
        "xcrun stapler validate",
        "Get-AuthenticodeSignature",
        "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9",
        "if-no-files-found: error",
    ):
        assert contract in workflow
    for publishing_contract in (
        "gh release create",
        "softprops/action-gh-release",
        "releaseId:",
        "tagName:",
        "contents: write",
    ):
        assert publishing_contract not in workflow
    assert workflow.index("scripts/desktop_release_gate.py") < workflow.index(
        "npm run build --workspace @proofline/desktop"
    )


def test_release_check_covers_public_plugin_version_surfaces():
    root = repository_root()
    release_check = (root / "scripts/release_check.py").read_text(encoding="utf-8")

    for manifest in (
        ".codex-plugin/plugin.json",
        "plugins/proofline/.claude-plugin/plugin.json",
        ".kimi-plugin/plugin.json",
    ):
        assert manifest in release_check


def test_source_distribution_excludes_local_build_and_test_state():
    root = repository_root()
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    excluded = set(pyproject["tool"]["hatch"]["build"]["targets"]["sdist"]["exclude"])

    assert {
        "/.hypothesis",
        "/.pytest_cache",
        "/.ruff_cache",
        "/.venv",
        "/.worktrees",
        "/apps/web/dist",
        "**/__pycache__",
        "**/node_modules",
        "**/*.db",
        "**/*.pyc",
        "**/*.tsbuildinfo",
    } <= excluded


def test_python_release_archives_use_fail_closed_content_selection():
    root = repository_root()
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    targets = pyproject["tool"]["hatch"]["build"]["targets"]

    assert set(targets["sdist"]["include"]) == {
        "/LICENSE",
        "/README.md",
        "/pyproject.toml",
        "/apps/api/proofline",
        "/spec",
    }
    for target in (targets["wheel"], targets["sdist"]):
        assert {"**/*.key", "**/*.db", "**/*.pyc"} <= set(target["exclude"])
    assert "**/*.pem" in targets["wheel"]["exclude"]


@pytest.mark.parametrize("archive_kind", ["wheel", "sdist"])
def test_release_artifact_verifier_rejects_private_key_bytes(tmp_path, archive_kind):
    marker = b"-----BEGIN PRIVATE KEY-----\nPRIVATE RELEASE MARKER\n"
    if archive_kind == "wheel":
        archive = tmp_path / "proofline_evidence-2.0.0-py3-none-any.whl"
        with zipfile.ZipFile(archive, "w") as handle:
            handle.writestr("proofline/local-key.bin", marker)
    else:
        archive = tmp_path / "proofline_evidence-2.0.0.tar.gz"
        with tarfile.open(archive, "w:gz") as handle:
            info = tarfile.TarInfo("proofline_evidence-2.0.0/local-key.bin")
            info.size = len(marker)
            handle.addfile(info, io.BytesIO(marker))

    completed = subprocess.run(
        [sys.executable, "scripts/verify_release_artifacts.py", str(archive)],
        cwd=repository_root(),
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 1
    assert completed.stderr.strip() == (
        "release artifact verification failed: private_key_material"
    )
    assert "PRIVATE RELEASE MARKER" not in completed.stderr


def test_locked_nanoid_is_at_or_above_patched_version():
    # postcss now requires a patched nanoid itself, so no override pins it below that range.
    root = repository_root()
    package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((root / "package-lock.json").read_text(encoding="utf-8"))

    assert "nanoid" not in package.get("overrides", {})
    version = lock["packages"]["node_modules/nanoid"]["version"]
    assert tuple(int(part) for part in version.split(".")) >= (3, 3, 18)
