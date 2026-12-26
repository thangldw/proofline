# Proofline for Claude Code

Evidence-first decision memory for coding agents. Approved decisions are shown before an edit, and an edit that breaks one of their `Enforce:` rules is refused or reported. A new dependency or infrastructure file with no decision behind it gets a draft-ADR suggestion.

## What it does and what data it sends

- Three hooks run `proofline agent-hook session|pre|post` on your machine: when a session starts, and around `Edit`, `Write`, `MultiEdit` and Codex `apply_patch`. Edits are checked only when the project has a `.proofline/proofline.db` and the `proofline` CLI is installed. The session hook updates that database, and may suggest setup or installing the CLI in a repository that keeps ADRs.
- Nothing is sent over the network. Proofline is local-first and the hooks read only your project's local decision database and the file being edited.
- The `setup` skill turns existing ADRs into rules, and adds only those you accept.
- The `manage-evidence-decisions` skill verifies evidence packages and explains citations with no AI provider.

## Install

Install the CLI in a terminal:

```bash
pipx install proofline-evidence
```

Then add the plugin in Claude Code:

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
```

Then run `/proofline:setup` in your repository.

Documentation: https://github.com/thangldw/proofline/blob/main/docs/mcp.md. Licensed under Apache-2.0.
