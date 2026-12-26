# CLI reference

## English

Run `proofline COMMAND --help` for the exact option schema. Commands return zero on success and non-zero on invalid input, failed verification, policy failure, or runtime error. Verification commands do not mutate their inputs.

| Group | Commands | Contract |
|---|---|---|
| Local app | `serve`, `launch`, `seed` | Run local API/UI or index the bundled example. `serve` accepts host, port, data directory, lifecycle files, web directory, and API-only mode. |
| Evaluation | `eval`, `eval-grounded`, `eval-extraction`, `eval-real-model-preflight`, `eval-real-model`, `benchmark` | Run versioned evaluation or benchmark plans; real-model commands require explicit provider configuration. |
| Indexing | `embed` | Incrementally embed current source chunks using configured providers. |
| Portable snapshot | `export`, `verify-export`, `import` | Export, verify, restore, or explicitly merge portable JSON state. |
| Evidence package | `export-package`, `verify-package`, `explain`, `diff` | Export or independently verify a DEP; explain content-free provenance; verify both packages before diffing. |
| Review receipt | `export-review-receipt`, `verify-review-receipt` | Bind a persisted review to a verified DEP and verify the receipt offline. |
| Attestation | `generate-attestation-key`, `attest`, `verify-attestation` | Generate a local Ed25519 keypair, sign exact verified subjects, or verify against a trusted public key and an optional `--revocations` list. |
| Recovery | `backup`, `verify-backup`, `restore-backup`, `verify-integrity` | Create/verify SQLite backup, atomically restore with rollback output, or check live provenance. |
| Decision lookup | `blame` | `proofline blame docs/adr.md:42` lists approved decisions anchored at that file or line, with anchor state and current line span. |
| Decision lookup | `why` | `proofline why "why SQLite?"` returns matching approved decisions with citation and a warning when the citation is stale. Deterministic term matching; no generated prose. |
| Decision trend | `snapshot-health`, `health-trend` | `snapshot-health` records counts only (approved, stale, moved, changed, ambiguous, deleted; never text) per workspace; run it on a schedule. `health-trend` prints the series as text bars, JSON or a Markdown table. |
| Set up a repository | `init` | One step for a new repository: creates or migrates the database (by default `<repo>/.proofline/proofline.db`, where the agent hooks look; `PROOFLINE_HOME` or `PROOFLINE_DATABASE_URL` override it), adds that folder to `.gitignore`, writes a default `proofline.toml` and installs the pre-commit hook. Prints one JSON line with the action for each step. An existing policy file is kept and a hook Proofline did not write is skipped unless `--force`; `--no-hook` and `--with-decisions` as for `hook install`. A server database URL is never printed. |
| Set up decisions | `setup` | `setup [--repo DIR] [--git-hook] [--format json]` runs `init` without the git hook, indexes Markdown ADRs in place (directories named `adr`, `adrs`, `decisions`, `architecture-decisions`, or the one in `.adr-dir`) and lists decisions, their rules, skipped files and additions no decision mentions. It never edits an ADR and is safe to run again. |
| Dry-run a rule | `try-rule` | `try-rule 'forbid dependency pymongo' --line '"pymongo",'` reports whether the rule is valid, where current code breaks it and whether the line would be blocked. Writes nothing; exits 1 for an invalid rule. |
| Workspace check | `doctor` | Read-only overview: migrations current, integrity verified, optional policy file valid (`--policy`), reviews open longer than the policy allows, age of the last snapshot. Exit 1 only on a failed check; warnings do not fail. |
| Decision import | `import-adr` | `import-adr adr/ --output-dir imported/` converts Nygard/MADR-style Markdown ADRs (title, status, Decision and Context/Rationale sections) into `Decision:`/`Rationale:`/`Status:` files, then run `proofline sync imported/`. Files with no decision section are listed as skipped; status words map to accepted, candidate, rejected or obsolete, and unknown ones become candidate. Never writes to the database; refuses to overwrite without `--force`. |
| Decision export | `export-adr` | `export-adr --output-dir adr/` writes one numbered Markdown ADR per approved decision (status, source line span, rationale, quoted evidence, citation health). Refuses to overwrite without `--force`. |
| Report | `report` | `report --output health.html` writes a self-contained page (no external resources, light and dark) with the stale-percent trend, stale citations, reviews due within 30 days and possible conflicts; `--format markdown` prints the same as Markdown. `--no-titles` withholds decision titles and source names. Read-only. |
| Shell | `completion` | `completion bash|zsh|fish` prints a completion script generated from the live command tree, so it never drifts: `eval "$(proofline completion bash)"`, or save it to your shell's completion directory. |
| Graph | `graph` | `graph` prints the approved-decision relation graph as Mermaid (`--format dot` for Graphviz). Stale decisions are coloured, possible conflicts are dashed edges (`--no-conflicts` to omit), unlinked decisions are skipped unless `--include-isolated`, and `--no-titles` labels nodes with short ids. Labels are escaped. |
| Policy schema | `policy-schema` | Prints the JSON Schema for `proofline.toml`, generated from the loader's own constants; a copy is committed at `spec/decision-policy/v1/schema.json` for editor completion and validation. |
| Notification | `notify` | `notify --webhook URL` POSTs a content-free JSON alert (decision ids, states, review dates and counts; never titles or text) for reviews overdue or due within `--warn-within` days (default 7). `--style slack` sends `{"text": ...}`. Sends nothing when nothing is due unless `--always`. https only, or http to a loopback host; no redirects are followed, 10 s timeout, exit 2 on delivery failure. Run it from the weekly routine or cron. |
| Watch | `watch` | `watch docs/ --interval 2` polls the folder's indexable documents (path, mtime, size) and runs the same sync as `sync` only when something changed, then prints `STALE (reason): title at file:lines` for decisions that just became stale and `recovered` for ones that stopped being stale. Ctrl-C stops it. Local and read-only toward your documents; it writes to the Proofline database exactly as `sync` does. |
| Enforcement | `check-enforcement` | Checks the declarative `Enforce:` lines of approved decisions against files under `--root` (default `.`) and exits 1 on a violation. Rules: `Enforce: forbid dependency NAME [in <glob>]` (no `pyproject.toml`, `requirements*.txt`, `package.json`, `Cargo.toml` or `go.mod` may declare it; lock files, `setup.py` and version overrides are not read), `Enforce: forbid import MODULE [in <glob>]` (no Python file may import the module or anything inside it; dynamic imports are not seen), both by whole name and from 2.14.0, `Enforce: forbid "text" in <glob>` (no matching line may contain the literal text), `Enforce: require "text" in <glob>` (at least one match), `Enforce: require file <glob>`. Quoted patterns are literal and case-sensitive, never regular expressions or commands; globs must be relative with no `..`. Rule lines are part of the cited text, so changing a rule is a reviewed edit followed by `rebind`. Skips `.git`, `node_modules`, `.venv`, symlinks and files over 1 MB. JSON output carries ids, rule number, problem and `path:line`, never the rule text. |
| Time travel | `asof` | `asof 2026-03-01 ["why sqlite"]` lists the approved decisions that were in force at the end of that UTC day (or at an ISO datetime) with their citation health against the source version then in force. History comes from immutable source versions, their timestamps, `source.version_restored` events and audited `decision.updated` status changes; a status changed without an audit event (direct database edits) is not visible, and restores made before this release left no event. `--format json`, `--no-titles`. Read-only. |
| Change context | `code-context` | `code-context --base origin/main` (or `--diff-file d.diff`, `-` for stdin) lists the approved decisions a change touches: `code_ref` (a `proofline-decision:` marker within `--radius` lines, default 10, of a changed line), `document_edit` (a changed line overlaps a decision's cited span, with its anchor state) and `enforce_rule` (an `Enforce:` glob matches a changed file; `violated` when the rule currently fails). Markdown or `--format json`; ids only unless `--include-titles`. Informational; `--fail-on-attention` exits 1 when a touched decision is stale or a rule is violated. Needs `git` only for `--base`. |
| Ledger | `ledger append`, `ledger verify`, `ledger compare` | A hash-chained, content-free health history kept in the repository (`.proofline/ledger.jsonl`, one JSON line per entry: time, approved count, stale count by reason, stale decision ids; never titles or text). `append` adds the current state, `verify` fails on any edited, deleted or reordered line, and `compare --base origin/main` compares the current state with the last entry of the ledger as committed at that ref, listing newly stale and recovered decisions. Gives CI the history its discarded workspace cannot: commit the ledger on a schedule, compare on every pull request. The chain detects accidental or casual edits; it is not a signature, so anyone who can rewrite the whole file can rebuild it. |
| Agent hook | `agent-hook session`, `agent-hook pre`, `agent-hook post` | Claude Code and Codex hook handlers (JSON on stdin, JSON on stdout). `session` re-reads ADRs and changed indexed files. `pre` adds the approved decisions attached to the file about to be edited to the agent's context; `post` blocks with the rule text when the edit violates an `Enforce:` rule. Silent without a `.proofline/proofline.db` or on any error. See [MCP and agents](mcp.md). |
| Undocumented decisions | `find-undocumented` | `find-undocumented --base origin/main` (or `--diff-file`) lists dependencies a diff adds to `requirements*.txt`, `pyproject.toml`, `package.json`, `Cargo.toml` or `go.mod`, and new Docker, Compose, Terraform, Helm or Serverless files, that no approved decision mentions (whole-word match on title, statement and rationale; `_` and `-` are equivalent). Suggestions to write an ADR, not verdicts; `--ignore NAME` (repeatable) silences a name and `--fail-on-undocumented` exits 1. Heuristic: a manifest line that merely looks like a dependency can be a false positive. |
| Draft a decision | `propose` | `propose --base origin/main` or `propose --kind dependency --name httpx --path requirements.txt` writes a draft ADR per addition no approved decision mentions to `.proofline/proposals/` (`--output-dir`). The draft is always `Status: candidate`, carries a TODO rationale (or `--reason`), and shows a suggested `Enforce:` rule that is not active. Names and paths are filtered to safe characters, files are never overwritten, and the database is never touched. A person must review and accept it. |
| Release attestation | `attest-release`, `verify-release-attestation` | `attest-release --private-key KEY --output release.json [--tag v1.0.0] [--ledger .proofline/ledger.jsonl] [--require-compliant]` signs (Ed25519, same keys as `attest`) a content-free statement for the checked-out commit: stale-citation count, `Enforce:` finding count, a digest of the approved decisions, the ledger head hash, whether tracked files were modified, and `compliant` (no stale citations, no findings, clean tree). It signs the truth, so a failing state is recorded as `compliant: false`; `--require-compliant` refuses to sign one, and a dirty tree needs `--allow-dirty`. `verify-release-attestation FILE --public-key PUB [--commit SHA] [--revocations FILE] [--require-compliant]` checks signature, key and commit, never trusting a key from the file itself. A signature proves who signed which counts at which commit, not that the checks were sufficient. |
| Export rules | `export-rules` | `export-rules [--output semgrep.yml]` turns the `Enforce: forbid "text"` rules of approved decisions into Semgrep rules (generic language, literal match with every punctuation character escaped, `paths.include` from the rule glob, decision id in the metadata and message) so a team that already runs Semgrep enforces decisions at scale. `forbid dependency`, `forbid import`, `require` and `require file` rules cannot be expressed as Semgrep matches and invalid rules are skipped; each skip is listed on stderr, so the export is never silently partial. Proofline stays the source of truth: regenerate after decisions change. Verified against a real Semgrep. |
| Blast radius | `what-if` | `what-if <id or 4+ char prefix> --root .` previews retiring a decision without changing anything: decisions that depend on it through `based_on` or `implements` (transitively, with depth), its other relations (`contradicts`, `supersedes`, ...), `proofline-decision:` markers under `--root`, and its `Enforce:` rules with the number of files each covers, which would stop being checked. `--format json`, `--no-titles`. Read-only and informational. |
| Decision debt | `debt` | `debt --root . --since 90 --depth 2` ranks directories by commits touching them in the last N days (from `git log`) and shows, for each, the `proofline-decision:` markers and `Enforce:` rules that cover it; a directory that keeps changing with neither is flagged `no decision`. `--only-gaps`, `--format json`. A heuristic for where an ADR would pay off, not a quality score: a directory can be well governed by documents that nothing in the code points to. Files deleted since are ignored. |
| Git hook | `hook install`, `hook uninstall` | `hook install` writes a pre-commit hook (honours `core.hooksPath` and worktrees) that runs `check-code-refs` on staged files; `--with-decisions` also runs `sync` and `check-decisions` on the working tree. `--stage pre-push` writes a pre-push hook instead that runs `gate --refresh` before every push (`hook uninstall --stage pre-push` removes it); it is refused when `core.hooksPath` points outside the repository. A hook skips quietly when `proofline` is not on `PATH`. A hook Proofline did not write is never replaced or removed without `--force`; to keep your own hook, add `proofline gate --refresh \|\| exit 1` to it. |
| Local gate | `gate` | Runs `check-decisions`, `check-enforcement` and `find-undocumented` in one read-only pass and prints all three results. The diff base is `--base`, else the branch upstream, else `origin/HEAD`; with none, the undocumented check is skipped. The policy is `--policy`, else `<root>/proofline.toml` when present. Exit 0 when nothing blocks, 1 on blocking stale citations or `Enforce:` findings (undocumented additions only warn unless `--fail-on-undocumented`), 2 when a check cannot run. `--format json` reports per-check status and counts; enforcement findings carry no rule text. `--refresh` first re-reads ADRs and changed indexed files into the local database; without it the gate only reads. A decision reworded in its own document, still approved under the same title, is reported but does not block. |
| Code links | `check-code-refs` | Scans files for `proofline-decision: <id or 8+ char prefix>` and exits 1 for references that are missing, ambiguous, unapproved or stale. Skips `.git`, `node_modules`, `.venv`. |
| Conflict candidates | `find-conflicts` | Lists approved decision pairs with overlapping title words but different statements and no relation. Candidates for a person to judge, not verdicts. |
| Decision repair | `rebind` | `rebind` lists pending reviews; `rebind <id>` shows a diff of cited vs current text; `rebind <id> --apply --reason "..."` re-anchors the decision. Ambiguous or candidate-less reviews are refused. |
| Decision review dates | `check-expiry` | Exit 1 when an approved decision has a `Review by: YYYY-MM-DD` line in its cited text that is in the past (`--as-of`, `--warn-within DAYS`, `--format json`). `Review every: N days/weeks/months/years` repeats from the date the cited version was recorded, so re-anchoring with `rebind` restarts the cycle. Changing the date is a reviewed edit: the citation changes, then `rebind` accepts it. |
| Decision links | `suggest-links` | `suggest-links <id>` lists approved decisions with overlapping title and statement words that have no relation yet, with the relation kinds to consider. Suggestions only; nothing is created. |
| Decision health | `check-decisions`, `refresh-reviews`, `check-impacts` | Run read-only stale/impact CI checks or persist the current review ledger. |

`check-decisions --explain` prints, for each finding, why it fires, whether it blocks under the policy, and the command that fixes it. Directory overrides in `proofline.toml` set a different blocking list per path, for example `overrides = [{path = "notes", fail_on = []}, {path = "docs/adr", fail_on = ["moved", "changed"]}]` under `[decision_health]`; the longest matching directory wins and an override changes the policy hash.

| Headless sync | `sync` | Index a document folder without a server, under a stable `--uri-root`, so CI can reuse a committed snapshot. See [PR gate](pr-gate.md). |
| Local MCP | `mcp` | Serve read-only decision checks to a local MCP client over stdio; titles and evidence excerpts are withheld unless `--include-titles` / `--include-excerpts`. See [MCP](mcp.md). |
| Demo | `demo stale-decision` | Run the self-contained stale-citation story; output directory reuse requires `--force`. |

Common verification examples:

```bash
proofline verify-package evidence.json
proofline verify-review-receipt decision-review.json
proofline verify-attestation envelope.json --public-key trusted.pem --package evidence.json
proofline check-decisions --policy proofline.toml --format sarif
proofline check-impacts --format sarif
```

`check-decisions --format json` emits only identifiers, hashes, spans, anchor state, and
counts. A policy-blocking finding still writes the JSON document and exits with status 1:

```json
{"blocking_count":1,"finding_count":1,"findings":[{"candidate_end_line":null,"candidate_end_offset":null,"candidate_start_line":null,"candidate_start_offset":null,"cited_content_sha256":"<sha256>","cited_source_version_id":"<version-id>","current_content_sha256":"<sha256>","current_source_version_id":"<version-id>","decision_id":"<decision-id>","end_line":48,"end_offset":512,"evidence_id":"<evidence-id>","quote_sha256":"<sha256>","reason":"changed","source_id":"<source-id>","start_line":42,"start_offset":384}],"policy_sha256":"<sha256>","valid":false}
```

Decision titles, source titles, source URIs, and source text are excluded from this JSON contract.

`verify-package`, `verify-review-receipt`, `verify-attestation`, `verify-backup`, and `verify-integrity` fail closed. Safe errors identify the failed contract without returning confidential source text.

## Tiếng Việt

Chạy `proofline COMMAND --help` để xem option schema chính xác. Command trả zero khi thành công và non-zero khi input sai, verification fail, policy fail hoặc runtime error. Verification command không mutate input.

| Nhóm | Command | Contract |
|---|---|---|
| Local app | `serve`, `launch`, `seed` | Chạy API/UI local hoặc index bundled example. `serve` nhận host, port, data directory, lifecycle file, web directory và API-only mode. |
| Thiết lập decision | `setup` | Chạy `init` (không cài git hook trừ khi có `--git-hook`), index ADR Markdown tại chỗ rồi liệt kê decision, luật, file bị bỏ qua và phần thêm chưa có decision. Không bao giờ sửa ADR; chạy lại an toàn. |
| Chạy thử luật | `try-rule` | Báo luật có hợp lệ không, code hiện tại vi phạm ở đâu và dòng `--line` có bị chặn không. Không ghi gì. |
| Evaluation | `eval`, `eval-grounded`, `eval-extraction`, `eval-real-model-preflight`, `eval-real-model`, `benchmark` | Chạy versioned evaluation hoặc benchmark plan; real-model command cần provider configuration explicit. |
| Indexing | `embed` | Incremental embed current source chunk bằng provider đã cấu hình. |
| Portable snapshot | `export`, `verify-export`, `import` | Export, verify, restore hoặc explicit merge portable JSON state. |
| Evidence package | `export-package`, `verify-package`, `explain`, `diff` | Export hoặc verify DEP độc lập; explain provenance không trả content; verify cả hai package trước diff. |
| Review receipt | `export-review-receipt`, `verify-review-receipt` | Gắn persisted review với DEP đã verify và verify receipt offline. |
| Attestation | `generate-attestation-key`, `attest`, `verify-attestation` | Generate keypair Ed25519 local, sign exact verified subject hoặc verify với trusted public key. |
| Recovery | `backup`, `verify-backup`, `restore-backup`, `verify-integrity` | Tạo/verify SQLite backup, atomic restore có rollback output hoặc check live provenance. |
| Decision health | `check-decisions`, `refresh-reviews`, `check-impacts` | Chạy stale/impact CI check read-only hoặc persist review ledger hiện tại. |
| Local gate | `gate`, `hook install --stage pre-push` | `gate` chạy `check-decisions`, `check-enforcement` và `find-undocumented` trong một lượt read-only. Base của diff là `--base`, nếu không có thì upstream của branch, rồi `origin/HEAD`; không có cái nào thì bỏ qua check undocumented. Policy lấy `<root>/proofline.toml` nếu có. Exit 1 khi có stale citation chặn hoặc vi phạm `Enforce:` (addition chưa có decision chỉ cảnh báo, trừ khi dùng `--fail-on-undocumented`), exit 2 khi một check không chạy được. `hook install --stage pre-push` ghi pre-push hook chạy `gate --refresh` trước mỗi lần push; `--refresh` đọc lại ADR và file đã index có thay đổi vào database local trước khi kiểm tra. Decision được viết lại ngay trong tài liệu của nó, vẫn được duyệt và cùng title, được báo nhưng không chặn; hook không do Proofline ghi sẽ không bị thay nếu không có `--force`. |
| Demo | `demo stale-decision` | Chạy stale-citation story self-contained; reuse output directory cần `--force`. |

Ví dụ verification phổ biến:

```bash
proofline verify-package evidence.json
proofline verify-review-receipt decision-review.json
proofline verify-attestation envelope.json --public-key trusted.pem --package evidence.json
proofline check-decisions --policy proofline.toml --format sarif
proofline check-impacts --format sarif
```

`check-decisions --format json` chỉ xuất identifier, hash, span, anchor state và count.
Khi finding bị policy chặn, command vẫn ghi JSON document và trả exit status 1:

```json
{"blocking_count":1,"finding_count":1,"findings":[{"candidate_end_line":null,"candidate_end_offset":null,"candidate_start_line":null,"candidate_start_offset":null,"cited_content_sha256":"<sha256>","cited_source_version_id":"<version-id>","current_content_sha256":"<sha256>","current_source_version_id":"<version-id>","decision_id":"<decision-id>","end_line":48,"end_offset":512,"evidence_id":"<evidence-id>","quote_sha256":"<sha256>","reason":"changed","source_id":"<source-id>","start_line":42,"start_offset":384}],"policy_sha256":"<sha256>","valid":false}
```

Contract JSON này loại bỏ decision title, source title, source URI và source text.

`verify-package`, `verify-review-receipt`, `verify-attestation`, `verify-backup` và `verify-integrity` fail closed. Safe error chỉ ra contract bị fail mà không trả confidential source text.

## 日本語

正確な option schema は `proofline COMMAND --help` で確認します。Command は成功時 zero、invalid input、verification failure、policy failure、runtime error では non-zero を返します。Verification command は入力を変更しません。

| Group | Command | Contract |
|---|---|---|
| Local app | `serve`, `launch`, `seed` | Local API/UI を実行、または bundled example を index します。`serve` は host、port、data directory、lifecycle file、web directory、API-only mode を受け取ります。 |
| Decision の準備 | `setup` | `init` を実行し (`--git-hook` がなければ git hook なし)、Markdown ADR を元の場所で index し、decision、ルール、skip した file、decision のない追加を一覧します。ADR は編集せず、再実行も安全です。 |
| ルールの試行 | `try-rule` | ルールが有効か、現在の code のどこが違反か、`--line` の行が block されるかを報告します。何も書き込みません。 |
| Evaluation | `eval`, `eval-grounded`, `eval-extraction`, `eval-real-model-preflight`, `eval-real-model`, `benchmark` | Versioned evaluation または benchmark plan を実行します。Real-model command には explicit provider configuration が必要です。 |
| Indexing | `embed` | 設定済み provider で current source chunk を incremental embed します。 |
| Portable snapshot | `export`, `verify-export`, `import` | Portable JSON state を export、verify、restore、または explicit merge します。 |
| Evidence package | `export-package`, `verify-package`, `explain`, `diff` | DEP を export/independent verify し、content-free provenance を explain し、両 package を verify 後に diff します。 |
| Review receipt | `export-review-receipt`, `verify-review-receipt` | Persisted review を verified DEP に結び付け、receipt を offline verify します。 |
| Attestation | `generate-attestation-key`, `attest`, `verify-attestation` | Local Ed25519 keypair の生成、exact verified subject の署名、trusted public key による検証を行います。 |
| Recovery | `backup`, `verify-backup`, `restore-backup`, `verify-integrity` | SQLite backup の作成/検証、rollback output 付き atomic restore、live provenance check を行います。 |
| Decision health | `check-decisions`, `refresh-reviews`, `check-impacts` | Read-only stale/impact CI check、または current review ledger の persist を行います。 |
| Local gate | `gate`, `hook install --stage pre-push` | `gate` は `check-decisions`、`check-enforcement`、`find-undocumented` を 1 回の read-only 実行でまとめて行います。Diff の base は `--base`、なければ branch の upstream、次に `origin/HEAD` で、どれもなければ undocumented check は skip します。Policy は `<root>/proofline.toml` があればそれを使います。Blocking な stale citation か `Enforce:` 違反で exit 1(undocumented addition は `--fail-on-undocumented` がない限り警告のみ)、check を実行できないと exit 2 です。`hook install --stage pre-push` は push ごとに `gate --refresh` を実行する pre-push hook を書きます。`--refresh` は検査の前に ADR と変更された index 済み file を local database に読み直します。自身の文書内で書き直され、同じ title で承認済みのままの decision は報告されますが、block しません。Proofline が書いていない hook は `--force` なしでは置き換えません。 |
| Demo | `demo stale-decision` | Self-contained stale-citation story を実行します。Output directory の再利用には `--force` が必要です。 |

一般的な verification 例：

```bash
proofline verify-package evidence.json
proofline verify-review-receipt decision-review.json
proofline verify-attestation envelope.json --public-key trusted.pem --package evidence.json
proofline check-decisions --policy proofline.toml --format sarif
proofline check-impacts --format sarif
```

`check-decisions --format json` は identifier、hash、span、anchor state、count のみを出力します。
Policy-blocking finding がある場合も JSON document を出力し、exit status 1 を返します：

```json
{"blocking_count":1,"finding_count":1,"findings":[{"candidate_end_line":null,"candidate_end_offset":null,"candidate_start_line":null,"candidate_start_offset":null,"cited_content_sha256":"<sha256>","cited_source_version_id":"<version-id>","current_content_sha256":"<sha256>","current_source_version_id":"<version-id>","decision_id":"<decision-id>","end_line":48,"end_offset":512,"evidence_id":"<evidence-id>","quote_sha256":"<sha256>","reason":"changed","source_id":"<source-id>","start_line":42,"start_offset":384}],"policy_sha256":"<sha256>","valid":false}
```

Decision title、source title、source URI、source text はこの JSON contract に含まれません。

`verify-package`、`verify-review-receipt`、`verify-attestation`、`verify-backup`、`verify-integrity` は fail closed します。Safe error は confidential source text を返さず、失敗 contract を示します。
