# Proofline

**Stop coding agents from breaking what your team already decided.**

[![PyPI](https://img.shields.io/pypi/v/proofline-evidence)](https://pypi.org/project/proofline-evidence/)
[![Python](https://img.shields.io/pypi/pyversions/proofline-evidence)](https://pypi.org/project/proofline-evidence/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

[English](#english) · [Tiếng Việt](#tiếng-việt) · [日本語](#日本語)

![A decision to use only PostgreSQL has the rule "forbid dependency pymongo". An edit adds pymongo to pyproject.toml, and Proofline answers: refused, nothing was written.](https://raw.githubusercontent.com/thangldw/proofline/main/docs/images/refused-edit.webp)

## English

Your decision records (ADRs) say "PostgreSQL only". Next week an agent adds MongoDB, because it never read them. Proofline turns those records into rules you agree to, and refuses an edit that breaks one before it is written.

It runs on your computer. There is no account, no server and no AI provider to set up.

### Start

You need Python 3.11 or newer. In a terminal:

```bash
pipx install proofline-evidence
```

In Claude Code, inside your repository, one line at a time:

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
/proofline:setup
```

Setup reads your ADRs, drafts a few rules, tests them, and adds only the ones you accept. If you have no ADRs, it asks about the choices your code already shows and drafts the first ones with you.

| You use | What you get |
| --- | --- |
| Claude Code | Setup in chat, and edits refused before they are written |
| Codex | The same: `codex plugin marketplace add thangldw/proofline`, `codex plugin add proofline@proofline`, then trust it with `/hooks` |
| Any other editor | A check before every push: `proofline setup`, then `proofline hook install --stage pre-push` |
| GitHub pull requests | The [PR gate](docs/pr-gate.md) |
| ChatGPT | [Skills](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa) that explain and check decisions; they cannot block edits |
| Claude apps and Cowork | [ADRLock](https://claude.ai/customize/plugins/id/87702238-1270-4f5a-a18d-3a58116be968%40anthropic-plugin-directory?via=directory), a separate plugin with nothing else to install: Claude reads your ADRs and checks changes against the same rules; it cannot block edits |

### Write a rule

A rule is one line in the ADR it belongs to, so your team reviews it together with the decision:

| Rule | Meaning |
| --- | --- |
| `Enforce: forbid dependency pymongo` | No manifest may declare this package |
| `Enforce: forbid import requests in src/core/**/*.py` | These Python files may not import this module |
| `Enforce: forbid "verify=False" in src/**/*.py` | These files may not contain this text |
| `Enforce: require "import structlog" in src/**/*.py` | At least one of these files must contain this text |
| `Enforce: require file docs/runbook.md` | This file must exist |

Try one first. This changes nothing:

```bash
proofline try-rule 'forbid dependency pymongo' --line '"pymongo>=4",'
```

To retire a rule, replace the ADR or remove the line.

### Find out why, and what is out of date

Proofline binds decisions to immutable source versions and exact citation spans. When a cited requirement changes, it marks the decision for review and shows the transitive impact on decisions that build on it.

| Question | Command |
| --- | --- |
| Why was it built this way? | `proofline why "why PostgreSQL?"` |
| Which decisions rest on changed evidence? | `proofline check-decisions` |
| Does today's code break a rule? | `proofline check-enforcement` |
| What does this branch add without a decision? | `proofline find-undocumented --base main` |
| Can I run all three checks at once? | `proofline gate` |
| Can I share the state of our decisions? | `proofline report --output report.html` |

To see it on sample data without installing, use [uv](https://docs.astral.sh/uv/): `uvx --from proofline-evidence proofline demo stale-decision`. The [CLI reference](docs/cli-reference.md) lists everything else.

### Know the limits

- **Rules match names and text, not meaning.** Forbidding `pymongo` does not catch `motor`.
- **`forbid dependency`** reads `pyproject.toml`, `requirements*.txt`, `package.json`, `Cargo.toml` and `go.mod`. **`forbid import`** reads Python only.
- **A rule in quotes matches any text.** `forbid "express"` also stops `@nestjs/platform-express`. On public commits, 78% of refusals by such npm rules were wrong; rules by name had none ([data and limits](evals/benchmarks/rule-precision-v1.json)).
- **Approval is a line in a file.** Proofline cannot prove that a person agreed to it, so review ADR changes like code.
- **It is for one local user.** Teams share decisions through git; there is no hosted sync.
- **There is no evidence yet from a real team**, and Windows and Linux are not tested for current releases.

### Documentation

- **Use:** [Getting started](docs/getting-started.md) · [Agents and MCP](docs/mcp.md) · [PR gate](docs/pr-gate.md) · [CLI](docs/cli-reference.md) · [API](docs/api-reference.md) · [Operations](docs/operations.md)
- **Understand:** [Architecture](docs/architecture.md) · [Decision lifecycle](docs/decision-lifecycle.md) · [Evidence packages](docs/evidence-packages.md) · [Roadmap](docs/roadmap.md)
- **Project:** [v2.14.0 release notes](docs/releases/v2.14.0.md) · [Changelog](CHANGELOG.md) · [OpenAI plugin record](docs/submission/openai-plugin.md) · [Claude plugin record](docs/submission/claude-plugin.md) · [Contributing](CONTRIBUTING.md) · [Support](SUPPORT.md) · [Security](SECURITY.md) · [Privacy](PRIVACY.md) · [Terms](TERMS.md)

The PyPI distribution is `proofline-evidence`; the installed CLI and Python package are `proofline`. Licensed under the [Apache License 2.0](LICENSE).

## Tiếng Việt

Tài liệu quyết định kỹ thuật (ADR) của bạn ghi "chỉ dùng PostgreSQL". Tuần sau agent thêm MongoDB vì chưa từng đọc nó. Proofline biến các tài liệu đó thành luật mà bạn đồng ý, và từ chối lần sửa vi phạm trước khi file được ghi.

Mọi thứ chạy trên máy bạn. Không cần tài khoản, máy chủ hay nhà cung cấp AI.

### Bắt đầu

Bạn cần Python 3.11 trở lên. Trong terminal:

```bash
pipx install proofline-evidence
```

Trong Claude Code, mở tại repository của bạn, gõ từng dòng:

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
/proofline:setup
```

Setup đọc ADR, soạn vài luật, chạy thử và chỉ thêm luật bạn đồng ý. Nếu chưa có ADR, nó hỏi về những lựa chọn đã thấy trong code rồi soạn những ADR đầu tiên cùng bạn.

| Bạn dùng | Bạn có |
| --- | --- |
| Claude Code | Setup trong chat, và lần sửa vi phạm bị từ chối trước khi ghi |
| Codex | Tương tự: `codex plugin marketplace add thangldw/proofline`, `codex plugin add proofline@proofline`, rồi cho phép bằng `/hooks` |
| Trình soạn thảo khác | Kiểm tra trước mỗi lần push: `proofline setup`, rồi `proofline hook install --stage pre-push` |
| Pull request trên GitHub | [PR gate](docs/pr-gate.md) |
| ChatGPT | [Skill](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa) giải thích và kiểm tra quyết định; không chặn được chỉnh sửa |
| Ứng dụng Claude và Cowork | [ADRLock](https://claude.ai/customize/plugins/id/87702238-1270-4f5a-a18d-3a58116be968%40anthropic-plugin-directory?via=directory), một plugin riêng, không cần cài gì thêm: Claude đọc ADR và đối chiếu thay đổi với cùng các luật đó; không chặn được chỉnh sửa |

### Viết luật

Luật là một dòng nằm ngay trong ADR của nó, nên team review luật cùng lúc với quyết định:

| Luật | Ý nghĩa |
| --- | --- |
| `Enforce: forbid dependency pymongo` | Không file khai báo thư viện nào được có gói này |
| `Enforce: forbid import requests in src/core/**/*.py` | Các file Python này không được import module này |
| `Enforce: forbid "verify=False" in src/**/*.py` | Các file này không được chứa đoạn chữ này |
| `Enforce: require "import structlog" in src/**/*.py` | Ít nhất một trong các file này phải chứa đoạn chữ này |
| `Enforce: require file docs/runbook.md` | File này phải tồn tại |

Hãy chạy thử trước. Lệnh này không thay đổi gì:

```bash
proofline try-rule 'forbid dependency pymongo' --line '"pymongo>=4",'
```

Muốn bỏ một luật, hãy thay ADR bằng bản mới hoặc xoá dòng đó.

### Biết lý do, và biết điều gì đã lỗi thời

Proofline gắn mỗi quyết định với đúng phiên bản và đúng đoạn của tài liệu nguồn. Khi yêu cầu được trích dẫn thay đổi, quyết định được đánh dấu cần xem lại, kèm những quyết định khác bị ảnh hưởng theo.

| Câu hỏi | Lệnh |
| --- | --- |
| Vì sao lại xây dựng như vậy? | `proofline why "why PostgreSQL?"` |
| Quyết định nào dựa trên tài liệu đã đổi? | `proofline check-decisions` |
| Code hiện tại có phá luật nào không? | `proofline check-enforcement` |
| Nhánh này thêm gì mà chưa có quyết định? | `proofline find-undocumented --base main` |
| Chạy cả ba kiểm tra cùng lúc? | `proofline gate` |
| Chia sẻ tình trạng các quyết định? | `proofline report --output report.html` |

Muốn xem trên dữ liệu mẫu mà không cần cài, dùng [uv](https://docs.astral.sh/uv/): `uvx --from proofline-evidence proofline demo stale-decision`. [Tài liệu CLI](docs/cli-reference.md) liệt kê mọi lệnh khác.

### Giới hạn cần biết

- **Luật so khớp tên và chữ, không hiểu nghĩa.** Cấm `pymongo` không bắt được `motor`.
- **`forbid dependency`** đọc `pyproject.toml`, `requirements*.txt`, `package.json`, `Cargo.toml` và `go.mod`. **`forbid import`** chỉ đọc Python.
- **Luật có dấu nháy khớp mọi đoạn chữ.** `forbid "express"` chặn luôn `@nestjs/platform-express`. Trên các commit công khai, 78% số lần chặn của luật npm kiểu này là nhầm; luật theo tên không nhầm lần nào ([số liệu và giới hạn](evals/benchmarks/rule-precision-v1.json)).
- **Duyệt chỉ là một dòng trong file.** Proofline không chứng minh được đó là người thật đồng ý, nên hãy review thay đổi ADR như code.
- **Dành cho một người dùng trên máy.** Team chia sẻ quyết định qua git; không có đồng bộ qua máy chủ.
- **Chưa có số liệu từ một team thật**, và các bản hiện tại chưa được thử trên Windows và Linux.

### Tài liệu

- **Sử dụng:** [Bắt đầu](docs/getting-started.md) · [Agent và MCP](docs/mcp.md) · [PR gate](docs/pr-gate.md) · [CLI](docs/cli-reference.md) · [API](docs/api-reference.md) · [Vận hành](docs/operations.md)
- **Tìm hiểu:** [Kiến trúc](docs/architecture.md) · [Vòng đời quyết định](docs/decision-lifecycle.md) · [Evidence package](docs/evidence-packages.md) · [Lộ trình](docs/roadmap.md)
- **Dự án:** [Ghi chú phát hành v2.14.0](docs/releases/v2.14.0.md) · [Changelog](CHANGELOG.md) · [Hồ sơ plugin OpenAI](docs/submission/openai-plugin.md) · [Hồ sơ plugin Claude](docs/submission/claude-plugin.md) · [Đóng góp](CONTRIBUTING.md) · [Hỗ trợ](SUPPORT.md) · [Bảo mật](SECURITY.md) · [Quyền riêng tư](PRIVACY.md) · [Điều khoản](TERMS.md)

Tên gói trên PyPI là `proofline-evidence`; lệnh và package Python là `proofline`. Giấy phép [Apache License 2.0](LICENSE).

## 日本語

ADR(技術的な決定の記録)には「PostgreSQL だけを使う」とあります。翌週、それを読んでいないエージェントが MongoDB を追加します。Proofline は ADR を、あなたが同意したルールに変え、違反する編集を書き込み前に拒否します。

すべて自分の PC で動きます。アカウント、サーバー、AI プロバイダーは不要です。

### はじめる

Python 3.11 以降が必要です。ターミナルで:

```bash
pipx install proofline-evidence
```

リポジトリで Claude Code を開き、1 行ずつ入力します:

```text
/plugin marketplace add thangldw/proofline
/plugin install proofline@proofline
/proofline:setup
```

Setup は ADR を読み、いくつかのルールを下書きして試し、同意したものだけを追加します。ADR がない場合は、コードから分かる選択について質問し、最初の ADR を一緒に下書きします。

| 使うもの | できること |
| --- | --- |
| Claude Code | チャットでの設定と、書き込み前の編集拒否 |
| Codex | 同じ機能: `codex plugin marketplace add thangldw/proofline`、`codex plugin add proofline@proofline` のあと `/hooks` で許可 |
| その他のエディター | push のたびに検査: `proofline setup` のあと `proofline hook install --stage pre-push` |
| GitHub の pull request | [PR gate](docs/pr-gate.md) |
| ChatGPT | 決定の説明と確認をする [skill](https://chatgpt.com/plugins/plugins_6a6efdf2ccbc81919ebb4cb01805ebaa)。編集は止められません |
| Claude アプリと Cowork | [ADRLock](https://claude.ai/customize/plugins/id/87702238-1270-4f5a-a18d-3a58116be968%40anthropic-plugin-directory?via=directory)。ほかに何もインストールしない別のプラグインで、Claude が ADR を読み、同じルールで変更を確認します。編集は止められません |

### ルールを書く

ルールは ADR の中の 1 行なので、決定と一緒にレビューできます:

| ルール | 意味 |
| --- | --- |
| `Enforce: forbid dependency pymongo` | どの依存定義ファイルにもこの package を書けない |
| `Enforce: forbid import requests in src/core/**/*.py` | これらの Python ファイルはこの module を import できない |
| `Enforce: forbid "verify=False" in src/**/*.py` | これらのファイルにこの文字列を書けない |
| `Enforce: require "import structlog" in src/**/*.py` | これらのファイルの少なくとも 1 つにこの文字列が必要 |
| `Enforce: require file docs/runbook.md` | このファイルが必要 |

先に試せます。何も変更しません:

```bash
proofline try-rule 'forbid dependency pymongo' --line '"pymongo>=4",'
```

ルールをやめるには、ADR を新しいものに置き換えるか、その行を削除します。

### 理由と、古くなった決定を知る

Proofline は決定を、元の資料の特定の version と引用箇所に結び付けます。引用した要件が変わると、その決定を要確認とし、それに基づく他の決定への影響も示します。

| 知りたいこと | コマンド |
| --- | --- |
| なぜこの作りなのか | `proofline why "why PostgreSQL?"` |
| 根拠が変わった決定はどれか | `proofline check-decisions` |
| 今のコードはルールに違反していないか | `proofline check-enforcement` |
| このブランチが決定なしで追加したものは | `proofline find-undocumented --base main` |
| 3 つの検査をまとめて行うには | `proofline gate` |
| 決定の状態を共有するには | `proofline report --output report.html` |

Install せずにサンプルデータで試すには [uv](https://docs.astral.sh/uv/) を使います: `uvx --from proofline-evidence proofline demo stale-decision`。その他のコマンドは [CLI リファレンス](docs/cli-reference.md) にあります。

### 限界

- **ルールは名前と文字列の一致であり、意味は見ません。** `pymongo` を禁止しても `motor` は検出しません。
- **`forbid dependency`** は `pyproject.toml`、`requirements*.txt`、`package.json`、`Cargo.toml`、`go.mod` を読みます。**`forbid import`** は Python だけを読みます。
- **引用符付きのルールは任意の文字列に一致します。** `forbid "express"` は `@nestjs/platform-express` も拒否します。公開 commit では、この形の npm ルールによる拒否の 78% が誤りで、名前のルールでは誤りがありませんでした ([データと限界](evals/benchmarks/rule-precision-v1.json))。
- **承認はファイルの 1 行にすぎません。** 人が同意したことは証明できないため、ADR の変更はコードと同じようにレビューしてください。
- **1 人のローカルユーザー向けです。** チームでは git で決定を共有します。サーバー経由の同期はありません。
- **実際のチームでの実績データはまだありません。** 現在の release は Windows と Linux で試していません。

### ドキュメント

- **使う:** [はじめに](docs/getting-started.md) · [エージェントと MCP](docs/mcp.md) · [PR gate](docs/pr-gate.md) · [CLI](docs/cli-reference.md) · [API](docs/api-reference.md) · [運用](docs/operations.md)
- **理解する:** [アーキテクチャ](docs/architecture.md) · [決定のライフサイクル](docs/decision-lifecycle.md) · [Evidence package](docs/evidence-packages.md) · [ロードマップ](docs/roadmap.md)
- **プロジェクト:** [v2.14.0 リリースノート](docs/releases/v2.14.0.md) · [Changelog](CHANGELOG.md) · [OpenAI plugin の記録](docs/submission/openai-plugin.md) · [Claude plugin の記録](docs/submission/claude-plugin.md) · [Contributing](CONTRIBUTING.md) · [サポート](SUPPORT.md) · [セキュリティ](SECURITY.md) · [プライバシー](PRIVACY.md) · [利用規約](TERMS.md)

PyPI の配布名は `proofline-evidence`、CLI と Python package の名前は `proofline` です。[Apache License 2.0](LICENSE) で提供します。
