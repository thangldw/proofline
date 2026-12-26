# Claude plugin record

Observation date: 2026-12-26

## English

- Listing: [ADRLock](https://claude.ai/customize/plugins/id/87702238-1270-4f5a-a18d-3a58116be968%40anthropic-plugin-directory?via=directory), version `1.1.0`, commit `5ba7901`, published 2026-12-26 for Claude Code, Cowork and the Claude apps.
- Source: `plugins/adrlock`. The directory follows `main`. Automatic publishing is off, so a new version needs a higher `version` in `plugin.json` and a click on Publish in the developer portal.
- Why not the full plugin: the directory accepts hooks and scripts only from Verified organizations, and a connector there already uses the name `proofline`.
- Version 1.0.0 was refused as needing a person's approval. The likely causes: it ran the `proofline` command and offered to install a git hook. Version 1.1.0 does neither: Claude reads the ADRs and checks changes with its own file tools, and cannot block a commit or push.
- Keep the folder to Markdown, JSON and images; a test checks this. Before a release run `claude plugin validate plugins/adrlock --profile directory --strict`.

Publication is external state, not a repository guarantee.

## Tiếng Việt

- Mục đăng: [ADRLock](https://claude.ai/customize/plugins/id/87702238-1270-4f5a-a18d-3a58116be968%40anthropic-plugin-directory?via=directory), version `1.1.0`, commit `5ba7901`, công khai ngày 2026-12-26 cho Claude Code, Cowork và các ứng dụng Claude.
- Nguồn: `plugins/adrlock`. Thư mục plugin theo dõi `main`. Tự xuất bản đang tắt, nên bản mới cần tăng `version` trong `plugin.json` và bấm Publish trên trang quản lý.
- Vì sao không đăng bản đầy đủ: thư mục chỉ nhận hook và script từ tổ chức Verified, và tên `proofline` đã thuộc về một connector khác ở đó.
- Bản 1.0.0 bị từ chối vì cần người duyệt. Nguyên nhân khả dĩ: bản đó chạy lệnh `proofline` và đề nghị cài git hook. Bản 1.1.0 bỏ cả hai: Claude tự đọc ADR và kiểm tra thay đổi bằng công cụ đọc file sẵn có, và không chặn được commit hay push.
- Chỉ để Markdown, JSON và ảnh trong thư mục này; có test kiểm tra. Trước khi ra bản mới, chạy `claude plugin validate plugins/adrlock --profile directory --strict`.

Việc công khai là trạng thái bên ngoài, không phải bảo đảm của repository.

## 日本語

- 掲載: [ADRLock](https://claude.ai/customize/plugins/id/87702238-1270-4f5a-a18d-3a58116be968%40anthropic-plugin-directory?via=directory)、version `1.1.0`、commit `5ba7901`。2026-12-26 に Claude Code、Cowork、Claude アプリ向けに公開しました。
- ソース: `plugins/adrlock`。ディレクトリは `main` を追跡します。自動公開はオフなので、新しい版では `plugin.json` の `version` を上げ、管理ページで Publish を押します。
- 完全版を掲載しない理由: ディレクトリは Verified の組織からの hook と script だけを受け付け、`proofline` という名前は別の connector が使っています。
- 1.0.0 は人の承認が必要として拒否されました。`proofline` コマンドを実行し、git hook の導入を提案していたためと考えられます。1.1.0 はどちらも行いません。Claude が自身のファイルツールで ADR を読んで変更を確認し、commit や push は止められません。
- このフォルダーには Markdown、JSON、画像だけを置きます。テストで確認しています。公開前に `claude plugin validate plugins/adrlock --profile directory --strict` を実行します。

公開状態は外部の状態であり、リポジトリの保証ではありません。
