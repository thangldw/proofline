# Proofline

[English](#english) · [Tiếng Việt](#tiếng-việt) · [日本語](#日本語)

## English

Latest published release: [v2.11.1](https://github.com/thangldw/proofline/releases/tag/v2.11.1). Main may contain later source or documentation changes; they do not replace the published artifact or its recorded verification.

Proofline is a local-first engineering decision memory that binds decisions to immutable source versions and exact citation spans. When a requirement changes, deterministic checks mark the affected evidence for review without rewriting the historical decision.

### Use it in Claude Code

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
```

The plugin carries the decision skill and two hooks that make approved decisions binding for the agent: before an edit it shows the decisions attached to that file, and after an edit it blocks results that violate an `Enforce:` rule or suggests drafting a decision for a new dependency. The hooks stay silent unless the `proofline` CLI is installed (`pip install proofline-evidence`) and the project has a `.proofline/proofline.db`. See [MCP and agents](docs/mcp.md).

Then run `/proofline:setup` in a repository. It reads your ADRs where they are, drafts rules, dry-runs them, and adds only the ones you accept. Everything stays on your machine. The setup skill and hooks are unreleased source changes until the next version.

### Five-minute path

The PyPI distribution is `proofline-evidence`; the installed CLI and Python package are `proofline`.

```bash
git clone https://github.com/thangldw/proofline
cd proofline
uv sync --extra dev
uv run proofline demo stale-decision
```

The demo creates a disposable workspace, changes a cited requirement, reports the citation as stale, moves the current review state to review-required, and verifies the exported evidence package from its root hash.

In your own repository, `proofline init` sets everything up once: the database in `.proofline/proofline.db` (added to `.gitignore`), a default `proofline.toml` and the pre-commit hook. Running it again changes nothing you edited.

### Implemented boundary

- Deterministic local ingest into SQLite/FTS with immutable source versions and exact spans.
- Historical decision status separated from current evidence-review state.
- Cycle-safe transitive impact over explicit `based_on` and `implements` relations.
- Portable Decision Evidence Packages, decision-review receipts, and optional Ed25519 attestations.
- Local CLI, API, web UI, and desktop shell; integrity-critical verification does not require an AI provider.
- `Enforce:` rules with Semgrep export (`export-rules`), ADR import (`import-adr`), candidate decisions for new dependencies (`propose`), a git pre-commit hook (`hook install`), content-free release attestations (`attest-release`), an HTML/Markdown health report (`report`), and an optional pull-request gate (`action.yml`, [docs/pr-gate.md](docs/pr-gate.md)).

A valid package root proves integrity, not authenticity. A valid Ed25519 signature proves matching private-key control relative to the verifier's trusted public key; it does not prove legal identity, trusted time, authorization, or revocation status.

Published scale figures are synthetic regression evidence, not team or hosted-production benchmarks. Current scope is one local user. Hosted sync, shared workspaces, OAuth, organization identity, trusted timestamps, key revocation, and remote MCP are not implemented.

### Documentation and releases

Start with the [documentation hub](docs/README.md), [getting started](docs/getting-started.md), [architecture](docs/architecture.md), [decision lifecycle](docs/decision-lifecycle.md), [evidence package formats](docs/evidence-packages.md), [operations](docs/operations.md), and [v2.11.1 release notes](docs/releases/v2.11.1.md).

Proofline is also packaged as a local skills plugin. The [OpenAI plugin submission record](docs/submission/openai-plugin.md) separates repository facts from dated external publication observations. The recorded [OpenAI Plugins Directory URL](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa) does not imply that the repository can independently confirm the currently public version; this project does not claim a hosted connector.

See [privacy](PRIVACY.md), [security](SECURITY.md), [support](SUPPORT.md), [terms](TERMS.md), [contributing](CONTRIBUTING.md), and the [Apache License 2.0](LICENSE).

## Tiếng Việt

Release đã phát hành mới nhất: [v2.11.1](https://github.com/thangldw/proofline/releases/tag/v2.11.1). Main có thể chứa source hoặc tài liệu mới hơn; chúng không thay thế artifact đã phát hành hay evidence kiểm chứng của artifact.

Proofline là bộ nhớ quyết định kỹ thuật local-first, liên kết decision với phiên bản nguồn bất biến và exact citation span. Khi requirement thay đổi, kiểm tra xác định đánh dấu evidence bị ảnh hưởng để review mà không viết lại decision lịch sử.

### Dùng trong Claude Code

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
```

Plugin mang theo skill về decision và hai hook biến decision đã duyệt thành ràng buộc với agent: trước khi sửa, hook hiện các decision gắn với file đó; sau khi sửa, hook chặn kết quả vi phạm luật `Enforce:`. Hook im lặng trừ khi đã cài CLI `proofline` (`pip install proofline-evidence`) và dự án có `.proofline/proofline.db`. Xem [MCP và agent](docs/mcp.md).

Sau đó chạy `/proofline:setup` trong repository. Lệnh này đọc ADR ngay tại chỗ, soạn luật, chạy thử và chỉ thêm luật bạn đồng ý. Mọi thứ ở trên máy bạn. Skill setup và hook mới là thay đổi source chưa phát hành cho tới version tiếp theo.

### Luồng dưới năm phút

PyPI distribution là `proofline-evidence`; CLI và Python package sau khi cài đặt là `proofline`.

```bash
git clone https://github.com/thangldw/proofline
cd proofline
uv sync --extra dev
uv run proofline demo stale-decision
```

Demo tạo workspace dùng một lần, sửa requirement đã được trích dẫn, báo citation stale, chuyển review state hiện tại sang review-required và xác minh evidence package đã export bằng root hash.

Trong repository của bạn, `proofline init` thiết lập một lần: database ở `.proofline/proofline.db` (thêm vào `.gitignore`), file `proofline.toml` mặc định và pre-commit hook. Chạy lại không đổi những gì bạn đã sửa.

### Phạm vi đã triển khai

- Ingest local xác định vào SQLite/FTS với phiên bản nguồn bất biến và exact span.
- Tách historical decision status khỏi evidence-review state hiện tại.
- Transitive impact cycle-safe trên quan hệ explicit `based_on` và `implements`.
- Decision Evidence Package portable, decision-review receipt và attestation Ed25519 tùy chọn.
- CLI, API, web UI và desktop shell local; đường xác minh integrity quan trọng không cần AI provider.
- Luật `Enforce:` kèm export Semgrep (`export-rules`), import ADR (`import-adr`), đề xuất decision cho dependency mới (`propose`), git pre-commit hook (`hook install`), release attestation không chứa nội dung (`attest-release`), báo cáo sức khỏe HTML/Markdown (`report`) và cổng pull request tùy chọn (`action.yml`, [docs/pr-gate.md](docs/pr-gate.md)).

Root package hợp lệ chứng minh integrity, không chứng minh authenticity. Signature Ed25519 hợp lệ chứng minh quyền kiểm soát private key tương ứng với trusted public key do verifier cung cấp; nó không chứng minh legal identity, trusted time, authorization hoặc revocation status.

Các số liệu scale đã công bố là bằng chứng hồi quy synthetic, không phải benchmark team hoặc hosted production. Phạm vi hiện tại là một người dùng local. Hosted sync, shared workspace, OAuth, organization identity, trusted timestamp, key revocation và remote MCP chưa được triển khai.

### Tài liệu và release

Bắt đầu từ [documentation hub](docs/README.md), [getting started](docs/getting-started.md), [architecture](docs/architecture.md), [decision lifecycle](docs/decision-lifecycle.md), [định dạng evidence package](docs/evidence-packages.md), [operations](docs/operations.md) và [release note v2.11.1](docs/releases/v2.11.1.md).

Proofline cũng được đóng gói thành local skills plugin. [Hồ sơ submission OpenAI plugin](docs/submission/openai-plugin.md) tách repository fact khỏi quan sát external publication có ngày. [URL OpenAI Plugins Directory](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa) đã ghi không có nghĩa repository có thể tự xác nhận version đang public; project này không claim hosted connector.

Xem [privacy](PRIVACY.md), [security](SECURITY.md), [support](SUPPORT.md), [terms](TERMS.md), [contributing](CONTRIBUTING.md) và [Apache License 2.0](LICENSE).

## 日本語

最新の公開 release は [v2.11.1](https://github.com/thangldw/proofline/releases/tag/v2.11.1) です。Main の新しい source/documentation change は公開 artifact やその検証記録を置換しません。

Proofline は、decision を不変の source version と正確な citation span に結び付ける local-first の engineering decision memory です。Requirement が変わると、決定的検査が影響を受けた evidence を review 対象にし、過去の decision 自体は書き換えません。

### Claude Code で使う

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
```

Plugin は decision の skill と、承認済み decision を agent への拘束力にする 2 つの hook を含みます。編集前にそのファイルに紐づく decision を示し、編集後に `Enforce:` ルールに違反する結果をブロックします。`proofline` CLI (`pip install proofline-evidence`) がインストールされ、プロジェクトに `.proofline/proofline.db` がある場合のみ動作し、それ以外は沈黙します。[MCP と agent](docs/mcp.md) を参照してください。

次に repository で `/proofline:setup` を実行します。ADR を元の場所で読み、ルールを下書きして試し、同意したものだけを追加します。すべて手元の machine で完結します。Setup skill と新しい hook は次の version まで未リリースの source 変更です。

### 五分以内の操作

PyPI distribution 名は `proofline-evidence`、インストールされる CLI と Python package 名は `proofline` です。

```bash
git clone https://github.com/thangldw/proofline
cd proofline
uv sync --extra dev
uv run proofline demo stale-decision
```

Demo は使い捨て workspace を作成し、引用済み requirement を変更し、citation を stale と報告し、現在の review state を review-required に移し、export した evidence package を root hash から検証します。

自分の repository では `proofline init` で一度に準備できます。`.proofline/proofline.db` の database (`.gitignore` に追加)、既定の `proofline.toml`、pre-commit hook を作成します。再実行しても編集した内容は変わりません。

### 実装済みの境界

- 不変 source version と exact span を持つ SQLite/FTS への決定的 local ingest。
- 過去の decision status と現在の evidence-review state の分離。
- 明示的な `based_on` / `implements` 関係に対する cycle-safe な transitive impact。
- Portable Decision Evidence Package、decision-review receipt、任意の Ed25519 attestation。
- Local CLI、API、web UI、desktop shell。Integrity-critical verification は AI provider を必要としません。
- `Enforce:` ルールと Semgrep export (`export-rules`)、ADR import (`import-adr`)、新しい dependency の decision 候補 (`propose`)、git pre-commit hook (`hook install`)、内容を含まない release attestation (`attest-release`)、HTML/Markdown の health report (`report`)、任意の pull-request gate (`action.yml`、[docs/pr-gate.md](docs/pr-gate.md))。

有効な package root が証明するのは integrity であり authenticity ではありません。有効な Ed25519 signature は verifier が信頼する public key に対応する private key の制御を証明しますが、legal identity、trusted time、authorization、revocation status は証明しません。

公開 scale 数値は synthetic regression evidence であり、team または hosted production benchmark ではありません。現在の対象は一人の local user です。Hosted sync、shared workspace、OAuth、organization identity、trusted timestamp、key revocation、remote MCP は未実装です。

### 文書と release

[Documentation hub](docs/README.md)、[getting started](docs/getting-started.md)、[architecture](docs/architecture.md)、[decision lifecycle](docs/decision-lifecycle.md)、[evidence package format](docs/evidence-packages.md)、[operations](docs/operations.md)、[v2.11.1 release note](docs/releases/v2.11.1.md) を参照してください。

Proofline は local skills plugin としても packaging されています。[OpenAI plugin submission record](docs/submission/openai-plugin.md) は repository fact と日付付き external publication observation を分離します。記録済み [OpenAI Plugins Directory URL](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa) は、repository が現在の public version を独立確認できることを意味しません。この project は hosted connector を提供すると主張しません。

[Privacy](PRIVACY.md)、[security](SECURITY.md)、[support](SUPPORT.md)、[terms](TERMS.md)、[contributing](CONTRIBUTING.md)、[Apache License 2.0](LICENSE) も参照してください。
