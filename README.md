# Proofline

Local-first engineering decision memory. Proofline binds decisions to immutable source versions and exact
citation spans. When a cited requirement changes, deterministic checks mark the affected evidence for
review without rewriting the historical decision.

**Latest release:** [v2.11.1](https://github.com/thangldw/proofline/releases/tag/v2.11.1)
([release notes](docs/releases/v2.11.1.md)). `main` may contain later changes (see
[CHANGELOG.md](CHANGELOG.md)); they do not replace the published artifact or its recorded verification.

## Install

The PyPI distribution is `proofline-evidence`; the installed CLI and Python package are `proofline`
(Python 3.11+).

```bash
pip install proofline-evidence
```

## Use it in Claude Code

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
```

The plugin (`plugins/proofline/`) carries the decision skill and two hooks that make approved decisions
binding for the agent: before an edit it shows the decisions attached to that file, and after an edit it
blocks results that violate an `Enforce:` rule or suggests drafting a decision for a new dependency. The
hooks stay silent unless the `proofline` CLI is installed and the project has a
`.proofline/proofline.db`. See [MCP and agents](docs/mcp.md).

## Five-minute demo

```bash
git clone https://github.com/thangldw/proofline
cd proofline
uv sync --extra dev
uv run proofline demo stale-decision
```

The demo creates a disposable workspace, changes a cited requirement, reports the citation as stale,
moves the current review state to review-required, and verifies the exported evidence package from its
root hash.

## What it does

- Deterministic local ingest into SQLite/FTS with immutable source versions and exact spans.
- Historical decision status kept separate from the current evidence-review state.
- Cycle-safe transitive impact over explicit `based_on` and `implements` relations.
- Portable Decision Evidence Packages, decision-review receipts and optional Ed25519 attestations,
  including content-free release attestations (`proofline attest-release`).
- `Enforce:` rules, Semgrep export (`proofline export-rules`), ADR import (`proofline import-adr`),
  candidate decisions for new dependencies (`proofline propose`) and a git pre-commit hook
  (`proofline hook install`).
- `proofline report`: a shareable HTML or Markdown health report with a status line, stale citations,
  reviews due, possible conflicts and a trend.
- An optional pull-request gate (`action.yml`) that fails a PR when cited evidence changed; see
  [docs/pr-gate.md](docs/pr-gate.md).
- Local CLI, API, web UI and desktop shell. Integrity-critical verification needs no AI provider.

A valid package root proves integrity, not authenticity. A valid Ed25519 signature proves control of the
private key matching the verifier's trusted public key; it does not prove legal identity, trusted time,
authorization or revocation status.

## Scope and limits

Current scope is one local user. Hosted sync, shared workspaces, OAuth, organization identity, trusted
timestamps, key revocation and remote MCP are not implemented. Published scale figures are synthetic
regression evidence, not team or hosted-production benchmarks.

## Development

```bash
make setup     # .venv with the dev extras, plus npm install
make dev-api   # API server   (run with dev-web in a second terminal)
make dev-web   # web UI
make test      # pytest with coverage, then the web tests
make check     # ruff, ruff format --check, mypy
```

Layout: `apps/api/proofline` is the Python package and CLI, `apps/web` the web UI, `apps/desktop` the
Tauri desktop shell, `plugins/` and `skills/` the agent plugin, `spec/` the formats and `evals/` the
evaluation suites.

## Documentation

[Documentation hub](docs/README.md) · [Getting started](docs/getting-started.md) ·
[CLI reference](docs/cli-reference.md) · [Architecture](docs/architecture.md) ·
[Decision lifecycle](docs/decision-lifecycle.md) · [Evidence packages](docs/evidence-packages.md) ·
[Operations](docs/operations.md) · [Release process](docs/release-process.md)

Proofline is also packaged as an OpenAI skills plugin; the
[submission record](docs/submission/openai-plugin.md) separates repository facts from dated external
observations. This project does not claim a hosted connector.

[Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Support](SUPPORT.md) · [Terms](TERMS.md) ·
[Contributing](CONTRIBUTING.md)

## License

[Apache License 2.0](LICENSE). See [NOTICE](NOTICE).
