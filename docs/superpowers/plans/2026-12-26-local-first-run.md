# Local first run Implementation Plan

> Execution: native, in one session (the user asked to plan and then code without a stop).

**Goal:** One command in chat takes a repository with ADRs from "just installed" to a rule that visibly blocks an agent.

**Architecture:** Standard ADRs are extracted in place by the existing deterministic ingest. A `setup` command reports what the repository holds, `try-rule` dry-runs a rule, and a plugin skill drives both. Hooks gain a session-start phase and `apply_patch` support.

**Spec:** `docs/superpowers/specs/2026-12-26-local-first-run-design.md`

## Global Constraints

- Python 3.11+, no new dependency, no network, no AI call from Proofline.
- Hooks never fail a session. `try-rule` never writes to the repository.
- Existing `Decision:` files keep their exact spans and cardinality.
- Public docs stay trilingual (English, Tiếng Việt, 日本語).

## Review Focus

- An ADR marked rejected, proposed or superseded must not enforce anything.
- A `#` comment inside a fenced code block must not end the Decision section.
- Editing an ADR to add or drop a rule must not leave the old rule blocking.
- A patch that touches several files must check every one of them.
- `setup` in a repository with no ADR, or without Git, must still give a usable answer.

## Tasks

1. **ADR extraction.** Create `apps/api/proofline/adr_sections.py`: `find_adr_decision(content: str) -> AdrDecision | None` (title, statement, rationale, status, start_offset, end_offset). Use it in `ingestion.extract_memories`. Test: `test_adr_sections.py`.
2. **Dry run.** Create `apps/api/proofline/rule_trial.py`: `try_rule(root: Path, text: str, line: str | None, path: str | None) -> RuleTrial`; CLI `try-rule`. Test: `test_rule_trial.py`.
3. **Setup.** Create `apps/api/proofline/workspace_setup.py`: `find_adr_files(root) -> list[Path]`, `setup_workspace(session, root) -> dict`; CLI `setup`. Test: `test_workspace_setup.py`.
4. **Hooks.** `agent_hook.py`: `target_paths(event, root) -> list[str]`, `apply_patch` parsing from a recorded Codex payload, `session_start(root) -> dict | None`. Test: `test_agent_hook.py`.
5. **Plugin.** `session.sh`, `hooks.json`, `setup` skill, OpenAI bundle without hooks. Test: `test_claude_plugin.py`.
6. **Docs and end-to-end.** README, CLI reference, MCP page, changelog; real Claude Code and Codex sessions; three open source repositories with ADRs.
