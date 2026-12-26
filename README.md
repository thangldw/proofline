# Proofline

**Stop coding agents from breaking what your team already decided.**

[![PyPI](https://img.shields.io/pypi/v/proofline-evidence)](https://pypi.org/project/proofline-evidence/)
[![Python](https://img.shields.io/pypi/pyversions/proofline-evidence)](https://pypi.org/project/proofline-evidence/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

[English](#english) · [Tiếng Việt](#tiếng-việt) · [日本語](#日本語)

## English

Your ADRs say "PostgreSQL only". Next week an agent adds MongoDB, because it never read them. Proofline reads the decisions you already have, turns them into rules you agree to, and refuses an edit that breaks one before it is written:

```text
Proofline: refused, nothing was written. This edit would break an approved decision.
- decision 10d032a1 (Use PostgreSQL for all persistent data) for pyproject.toml:
  forbid dependency pymongo
```

Everything runs on your computer. There is no account, no server and no AI provider to set up.

### Install

You need Python 3.11 or newer. Install the command in a terminal:

```bash
pipx install proofline-evidence
```

Then type these in Claude Code, one at a time, inside your repository:

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
/proofline:setup
```

Setup reads your ADRs where they are, drafts a few rules and tests them. It adds only the ones you accept. No ADRs yet? It asks about the choices your code already shows and drafts the first ones with you.

| Where | What works |
| --- | --- |
| Claude Code | Setup in chat, and edits refused before they are written |
| Codex | The same plugin: `codex plugin marketplace add thangldw/proofline`, `codex plugin add proofline@proofline`, then trust it with `/hooks` |
| ChatGPT | [Skills only](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa): it can explain and check decisions, but cannot block edits |
| Any other editor | A check before every `git push`: `proofline hook install --stage pre-push` |
| Pull requests | The [PR gate](docs/pr-gate.md) for GitHub |

The PyPI distribution is `proofline-evidence`; the installed CLI and Python package are `proofline`.

### What a rule looks like

A rule is one line in the ADR it belongs to, so it is reviewed and versioned with the decision:

```text
Enforce: forbid dependency pymongo
Enforce: forbid import requests in src/core/**/*.py
Enforce: forbid "verify=False" in src/**/*.py
Enforce: require "import structlog" in src/**/*.py
Enforce: require file docs/runbook.md
```

Try one without changing anything:

```bash
proofline try-rule 'forbid dependency pymongo' --line '"pymongo>=4",'
```

Replace the ADR, or remove the line, and the rule stops applying the next time Proofline reads your documents.

### Know when a decision is out of date

Proofline binds decisions to immutable source versions and exact citation spans. When a cited requirement changes, it marks the decision for review and leaves the history as it was. It also finds the transitive impact on decisions that build on it.

See it on sample data, with nothing to install first if you have [uv](https://docs.astral.sh/uv/):

```bash
uvx --from proofline-evidence proofline demo stale-decision
```

The demo writes a readable report to `proofline-demo-stale-decision/report.html`.

| Question | Command |
| --- | --- |
| Why was it built this way? | `proofline why "why PostgreSQL?"` |
| Which decisions cite this line of a document? | `proofline blame docs/requirements.md:42` |
| Which decisions rest on changed evidence? | `proofline check-decisions` |
| Does today's code break a rule? | `proofline check-enforcement` |
| What does this branch add without a decision? | `proofline find-undocumented --base main` |
| Can I share the state of our decisions? | `proofline report --output report.html` |

There is also a local web page (`proofline serve`), a [read-only MCP server](docs/mcp.md), and [evidence packages](docs/evidence-packages.md) that someone else can verify offline. The [CLI reference](docs/cli-reference.md) lists everything.

### Know the limits

- **Rules match names and text, not meaning.** Forbidding `pymongo` does not catch `motor`. `forbid dependency` reads `pyproject.toml`, `requirements*.txt`, `package.json`, `Cargo.toml` and `go.mod`; `forbid import` reads Python only. Both compare whole names. A rule with quotes matches any text, so `forbid "express"` also stops `@nestjs/platform-express`: on two years of commits from 18 open-source projects, 78% of refusals by such npm rules were wrong, and none by the name rules ([data and limits](evals/benchmarks/rule-precision-v1.json)).
- **Approval is a line in a file.** Proofline cannot prove that a person agreed to it, so review ADR changes like code.
- **A valid package proves integrity, not authorship.** A signature shows control of a key, not who holds it or when it was signed.
- **It is for one local user.** Teammates share decisions through git; hosted sync, accounts and a remote MCP server do not exist.
- **There is no evidence yet from a real team.** Published scale figures come from synthetic data.

### Documentation

- **Use:** [Getting started](docs/getting-started.md) · [Agents and MCP](docs/mcp.md) · [PR gate](docs/pr-gate.md) · [CLI](docs/cli-reference.md) · [API](docs/api-reference.md) · [Operations](docs/operations.md)
- **Understand:** [Architecture](docs/architecture.md) · [Decision lifecycle](docs/decision-lifecycle.md) · [Evidence packages](docs/evidence-packages.md) · [Roadmap](docs/roadmap.md)
- **Project:** [v2.14.0 release notes](docs/releases/v2.14.0.md) · [Changelog](CHANGELOG.md) · [OpenAI plugin record](docs/submission/openai-plugin.md) · [Contributing](CONTRIBUTING.md) · [Support](SUPPORT.md) · [Security](SECURITY.md) · [Privacy](PRIVACY.md) · [Terms](TERMS.md)

Licensed under the [Apache License 2.0](LICENSE).

## Tiếng Việt

ADR của bạn ghi "chỉ dùng PostgreSQL". Tuần sau agent thêm MongoDB vì nó chưa từng đọc ADR đó. Proofline đọc các quyết định bạn đã có, biến chúng thành luật mà bạn đồng ý, và từ chối lần sửa vi phạm trước khi nó được ghi:

```text
Proofline: refused, nothing was written. This edit would break an approved decision.
- decision 10d032a1 (Use PostgreSQL for all persistent data) for pyproject.toml:
  forbid dependency pymongo
```

Mọi thứ chạy trên máy bạn. Không cần tài khoản, máy chủ hay nhà cung cấp AI.

### Cài đặt

Bạn cần Python 3.11 trở lên. Cài lệnh trong terminal:

```bash
pipx install proofline-evidence
```

Sau đó gõ lần lượt trong Claude Code, tại repository của bạn:

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
/proofline:setup
```

Bước setup đọc ADR ngay tại chỗ, soạn vài luật rồi chạy thử, và chỉ thêm luật bạn đồng ý. Chưa có ADR? Nó hỏi về những lựa chọn đã thấy trong code và soạn những bản đầu tiên cùng bạn.

| Nơi dùng | Làm được gì |
| --- | --- |
| Claude Code | Setup trong chat, và từ chối lần sửa trước khi ghi |
| Codex | Cùng plugin đó: `codex plugin marketplace add thangldw/proofline`, `codex plugin add proofline@proofline`, rồi tin cậy bằng `/hooks` |
| ChatGPT | [Chỉ có skill](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa): giải thích và kiểm tra được quyết định, nhưng không chặn được lần sửa |
| Trình soạn thảo khác | Kiểm tra trước mỗi lần `git push`: `proofline hook install --stage pre-push` |
| Pull request | [PR gate](docs/pr-gate.md) cho GitHub |

Trên PyPI, gói có tên `proofline-evidence`; lệnh và Python package sau khi cài là `proofline`.

### Một luật trông thế nào

Luật là một dòng nằm ngay trong ADR của nó, nên được review và lưu phiên bản cùng quyết định:

```text
Enforce: forbid dependency pymongo
Enforce: forbid import requests in src/core/**/*.py
Enforce: forbid "verify=False" in src/**/*.py
Enforce: require "import structlog" in src/**/*.py
Enforce: require file docs/runbook.md
```

Chạy thử mà không thay đổi gì:

```bash
proofline try-rule 'forbid dependency pymongo' --line '"pymongo>=4",'
```

Khi bạn thay ADR hoặc xoá dòng đó, luật hết hiệu lực vào lần kế tiếp Proofline đọc tài liệu.

### Biết khi nào một quyết định đã cũ

Proofline gắn mỗi quyết định với đúng phiên bản và đúng đoạn tài liệu mà nó trích dẫn. Khi yêu cầu được trích dẫn thay đổi, Proofline đánh dấu quyết định cần xem lại và giữ nguyên lịch sử. Nó cũng tìm những quyết định khác bị ảnh hưởng theo.

Xem thử với dữ liệu mẫu, không cần cài trước nếu bạn có [uv](https://docs.astral.sh/uv/):

```bash
uvx --from proofline-evidence proofline demo stale-decision
```

Demo ghi báo cáo dễ đọc vào `proofline-demo-stale-decision/report.html`.

| Câu hỏi | Lệnh |
| --- | --- |
| Vì sao lại làm như vậy? | `proofline why "why PostgreSQL?"` |
| Quyết định nào trích dẫn dòng này của tài liệu? | `proofline blame docs/requirements.md:42` |
| Quyết định nào dựa trên tài liệu đã đổi? | `proofline check-decisions` |
| Code hôm nay có vi phạm luật nào không? | `proofline check-enforcement` |
| Nhánh này thêm gì mà chưa có quyết định? | `proofline find-undocumented --base main` |
| Làm sao chia sẻ tình trạng các quyết định? | `proofline report --output report.html` |

Ngoài ra còn có trang web local (`proofline serve`), [MCP server chỉ đọc](docs/mcp.md) và [evidence package](docs/evidence-packages.md) mà người khác có thể tự kiểm tra offline. Xem mọi lệnh trong [tham khảo CLI](docs/cli-reference.md).

### Giới hạn cần biết

- **Luật so khớp tên và chữ, không hiểu nghĩa.** Cấm `pymongo` không bắt được `motor`. `forbid dependency` đọc `pyproject.toml`, `requirements*.txt`, `package.json`, `Cargo.toml` và `go.mod`; `forbid import` chỉ đọc Python. Cả hai so khớp nguyên tên. Luật có dấu nháy khớp mọi đoạn chữ, nên `forbid "express"` chặn luôn `@nestjs/platform-express`: trên hai năm commit của 18 dự án mã nguồn mở, 78% số lần chặn của luật npm kiểu này là nhầm, còn luật theo tên không nhầm lần nào ([số liệu và giới hạn](evals/benchmarks/rule-precision-v1.json)).
- **Duyệt chỉ là một dòng trong file.** Proofline không chứng minh được người đồng ý là người thật, nên hãy review thay đổi ADR như review code.
- **Package hợp lệ chứng minh nội dung còn nguyên, không chứng minh ai tạo ra nó.** Chữ ký cho thấy có quyền dùng khoá, không cho biết ai giữ khoá hay ký lúc nào.
- **Dành cho một người dùng trên máy của họ.** Đồng đội chia sẻ quyết định qua git; chưa có đồng bộ hosted, tài khoản hay remote MCP server.
- **Chưa có bằng chứng từ team thật.** Các số liệu quy mô đã công bố đến từ dữ liệu tổng hợp.

### Tài liệu

- **Sử dụng:** [Bắt đầu](docs/getting-started.md) · [Agent và MCP](docs/mcp.md) · [PR gate](docs/pr-gate.md) · [CLI](docs/cli-reference.md) · [API](docs/api-reference.md) · [Vận hành](docs/operations.md)
- **Tìm hiểu:** [Kiến trúc](docs/architecture.md) · [Vòng đời quyết định](docs/decision-lifecycle.md) · [Evidence package](docs/evidence-packages.md) · [Lộ trình](docs/roadmap.md)
- **Dự án:** [Ghi chú phát hành v2.14.0](docs/releases/v2.14.0.md) · [Changelog](CHANGELOG.md) · [Hồ sơ plugin OpenAI](docs/submission/openai-plugin.md) · [Đóng góp](CONTRIBUTING.md) · [Hỗ trợ](SUPPORT.md) · [Bảo mật](SECURITY.md) · [Quyền riêng tư](PRIVACY.md) · [Điều khoản](TERMS.md)

Phát hành theo [Apache License 2.0](LICENSE).

## 日本語

ADR には「PostgreSQL のみ」と書いてあるのに、翌週 agent が MongoDB を追加してしまう。ADR を読んでいないからです。Proofline は既存の決定を読み、あなたが同意したルールに変え、違反する編集を書き込まれる前に拒否します。

```text
Proofline: refused, nothing was written. This edit would break an approved decision.
- decision 10d032a1 (Use PostgreSQL for all persistent data) for pyproject.toml:
  forbid dependency pymongo
```

すべて手元のコンピューターで動きます。アカウント、サーバー、AI プロバイダーの準備は不要です。

### インストール

Python 3.11 以上が必要です。ターミナルでコマンドをインストールします。

```bash
pipx install proofline-evidence
```

次に、対象の repository で Claude Code に一つずつ入力します。

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
/proofline:setup
```

Setup は ADR を元の場所で読み、いくつかのルールを下書きして試し、同意したものだけを追加します。ADR がまだない場合は、コードに表れている選択について質問し、最初の ADR を一緒に下書きします。

| 使う場所 | できること |
| --- | --- |
| Claude Code | チャットでの setup と、書き込み前の編集拒否 |
| Codex | 同じ plugin。`codex plugin marketplace add thangldw/proofline`、`codex plugin add proofline@proofline` の後、`/hooks` で信頼します |
| ChatGPT | [Skill のみ](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa)。決定の説明と確認はできますが、編集は止められません |
| その他のエディター | `git push` のたびに検査: `proofline hook install --stage pre-push` |
| Pull request | GitHub 用の [PR gate](docs/pr-gate.md) |

PyPI での名前は `proofline-evidence`、インストールされるコマンドと Python package の名前は `proofline` です。

### ルールの書き方

ルールは ADR の中の一行です。決定と一緒に review され、履歴に残ります。

```text
Enforce: forbid dependency pymongo
Enforce: forbid import requests in src/core/**/*.py
Enforce: forbid "verify=False" in src/**/*.py
Enforce: require "import structlog" in src/**/*.py
Enforce: require file docs/runbook.md
```

何も変更せずに試せます。

```bash
proofline try-rule 'forbid dependency pymongo' --line '"pymongo>=4",'
```

ADR を置き換えるか、その行を消すと、次に Proofline が文書を読んだ時点でルールは無効になります。

### 決定が古くなったことを知る

Proofline は、決定を引用元の正確な version と範囲に結び付けます。引用した要件が変わると、履歴はそのままに、その決定を要確認にします。その決定を前提とする別の決定への影響も見つけます。

[uv](https://docs.astral.sh/uv/) があれば、事前のインストールなしでサンプルを試せます。

```bash
uvx --from proofline-evidence proofline demo stale-decision
```

読みやすいレポートが `proofline-demo-stale-decision/report.html` に作成されます。

| 知りたいこと | コマンド |
| --- | --- |
| なぜこの設計なのか | `proofline why "why PostgreSQL?"` |
| 文書のこの行を引用する決定はどれか | `proofline blame docs/requirements.md:42` |
| 根拠が変わった決定はどれか | `proofline check-decisions` |
| 今のコードはルールに違反しているか | `proofline check-enforcement` |
| この branch が決定なしに追加したものは何か | `proofline find-undocumented --base main` |
| 決定の状態を共有したい | `proofline report --output report.html` |

ローカルの web ページ (`proofline serve`)、[読み取り専用の MCP server](docs/mcp.md)、他の人がオフラインで検証できる [evidence package](docs/evidence-packages.md) もあります。全コマンドは [CLI reference](docs/cli-reference.md) にあります。

### 知っておくべき限界

- **ルールは名前と文字列の一致であり、意味は見ません。** `pymongo` を禁止しても `motor` は検出しません。`forbid dependency` は `pyproject.toml`、`requirements*.txt`、`package.json`、`Cargo.toml`、`go.mod` を読み、`forbid import` は Python だけを読みます。どちらも名前全体を比べます。引用符付きのルールは任意の文字列に一致するため、`forbid "express"` は `@nestjs/platform-express` も拒否します。18 のオープンソースプロジェクトの 2 年分の commit では、この形の npm ルールによる拒否の 78% が誤りで、名前のルールでは誤りがありませんでした ([データと限界](evals/benchmarks/rule-precision-v1.json))。
- **承認はファイルの一行です。** 人が同意したことは証明できないため、ADR の変更は code と同じように review してください。
- **有効な package が示すのは内容が変わっていないことで、作成者ではありません。** 署名は鍵を使えることを示しますが、誰が持つ鍵か、いつ署名したかは示しません。
- **一人のローカルユーザー向けです。** チームでは git で決定を共有します。ホスト型の同期、アカウント、remote MCP server はありません。
- **実際のチームでの実績はまだありません。** 公開している規模の数値は合成データによるものです。

### ドキュメント

- **使う:** [はじめに](docs/getting-started.md) · [Agent と MCP](docs/mcp.md) · [PR gate](docs/pr-gate.md) · [CLI](docs/cli-reference.md) · [API](docs/api-reference.md) · [運用](docs/operations.md)
- **理解する:** [アーキテクチャ](docs/architecture.md) · [決定のライフサイクル](docs/decision-lifecycle.md) · [Evidence package](docs/evidence-packages.md) · [ロードマップ](docs/roadmap.md)
- **プロジェクト:** [v2.14.0 リリースノート](docs/releases/v2.14.0.md) · [Changelog](CHANGELOG.md) · [OpenAI plugin の記録](docs/submission/openai-plugin.md) · [Contributing](CONTRIBUTING.md) · [サポート](SUPPORT.md) · [セキュリティ](SECURITY.md) · [プライバシー](PRIVACY.md) · [利用規約](TERMS.md)

[Apache License 2.0](LICENSE) で公開しています。
