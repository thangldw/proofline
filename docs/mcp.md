# Local MCP server

## English

`proofline mcp` serves read-only decision checks to a local MCP client over stdio (newline-delimited JSON-RPC 2.0). It opens no network socket and never writes to the database. A remote or hosted MCP connector is a different, unimplemented design.

Register it with a client such as Claude Code or Claude Desktop:

```json
{ "mcpServers": { "proofline": { "command": "proofline", "args": ["mcp"] } } }
```

| Tool | Result |
| --- | --- |
| `check_decisions` | Approved decisions whose cited evidence is no longer unchanged: identifiers, spans, reason (`moved`, `changed`, `deleted`, `ambiguous`). |
| `check_impacts` | Decisions transitively impacted, through `based_on` and `implements`, by a decision awaiting review. |
| `list_decisions` | Decision identifiers, kind and status; optional `status` filter and `limit` (1-100). |
| `search_evidence` | Lexical search over current source versions: chunk and source identifiers with line spans. `query` (max 500 characters), `limit` (1-20). |
| `blame_location` | Approved decisions anchored at a source path (suffix, URI or title), optionally one `line` of its current version: anchor state and current line span. Titles only with `--include-titles`. |
| `why_decision` | Approved decisions matching a `question` by deterministic term matching, with citation location and health (`current`, `changed`, `moved`, `ambiguous`, `deleted`). Titles with `--include-titles`; cited text and rationale (400 characters max) with `--include-excerpts`. |
| `check_expiry` | Approved decisions past their `Review by:` date today (UTC); optional `warn_within_days`. Titles only with `--include-titles`. |
| `find_conflicts` | Candidate contradicting pairs (`min_similarity` 0-1). Shared words are title text, so they appear only with `--include-titles`. |
| `decision_graph` | Relation graph of approved decisions: node identifiers with a stale flag, edges with their kind (including `possible_conflict`); optional `include_isolated`, `include_conflicts`. Node titles only with `--include-titles`. |

Disclosure: tool results go to whatever model the client uses. Decision titles are therefore omitted unless you start the server with `proofline mcp --include-titles`. Evidence excerpts are returned by `search_evidence` only with `proofline mcp --include-excerpts` (at most 400 characters each); source titles follow `--include-titles`. Citation text from decision checks is never returned. Errors carry a code only, never database content.

Trust boundary: the server reads your local database as you. Any process that can start it can read decision identifiers and statuses. It does not authenticate callers: stdio has no transport-level identity, so rely on operating-system permissions rather than a shared secret.

### Claude Code hooks

`proofline agent-hook pre|post` makes approved decisions binding for a coding agent. Register it in `.claude/settings.json` (the Proofline plugin ships the same registration):

```json
{ "hooks": {
  "SessionStart": [{ "matcher": "startup|resume", "hooks": [{ "type": "command", "command": "proofline agent-hook session" }] }],
  "PreToolUse": [{ "matcher": "Edit|Write|MultiEdit|apply_patch", "hooks": [{ "type": "command", "command": "proofline agent-hook pre" }] }],
  "PostToolUse": [{ "matcher": "Edit|Write|MultiEdit|apply_patch", "hooks": [{ "type": "command", "command": "proofline agent-hook post" }] }]
} }
```

Before an edit, `pre` adds the approved decisions attached to that file (nearby `proofline-decision:` markers, cited text, applicable `Enforce:` rules) to the agent's context, labelled as quoted repository data rather than instructions, with control characters removed and size bounded. If the edit itself would add a dependency, import or text a `forbid` rule rules out, `pre` refuses it and nothing is written. After an edit, `post` checks the `Enforce:` rules that cover the file and, on a violation, returns a `block` decision with the rule so the agent can correct the code. `session` re-reads ADRs and changed indexed files into the local database when a session starts, so rules follow `git pull`; without a database it suggests setup once per repository and records that in `~/.proofline/suggested`. `pre` and `post` read the project's `.proofline/proofline.db` in the working directory, write nothing, stay silent when there is nothing to say or no database, and never fail the session. Decision text reaches the model, so use it only for repositories whose documents you trust. After an edit that adds a dependency or an infrastructure file no approved decision mentions, `post` also asks the agent to tell you and offer `proofline propose`, which drafts a `Status: candidate` decision for you to review; the agent is told never to accept it. This applies to edits of manifests and whole-file writes of infrastructure files only.

### Which rules apply

An `Enforce:` rule applies while the current version of its document still states it. Superseding an ADR, dropping the rule, or checking out a branch without the ADR switches it off at the next sync; `check-decisions` still reports the changed citation. When an agent edits an ADR so that a rule disappears, `post` tells it to inform the user. Approval is a line in a file: Proofline cannot prove that a person, not an agent, agreed to it, so review ADR changes like code.

### Codex

The same handlers understand Codex `apply_patch` calls, checked with codex-cli 0.179.0 on 2026-12-26. Install with `codex plugin marketplace add thangldw/proofline` and `codex plugin add proofline@proofline`, then trust the hooks with `/hooks`. The listing in the public OpenAI directory carries skills only: that directory does not accept hooks, so it cannot block edits.

## Tiếng Việt

`proofline mcp` phục vụ các kiểm tra decision chỉ đọc cho MCP client local qua stdio (JSON-RPC 2.0 phân tách bằng dòng mới). Nó không mở network socket và không bao giờ ghi vào database. MCP connector remote hoặc hosted là thiết kế khác, chưa được triển khai.

Đăng ký với client như Claude Code hoặc Claude Desktop bằng cấu hình JSON ở phần English.

Tool: `check_expiry` (decision quá hạn review), `find_conflicts` (cặp có thể mâu thuẫn; từ chung chỉ có với `--include-titles`), `why_decision` (decision khớp câu hỏi, kèm vị trí trích dẫn và health), `blame_location` (decision đã duyệt neo tại một file/dòng), `search_evidence` (tìm kiếm lexical, chỉ trả identifier và dòng; `--include-excerpts` mới thêm trích đoạn tối đa 400 ký tự, title theo `--include-titles`), `check_decisions` (decision đã duyệt mà evidence trích dẫn không còn unchanged), `decision_graph` (đồ thị quan hệ: id, cờ stale, loại cạnh; title chỉ với `--include-titles`), `check_impacts` (decision bị ảnh hưởng gián tiếp qua `based_on` và `implements`), `list_decisions` (identifier, kind, status; lọc `status` và `limit` 1-100).

Disclosure: kết quả tool đi tới model mà client dùng. Vì vậy title của decision bị bỏ trừ khi bạn chạy `proofline mcp --include-titles`. Citation text không bao giờ được trả về. Lỗi chỉ mang mã, không mang nội dung database.

Trust boundary: server đọc database local với quyền của bạn. Tiến trình nào khởi chạy được nó đều đọc được identifier và status của decision. Nó không xác thực caller.

### Hook cho Claude Code

`proofline agent-hook pre|post` biến decision đã duyệt thành ràng buộc với coding agent. Đăng ký trong `.claude/settings.json` bằng cấu hình ở phần English (plugin Proofline đi kèm đăng ký tương tự). Trước khi sửa, `pre` đưa vào ngữ cảnh của agent các decision gắn với file (marker `proofline-decision:` gần đó, đoạn văn bản được trích, luật `Enforce:` áp dụng), gắn nhãn là dữ liệu trích từ repository chứ không phải chỉ dẫn, đã bỏ ký tự điều khiển và giới hạn kích thước. Nếu chính lần sửa đó thêm dependency, import hoặc nội dung mà luật `forbid` cấm, `pre` từ chối và không có gì được ghi. Sau khi sửa, `post` kiểm tra các luật `Enforce:` phủ file đó và nếu vi phạm thì trả quyết định `block` kèm luật để agent sửa lại code. `session` đọc lại ADR và file đã index có thay đổi vào database local khi mở phiên, nên luật theo kịp `git pull`; nếu chưa có database thì gợi ý setup một lần cho mỗi repository và ghi nhớ ở `~/.proofline/suggested`. `pre` và `post` đọc `.proofline/proofline.db` trong thư mục làm việc, không ghi gì, im lặng khi không có gì để nói hoặc không có database, và không bao giờ làm hỏng phiên. Nội dung decision đi tới model nên chỉ dùng cho repository có tài liệu bạn tin cậy. Sau khi sửa mà thêm dependency hoặc file hạ tầng không decision đã duyệt nào nhắc tới, `post` còn yêu cầu agent báo cho bạn và đề nghị `proofline propose`, lệnh soạn decision `Status: candidate` để bạn xem xét; agent được dặn không bao giờ tự duyệt. Chỉ áp dụng cho sửa manifest và ghi nguyên file hạ tầng.

### Luật nào có hiệu lực

Luật `Enforce:` có hiệu lực khi version hiện tại của tài liệu còn ghi nó. Đánh dấu ADR là superseded, bỏ luật, hoặc chuyển sang branch không có ADR đó sẽ tắt luật ở lần sync kế tiếp; `check-decisions` vẫn báo citation đã đổi. Khi agent sửa ADR làm mất luật, `post` yêu cầu nó báo cho người dùng. Duyệt chỉ là một dòng trong file: Proofline không chứng minh được người đồng ý là người thật, nên hãy review thay đổi ADR như review code.

### Codex

Các handler này hiểu `apply_patch` của Codex, đã kiểm tra với codex-cli 0.179.0 ngày 2026-12-26. Cài bằng `codex plugin marketplace add thangldw/proofline` và `codex plugin add proofline@proofline`, rồi tin cậy hook bằng `/hooks`. Bản trên thư mục công khai của OpenAI chỉ có skill: thư mục đó không nhận hook nên không chặn được chỉnh sửa.

## 日本語

`proofline mcp` は stdio (改行区切り JSON-RPC 2.0) 経由で、読み取り専用の decision check を local MCP client に提供します。Network socket は開かず、database へ書き込みません。Remote / hosted MCP connector は別設計で未実装です。

Claude Code や Claude Desktop などの client への登録は English 節の JSON 設定を使います。

Tool: `check_decisions` (引用 evidence が unchanged でなくなった承認済み decision)、`check_impacts` (`based_on` と `implements` を通じて間接的に影響を受ける decision)、`list_decisions` (identifier、kind、status。`status` filter と `limit` 1-100)、`search_evidence` (lexical 検索。identifier と行のみを返し、`--include-excerpts` で最大 400 文字の抜粋、`--include-titles` で title を追加)、`blame_location` (file/行に紐づく承認済み decision)、`why_decision` (質問に一致する decision と引用位置、health)、`check_expiry` (review 期限を過ぎた decision)、`find_conflicts` (矛盾の可能性がある組。共通語は `--include-titles` のときのみ)、`decision_graph` (関係 graph。identifier、stale flag、edge の種類。title は `--include-titles` のときのみ)。

Disclosure: tool の結果は client が使う model に渡ります。そのため decision の title は `proofline mcp --include-titles` で起動しない限り省かれます。Citation text は返しません。Error は code のみで database の内容を含みません。

Trust boundary: server はあなたの権限で local database を読みます。起動できる process は decision の identifier と status を読めます。Caller は認証しません。

### Claude Code の hook

`proofline agent-hook pre|post` は承認済み decision をコーディング agent への拘束力にします。English 節の設定を `.claude/settings.json` に登録します (Proofline plugin も同じ登録を同梱します)。編集前に `pre` が、そのファイルに紐づく承認済み decision (近くの `proofline-decision:` marker、引用された文、該当する `Enforce:` ルール) を、指示ではなく repository から引用したデータとして明示し、制御文字を除去してサイズを制限したうえで agent の文脈に加えます。編集自体が `forbid` ルールの禁じる dependency、import、text を追加する場合、`pre` は拒否し、何も書き込まれません。編集後に `post` はそのファイルに適用される `Enforce:` ルールを検査し、違反があればルールとともに `block` を返して agent が code を直せるようにします。`session` は session 開始時に ADR と変更された index 済み file を local database に読み直し、`git pull` 後のルールに追従します。Database がなければ repository ごとに一度だけ setup を提案し、`~/.proofline/suggested` に記録します。`pre` と `post` は作業ディレクトリの `.proofline/proofline.db` を読むだけで何も書かず、伝えることがない場合や database がない場合は沈黙し、セッションを失敗させません。Decision の本文は model に届くため、文書を信頼できる repository でのみ使ってください。 承認済み decision が言及していない dependency やインフラのファイルを追加する編集の後、`post` は agent にそれを伝え `proofline propose` を提案するよう求めます。これは `Status: candidate` の decision 下書きを作り、人が確認します。agent が自分で承認することはありません。対象は manifest の編集とインフラファイルの全体書き込みのみです。

### 適用されるルール

`Enforce:` ルールは、文書の現在の version に書かれている間だけ適用されます。ADR を superseded にする、ルールを消す、その ADR がない branch に切り替えると、次の sync で無効になります。`check-decisions` は変更された citation を引き続き報告します。Agent が ADR を編集してルールが消えると、`post` は user に伝えるよう求めます。承認は file の一行にすぎず、人が同意したことは証明できません。ADR の変更は code と同じように review してください。

### Codex

同じ handler は Codex の `apply_patch` を理解します (2026-12-26 に codex-cli 0.179.0 で確認)。`codex plugin marketplace add thangldw/proofline` と `codex plugin add proofline@proofline` で install し、`/hooks` で hook を信頼します。OpenAI の公開 directory 版は skill のみです。その directory は hook を受け付けないため、編集を block できません。
