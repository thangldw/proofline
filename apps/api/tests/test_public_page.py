from pathlib import Path

from proofline.decision_policy import load_decision_policy

ROOT = Path(__file__).resolve().parents[3]


def test_public_docs_are_current_trilingual_and_release_scoped():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    release_notes = (ROOT / "docs/releases/v2.11.1.md").read_text(encoding="utf-8")
    contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    evidence_packages = (ROOT / "docs/evidence-packages.md").read_text(encoding="utf-8")

    assert "binds decisions to immutable source versions and exact citation spans" in readme
    for language in ("English", "Tiếng Việt", "日本語"):
        assert language in readme
        assert language in release_notes
    assert "```mermaid" not in readme
    assert "v2.11.1" in release_notes
    assert "proofline mcp" in release_notes
    assert "read-only" in release_notes
    assert "Compatibility and evidence limits" in release_notes
    assert "make test" in contributing
    for target in (
        "docs/getting-started.md",
        "docs/architecture.md",
        "docs/evidence-packages.md",
        "docs/submission/openai-plugin.md",
    ):
        assert target in readme
    assert "PyPI distribution is `proofline-evidence`" in readme
    assert "CLI and Python package are `proofline`" in readme
    assert "integrity, not authenticity" in evidence_packages
    assert "proofline-decision-review-receipt-v1" in evidence_packages
    assert "proofline-signed-attestation-v1" in evidence_packages
    assert "trusted public key" in evidence_packages
    assert "transitive impact" in readme.lower()
    assert "single-user" in evidence_packages
    assert "v2.11.1" in readme


def test_default_decision_policy_is_committed():
    policy = load_decision_policy(ROOT / "proofline.toml")

    assert policy.fail_on == {"moved", "ambiguous", "changed", "deleted"}


