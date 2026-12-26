# Release process

## English

### Qualification

Choose a new version; published artifacts are immutable. Align Python, runtime, web, desktop, Tauri/Cargo, lockfile, and plugin manifest versions. Add a dated `CHANGELOG.md` heading and `docs/releases/vVERSION.md`, then run:

```bash
make test
make check
make verify-package-conformance
npm run test:e2e
make audit
.venv/bin/python scripts/release_check.py --tag vVERSION
```

Build wheel and sdist from the exact clean commit, inspect both with `scripts/verify_release_artifacts.py`, and record SHA-256 digests. Do not qualify from an uncommitted tree.

### Publication

Publishing runs from the maintainer's machine with `scripts/release_local.sh vVERSION`. The project-scoped PyPI token stays in the operating-system keyring, never in the repository. Publish the exact qualified wheel/sdist, wait for both public digests, install `proofline-evidence==VERSION` without cache in a fresh environment, and run the stale-decision smoke. Create the Git tag and GitHub release only after PyPI verification.

Plugin submission is a separate external workflow. Rebuild and inspect the skills-only bundle, run bundle conformance in a clean directory, update dated submission evidence, and submit the new immutable plugin version. Never claim approval or publication until observed externally. A remote MCP connector requires a separate hosted-security design and is not part of this release path.

### Current release

Observed 2026-12-26: PyPI and GitHub Releases report 2.12.0 (wheel SHA-256 `392868407d0e323775d20747712671f8336b3a1e450450ba254caf35aae4831c`, sdist `50d3bc232c4a4ff83c3f7a9c394dcbe1cdecbeb2f5ec71b5946e3dd8baebc066`, tag `v2.12.0` at `2769735`). The OpenAI plugin portal reported 2.11.0 as published on 2026-11-22; no 2.12.0 submission is recorded. The Claude plugin is distributed through the GitHub marketplace. GitHub keeps only the latest release; older versions stay on PyPI.

## Tiếng Việt

### Qualification

Chọn version mới; artifact đã publish là immutable. Đồng bộ version Python, runtime, web, desktop, Tauri/Cargo, lockfile và plugin manifest. Thêm heading có ngày trong `CHANGELOG.md` cùng `docs/releases/vVERSION.md`, rồi chạy:

```bash
make test
make check
make verify-package-conformance
npm run test:e2e
make audit
.venv/bin/python scripts/release_check.py --tag vVERSION
```

Build wheel và sdist từ đúng clean commit, inspect cả hai bằng `scripts/verify_release_artifacts.py` và ghi SHA-256 digest. Không qualification từ uncommitted tree.

### Publication

Việc publish chạy từ máy của maintainer bằng `scripts/release_local.sh vVERSION`. Token PyPI riêng cho project nằm trong keyring của hệ điều hành, không bao giờ nằm trong repository. Publish đúng wheel/sdist đã qualified, chờ đủ hai public digest, cài `proofline-evidence==VERSION` không cache trong fresh environment và chạy stale-decision smoke. Chỉ tạo Git tag và GitHub release sau khi verify PyPI.

Plugin submission là external workflow riêng. Rebuild và inspect skills-only bundle, chạy bundle conformance trong clean directory, cập nhật dated submission evidence và submit immutable plugin version mới. Không claim approval hoặc publication trước khi quan sát bên ngoài. Remote MCP connector cần hosted-security design riêng và không thuộc release path này.

### Release hiện tại

Quan sát 2026-12-26: PyPI và GitHub Releases báo 2.12.0 (SHA-256 wheel `392868407d0e323775d20747712671f8336b3a1e450450ba254caf35aae4831c`, sdist `50d3bc232c4a4ff83c3f7a9c394dcbe1cdecbeb2f5ec71b5946e3dd8baebc066`, tag `v2.12.0` tại `2769735`). Portal plugin OpenAI báo 2.11.0 đã publish ngày 2026-11-22; chưa ghi nhận việc gửi 2.12.0. Claude plugin phân phối qua GitHub marketplace. GitHub chỉ giữ release mới nhất; các version cũ vẫn ở trên PyPI.

## 日本語

### Qualification

新 version を選びます。公開済み artifact は immutable です。Python、runtime、web、desktop、Tauri/Cargo、lockfile、plugin manifest の version を揃え、`CHANGELOG.md` に日付付き heading、`docs/releases/vVERSION.md` を追加して実行します。

```bash
make test
make check
make verify-package-conformance
npm run test:e2e
make audit
.venv/bin/python scripts/release_check.py --tag vVERSION
```

正確な clean commit から wheel/sdist を build し、`scripts/verify_release_artifacts.py` で両方を検査し、SHA-256 digest を記録します。Uncommitted tree から qualification しません。

### Publication

公開は maintainer の machine で `scripts/release_local.sh vVERSION` を実行して行います。Project 専用の PyPI token は OS の keyring に置き、repository には置きません。Qualified wheel/sdist だけを publish し、両 public digest を待ち、fresh environment に cache なしで `proofline-evidence==VERSION` を install して stale-decision smoke を実行します。PyPI verification 後にだけ Git tag と GitHub release を作ります。

Plugin submission は別の external workflow です。Skills-only bundle を再 build/inspect し、clean directory で bundle conformance を実行し、dated submission evidence を更新して新 immutable plugin version を submit します。外部観測前に approval/publication を claim しません。Remote MCP connector には別の hosted-security design が必要で、この release path には含みません。

### Current release

2026-12-26 の観測: PyPI と GitHub Releases は 2.12.0 を報告しています (wheel SHA-256 `392868407d0e323775d20747712671f8336b3a1e450450ba254caf35aae4831c`、sdist `50d3bc232c4a4ff83c3f7a9c394dcbe1cdecbeb2f5ec71b5946e3dd8baebc066`、tag `v2.12.0` は `2769735`)。OpenAI plugin portal は 2026-11-22 に 2.11.0 を published と報告しました。2.12.0 の提出は記録されていません。Claude plugin は GitHub marketplace で配布します。GitHub には最新の release だけを残し、以前の version は PyPI にあります。
