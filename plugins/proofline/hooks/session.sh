#!/bin/sh
# Proofline session hook. Never fails the session. Without the CLI it speaks only in a repository
# that already uses Proofline or keeps ADRs in a usual place.
if command -v proofline >/dev/null 2>&1; then
  proofline agent-hook session || true
  exit 0
fi
for directory in .proofline docs/adr docs/decisions doc/adr adr; do
  if [ -d "$directory" ]; then
    printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"Proofline: the plugin is installed but its command-line tool is not, so decisions are not enforced in this repository. Tell the user once that `pipx install proofline-evidence` turns it on; do not install it unasked."}}'
    exit 0
  fi
done
