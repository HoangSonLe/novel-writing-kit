---
name: sang-tac-tieu-thuyet
description: >-
  Quy trình O(1) siêu tiết kiệm token để viết tiếp chương mới, kiểm định 14 cổng,
  đồng bộ Sổ Cái Nhất Quán / tiến độ và mở bộ tiểu thuyết mới trong Novel Writing Kit
  (các bộ truyện đặt dưới thư mục novels/). Kích hoạt ngay khi người dùng nhờ viết
  chương mới, viết tiếp truyện, chuốt/review chương, cập nhật Sổ Cái hoặc mở bộ mới.
---

# Skill — Sáng Tác Tiểu Thuyết O(1) (`sang-tac-tieu-thuyet`)

Skill điều phối quy trình viết truyện `O(1)` cho **Antigravity (`run_workflow`)** và chế độ dự phòng thủ công cho mọi AI Agent. Mọi luật chi tiết luôn lấy nguồn chuẩn tại `skills/` và `cam-nang/` trong repo, không nhân bản dài dòng tại đây.

> **Cài đặt vào Antigravity:** Chép thư mục `skills/antigravity/sang-tac-tieu-thuyet/` sang `~/.gemini/config/skills/sang-tac-tieu-thuyet/` (Windows: `%USERPROFILE%\.gemini\config\skills\sang-tac-tieu-thuyet\`).

---

## Chế Độ 1 — Viết / Viết Tiếp Chương Mới (Làn Nhanh `O(1)` Mặc Định)

Áp dụng khi người dùng **chỉ** yêu cầu viết hoặc viết tiếp chương mới cho bộ truyện đã có thư mục dự án trong `novels/<ten-bo>/`.

- **Làn nhanh:** **CẤM** đọc full `tien-do.json`, `story-bible.md`, `so-cai-nhat-quan.md`, `dan-khung-*.md`, hay full chương cũ.
- **Trên Antigravity (ưu tiên gọi thẳng `run_workflow`):**
  - `ScriptPath`: đường dẫn tới `write_chapter_workflow.py` (trong `~/.gemini/config/skills/sang-tac-tieu-thuyet/` hoặc `skills/antigravity/sang-tac-tieu-thuyet/` của repo)
  - `Args` (tùy chọn):
    - `project` *(string, tùy chọn)*: tên thư mục bộ truyện trong `novels/` hoặc đường dẫn tương đối/tuyệt đối. Bỏ trống sẽ tự chọn nếu `novels/` chỉ có đúng 1 bộ.
    - `count` *(int, mặc định `1`)*: số chương cần viết liên tiếp trong 1 lần chạy.
    - `next_chapter` *(int, tùy chọn)*: ép số chương bắt đầu (mặc định tự lấy chương mới nhất + 1).
    - `extra_notes` *(string, tùy chọn)*: ghi chú / yêu cầu riêng của tác giả cho chương sắp viết.
    - `fix_warnings` *(bool, mặc định `true`)*: có tự sửa luôn cảnh báo sau kiểm định 14 cổng hay không.
    - `max_fix_rounds` *(int, mặc định `2`)*: số vòng hậu kiểm sửa thêm tối đa sau lượt sửa gộp.
    - `pipeline` *(bool, mặc định `true`)*: bật gối đầu Pha 3 (Ch. N) song song Pha 1 (Ch. N+1) khi `count > 1`.
- **Luồng Vùng Xanh v2.0 (Zero-Quality-Loss Pipeline) bên trong `write_chapter_workflow.py`:**
  1. **Pha 0 (Python 0-token):** Chạy `tools/audit-novel-chapter.py --context-pack` lấy gói ngữ cảnh phẫu thuật (~9,5K–10K token) + nạp `skills/ban-loi-nong-o1.md` (~2,4K token).
  2. **Pha 1 (Writer · `inherit`):** Viết thẳng file `chuong/qX-cNN.md` chuẩn độ dài config + khối `## Continuity Delta`, giữ sạch 100% TTS/Lore/POV/Zero Idiot-Ball và tự rà 11 điểm Pha B.
  3. **Pha 2 + 2B Hợp Nhất (1 lần Audit JSON + 2 Critic song song + 1 lượt sửa gộp):**
     - Chạy 14 cổng `tools/audit-novel-chapter.py --chapter <file> --json` + Local Lint.
     - Chạy **song song** 2 Critic độc lập: `Critic-Logic` giữ nguyên **`inherit`** (soi POV/Tri thức P0, Hình học/Thời gian P0, Số học tồn kho P0, Zero Idiot-Ball & khớp Delta) `||` `Critic-Craft` trên **`flash`** (soi từ hiện đại lạc thời đại, thoại/xưng hô/ngoại hình, độ dài, *One-Time Exposition*, điểm dừng cứng).
     - Gom toàn bộ lỗi vào **đúng 1 lượt sửa duy nhất** của chính Writer, rồi hậu kiểm 0-token 14 cổng (tối đa `max_fix_rounds`). Nếu vẫn còn lỗi cứng → dừng, **không** chạy đồng bộ.
  4. **Pha 3 (Clerk · `flash` + Sync 0-token) & Gối Đầu khi `count > 1`:**
     - Khi `count > 1` và `pipeline=true`: ngay sau khi Ch. N chốt bản cuối, chạy **song song** Pha 3 của Ch. N (Clerk cập nhật `so-cai-nhat-quan.md` + `tools/sync-novel-chapter.py --skip-build`) `||` Pha 1 của Ch. N+1 (Writer nhận đủ 320 chữ đuôi thật + `Continuity Delta` thật của Ch. N). Trước khi Ch. N+1 vào Pha 2+2B, tự ghép lại Mục 3 (Sổ Cái hậu-Ch. N) & Mục 7 mới nhất.
     - Chương cuối batch chạy full `tools/sync-novel-chapter.py --audit-gate` (`--sync-check` + dashboard tùy chọn nếu cấu hình). Chạm mốc `milestoneChapters` → tự chạy thêm `--audit-outline`.

### Dự phòng thủ công (Claude Code / Cursor / Codex / CLI)

1. Chạy `py -3 tools/audit-novel-chapter.py --project novels/<ten-bo> --context-pack` và chỉ đọc `skills/ban-loi-nong-o1.md`.
2. Viết `chuong/qX-cNN.md`, chạy `py -3 tools/audit-novel-chapter.py --project novels/<ten-bo> --latest` và sửa sạch lỗi/cảnh báo.
3. Cập nhật `so-cai-nhat-quan.md` và chạy:
   `py -3 tools/sync-novel-chapter.py --project novels/<ten-bo> --latest --audit-gate --meta-json <patch.json> --extra-updated "so-cai-nhat-quan.md"`

---

## Chế Độ 2 — Sửa / Chuốt / Review Chương Cũ Hoặc Nhận Góp Ý Tác Giả

- **Rời làn nhanh:** Đọc `CLAUDE.md` trước khi làm (kích hoạt quy tắc *Nuôi Cẩm Nang Chung từ góp ý* nếu tác giả góp ý luật/văn phong).
- Sau khi sửa chương cũ, chạy `tools/audit-novel-chapter.py --project <bo> --chapter <file>` và `tools/sync-novel-chapter.py --project <bo> --chapter <file> --audit-gate`.

---

## Chế Độ 3 — Mở Bộ Truyện Mới Hoặc Tra Cứu Luật Đa Thể Loại

- Đọc `skills/sang-tac-va-bien-tap-tieu-thuyet.md` và `cam-nang/README.md`.
- Khởi tạo khung chuẩn `O(1)` (tự chép đủ 8 file mẫu từ `cam-nang/mau/`) bằng 1 lệnh:
  `py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --init-config --scaffold --preset <preset> --title "<Tên Truyện>"`
