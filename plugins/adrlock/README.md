# ADRLock

Your team wrote down "we use PostgreSQL, not MongoDB". Months later a change adds `pymongo` anyway. ADRLock turns decisions like that into short rules inside your ADRs, and has Claude check changes against them.

## What you can ask

- "Set up ADRLock in this repository." The `setup` skill reads your existing ADRs, drafts at most three rules, and adds only the ones you accept.
- "Does this change break one of our decisions?" The `check-changes` skill compares the change with the rules and shows the decision, the file and the line.
- "Why do we use PostgreSQL?" It finds the approved decision and quotes where it is written.

## What you need

A repository with architecture decision records in Markdown, or decisions you want to write down. There is nothing else to install.

## Limits

- The plugin holds instructions only. Claude reads files and searches them; nothing runs in the background and nothing blocks a commit or a push. Claude checks a change when you ask or when the skill applies.
- Claude does the comparison, so it can miss something. Treat the result as a review comment, not as a guarantee.
- Rules cover what can be seen in files: a dependency, an import, a piece of text, or a file that must exist. Many decisions cannot be written this way.

## Data

The plugin has no server, needs no account and stores nothing of its own. Claude reads the ADRs and code it works with, like any other file in your project. The only files it changes are the ADRs you agree to change.

Licensed under Apache-2.0. Support: https://github.com/thangldw/proofline/issues. Privacy: https://github.com/thangldw/proofline/blob/main/PRIVACY.md
