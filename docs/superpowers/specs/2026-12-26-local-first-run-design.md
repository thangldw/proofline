# Thiết kế bước 1: cài xong là agent bị chặn đúng chỗ

Trạng thái: đã duyệt và triển khai trên branch `feat/local-first-run`. Ngày: 2026-12-26.

## Mục đích

Proofline giữ cho coding agent không làm trái những gì nhóm đã quyết. Bước này làm cho người dùng mới
thấy được điều đó ngay trong phiên đầu tiên, chỉ với máy của họ.

Người dùng yêu cầu: hướng tới ChatGPT và Claude; không có tiền cho tên miền hay hosting; chạy trên
máy người dùng. Đối tượng (nhóm kỹ sư nhỏ dùng coding agent) là giả định của người thiết kế.

## Hiện trạng (chạy thử trên repo tạm, 2026-12-26)

- Repo có ADR chuẩn "Accepted: Use PostgreSQL. Do not use MongoDB". Sau `init` và `sync .`,
  `why postgres` không tìm thấy gì, và hook im lặng khi `pymongo` được thêm.
- Sau `import-adr` và `sync` lần nữa, `why` tìm thấy, nhưng hook vẫn im lặng.
- Chỉ khi tự viết `Enforce: forbid "pymongo" in pyproject.toml` rồi `sync`, hook mới chặn.
- `import-adr` tạo bản sao và trích dẫn vào bản sao, nên sửa ADR gốc không làm trích dẫn stale.
- Hook im lặng khi chưa cài CLI, nên người dùng không biết là nó chưa hoạt động.
- Hook chỉ hiểu `Edit`, `Write`, `MultiEdit`. Codex dùng `apply_patch`, payload nằm ở
  `tool_input.command`.

## Mục tiêu

1. Trong repo có ADR, một lệnh trong chat đưa người dùng từ "vừa cài" tới một luật đang hoạt động.
2. Người dùng thấy bằng chứng luật chặn được, mà file thật không bị sửa.
3. Cùng trải nghiệm trên Claude Code và Codex.
4. Đồng đội clone repo có cùng quyết định, vì quyết định nằm trong Git.

## Không làm

- Server từ xa, tài khoản, telemetry, tên miền.
- Giao diện thẻ trong chat (MCP Apps): hỗ trợ cho server local còn chưa chắc chắn.
- Tự suy ra "lý do" của quyết định cũ. Không biết thì hỏi người dùng.

## Coi là thất bại nếu

- Agent tự duyệt quyết định mà người dùng không được hỏi.
- Hook chặn nhầm nhiều đến mức người dùng tắt nó.
- `setup` sửa ADR hay code có sẵn mà không cho xem trước.

## Các hướng đã cân nhắc

- **A. Local hoàn toàn (đã chọn).** Không tốn phí hosting, riêng tư. Đổi lại không có app trên web.
- **B. Hosted đầy đủ.** Loại: cần tiền và vận hành.
- **C. Local kèm app từ xa mỏng.** Loại: vẫn cần server và tên miền.

## Trải nghiệm

    Bạn:    /proofline:setup
    Agent:  Tìm thấy 4 ADR, 3 đã duyệt. 1 cái có thể thành luật tự động:
              docs/adr/0001-postgres.md  "Không dùng MongoDB"
              Luật: forbid "pymongo" in pyproject.toml
              Code hiện tại: không vi phạm
            Thêm luật này vào ADR?
    Bạn:    Có
    Agent:  Đã thêm. Thử: nếu pyproject.toml có thêm "pymongo" -> BỊ CHẶN.

Repo không có ADR: agent đưa tối đa 5 dependency hoặc file hạ tầng đáng ghi lại, hỏi lý do của từng
cái người dùng chọn, rồi soạn bản nháp.

## Các phần cần làm

1. **Đọc ADR trực tiếp.** `sync` nhận ADR chuẩn (mục Status và Decision) và trích dẫn thẳng vào file
   gốc. Dùng lại quy tắc của `parse_adr`. File đã có dòng `Decision:` vẫn xử lý như cũ. Dòng
   `Enforce:` trong mục Decision phải nằm trong đoạn được trích dẫn. `import-adr` được giữ nguyên.
2. **`proofline setup --format json`.** Chạy `init`, tìm ADR, sync, trả về: quyết định tìm thấy, file
   bị bỏ qua kèm lý do, ứng viên chưa có quyết định. Chạy lại không tạo trùng.
3. **`proofline try-rule`.** Nhận một luật và một dòng thử. Báo luật có hợp lệ không, code hiện tại
   có vi phạm không, và dòng thử có bị chặn không. Không ghi vào repo.
4. **Skill `setup`.** Agent soạn luật từ ADR, kiểm tra bằng `try-rule`, hỏi người dùng, rồi mới sửa
   file và sync. Phần soạn luật dùng model người dùng đang chat; Proofline không gọi AI.
5. **Hook SessionStart.** Chưa có CLI: báo một câu kèm lệnh cài. Có database: sync lại các file quyết
   định để theo kịp `git pull`. Chưa setup mà có ADR: gợi ý `setup` một lần cho mỗi repo.
6. **Hỗ trợ Codex.** Lấy danh sách file và dòng thêm từ `apply_patch`. Phải ghi lại payload thật để
   làm fixture trước khi viết parser, vì tài liệu không mô tả đủ định dạng.

## Duyệt quyết định

Duyệt nghĩa là thay đổi có `Status: accepted` hoặc `Enforce:` nằm trong file của repo. Người dùng
thấy nó trong chat và trong git diff. Proofline không chứng minh được người bấm đồng ý là người thật;
tài liệu phải nói rõ điều này.

## Phân phối

| Nơi | Đưa được gì | Điều kiện |
|---|---|---|
| Thư mục plugin Claude | Skill; hook chỉ khi tổ chức đã được xác minh (quan sát lúc phát hành 2.11.1) | Repo GitHub public, gói Claude trả phí để nộp |
| Marketplace GitHub của repo | Skill và hook | Không |
| Thư mục công khai của OpenAI | Chỉ skill; hook không được phép, MCP local chỉ cho đối tác được duyệt | Xác minh danh tính |
| Cài tay vào Codex | Skill và hook | Người dùng phải tự tin cậy hook |

Vì vậy cần hai gói build từ cùng một nguồn: gói đầy đủ và gói OpenAI không có hook.

## Kiểm tra hoàn thành

- Test tự động cho đúng kịch bản ở phần Hiện trạng: ADR gốc, thêm luật, sync, hook chặn `pymongo`.
- Sửa ADR gốc làm trích dẫn chuyển sang cần xem lại.
- `setup` chạy hai lần cho cùng kết quả; `try-rule` không thay đổi file nào.
- Fixture từ phiên Claude Code thật và phiên Codex thật.
- Toàn bộ test hiện có vẫn qua.
- Thử tay với ít nhất 3 repo mã nguồn mở có ADR, ghi lại số luật đúng và số lần chặn nhầm.

## Để người làm tự quyết

Tên hàm, cách chia module, câu chữ thông báo, cách nhớ rằng gợi ý đã hiện.

## Nguồn

- https://developers.openai.com/plugins/build/plugins
- https://developers.openai.com/plugins/deploy/desktop-only
- https://learn.chatgpt.com/docs/hooks (đọc qua bản tóm tắt)
- https://claude.com/docs/plugins/submit.md
- https://claude.com/docs/plugins/pre-submission-checklist.md
