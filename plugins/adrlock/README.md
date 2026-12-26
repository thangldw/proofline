# ADRLock

Your team wrote down "we use PostgreSQL, not MongoDB". Months later a change adds `pymongo` anyway. ADRLock turns decisions like that into rules, and checks changes against them.

## What you can ask

- "Set up ADRLock in this repository." The `setup` skill reads your existing ADRs, drafts at most three rules, and adds only the ones you accept. It can also add a git check that stops a push when a rule is broken.
- "Does this change break one of our decisions?" The `check-changes` skill runs the check and shows the decision, the file and the line.
- "Why do we use PostgreSQL?" It finds the approved decision and quotes where it is written.

## What you need

- Claude Code or Cowork, with a git repository on your computer.
- Python 3.11 or later and the open-source `proofline` command-line tool, version 2.14.0 or later, by the same author. This plugin does not contain it. Installation steps: https://github.com/thangldw/proofline#readme

## Limits

- The plugin holds instructions only: no hooks, scripts or servers. Claude checks a change when you ask or when the skill applies. Only the optional git check stops a push without being asked, and `git push --no-verify` skips it.
- Rules cover what a tool can see: a dependency, a Python import, a piece of text, or a file that must exist. Many decisions cannot be written this way.
- It shows that a rule was followed, not that the decision was right.

## Data

The command-line tool runs on your computer and keeps its database in `.proofline/` inside the repository. The checks need no account and no AI provider, and send nothing over the network. Claude reads the ADRs and results it works with, like any other file in your project.

Licensed under Apache-2.0. Support: https://github.com/thangldw/proofline/issues. Privacy: https://github.com/thangldw/proofline/blob/main/PRIVACY.md
