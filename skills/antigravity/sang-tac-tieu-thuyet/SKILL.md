---
name: sang-tac-tieu-thuyet
description: >-
  Quy trình O(1) siêu tiết kiệm token để viết tiếp chương mới (cả truyện dài kỳ lẫn
  kho truyện sưu tầm mở / tuyển tập hồ sơ độc lập), kiểm định 14 cổng, đồng bộ
  Sổ Cái Nhất Quán / tiến độ và mở bộ tiểu thuyết mới trong Novel Writing Kit.
  Kích hoạt ngay khi người dùng nhờ viết chương mới, viết hồ sơ mới, viết tiếp truyện,
  chuốt/review chương, cập nhật Sổ Cái hoặc mở bộ mới.
---

# Skill — Sáng Tác Tiểu Thuyết O(1) (`sang-tac-tieu-thuyet`)

Skill điều phối quy trình viết truyện `O(1)` cho **Antigravity (`run_workflow`)** và chế độ dự phòng thủ công cho mọi AI Agent. Mọi luật chi tiết luôn lấy nguồn chuẩn tại `skills/` và `cam-nang/` trong repo, không nhân bản dài dòng tại đây.

> **Cài đặt vào Antigravity:** Chép thư mục `skills/antigravity/sang-tac-tieu-thuyet/` sang `~/.gemini/config/skills/sang-tac-tieu-thuyet/` (Windows: `%USERPROFILE%\.gemini\config\skills\sang-tac-tieu-thuyet\`).

---

## Chế Độ 1A — Viết / Viết Tiếp Chương Truyện Dài Kỳ (Làn Nhanh `O(1)` Mặc Định)

Áp dụng cho **truyện dài kỳ tuyến tính** (huyền huyễn, quỷ bí, sci-fi, đô thị, trinh thám nối chương liên tục).

- **Làn nhanh:** **CẤM** đọc full `tien-do.json`, `story-bible.md`, `so-cai-nhat-quan.md`, `dan-khung-*.md`, hay full chương cũ.
- **Trên Antigravity (ưu tiên gọi thẳng `run_workflow`):**
  - `ScriptPath`: đường dẫn tới `write_chapter_workflow.py` (trong `~/.gemini/config/skills/sang-tac-tieu-thuyet/` hoặc `skills/antigravity/sang-tac-tieu-thuyet/` của repo)
  - `Args` (tùy chọn):
    - `project` *(string, tùy chọn)*: tên thư mục bộ truyện hoặc đường dẫn tương đối/tuyệt đối. Bỏ trống sẽ tự chọn nếu chỉ có đúng 1 bộ.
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

---

## Chế Độ 1B — Viết Hồ Sơ / Truyện Ngắn Kho Sưu Tầm Mở (`write_anthology_workflow.py`)

Áp dụng cho **tuyển tập mở / kho hồ sơ độc lập** (*Anthology / Folklore Archive*: dị bản cổ tích, đồng dao/bài vè, truyền miệng đô thị, hồ sơ kỳ án đa thời đại có Khung Lưu Trữ 2 tầng: Tầng B = khung lưu trữ hiện tại, Tầng A = thân truyện độc lập nhiều thời đại).

- **Trên Antigravity (gọi thẳng `run_workflow`):**
  - `ScriptPath`: đường dẫn tới `write_anthology_workflow.py` (trong `~/.gemini/config/skills/sang-tac-tieu-thuyet/` hoặc `skills/antigravity/sang-tac-tieu-thuyet/` của repo)
  - `Args` (tùy chọn): giống `write_chapter_workflow.py` (`project`, `count`, `next_chapter`, `extra_notes`, `fix_warnings`, `max_fix_rounds`, `pipeline`) + thêm:
    - `framing_mode` *(string, mặc định `"auto"`)*: tự nhận diện từ dàn khung hoặc ép tường minh `"standalone"` *(Lời Dẫn + Thân Truyện + Lời Bạt)* | `"open"` *(Lời Dẫn + Phần 1)* | `"middle"` *(Thân Truyện thuần)* | `"close"` *(Phần Kết + Lời Bạt)*.
- **Điểm chuyên biệt của `write_anthology_workflow.py` v1.0:**
  1. **Tự dò đường dẫn đa repo & tự nhận diện khung 3 phần:** Tự động tìm `tools/` và file Bản lõi nóng O(1) từ thư mục dự án, tự nhận diện chương mở/giữa/khép hay hồ sơ độc lập 1 chương, tự nới trần chữ hợp lý cho hồ sơ 1 chương (bao gồm ~450 chữ Lời Dẫn + Lời Bạt).
  2. **Tôn trọng cấu hình ngôn ngữ & xưng hô của bộ:** Tự đọc `pronouns.forbidRuralKinship` và miễn trừ từ hiện đại cho `trinh-tham-kinh-di` / `do-thi-viet-nam` / `sci-fi`, đồng thời khóa chặt **xác thực thời đại Tầng A** (cấm đồ công nghệ đi trước năm của Hồ Sơ) và **chống trượt đại từ hội thoại**.
  3. **2 Critic Anthology song song:**
     - `Critic-Logic` (`inherit`): soi xác thực thời đại Tầng A & mốc đơn điệu Tầng B, kỷ luật *Mystery Folklore* (cấm giảng luật siêu nhiên/trùm cuối), *Plot Twist Cameo* gọn lạnh (không chất đống lời nguyền lên Main), cách ly POV & Cross-Links mờ ảo.
     - `Critic-Craft` (`flash`): soi cấu trúc khung `>` & `* * *`, vệ sinh TTS (cấm `,”`, cấm từ láy vấp TTS), phân hóa giọng kể Tầng B / Tầng A, không khí dân gian–tâm lý (Zero Jumpscare/Slop).
  4. **Anthology Clerk (`flash`):** Cập nhật đúng các bảng lưu trữ (trạng thái Tầng B, số Hồ Sơ/Di Chứng/Dư âm, Dòng thời gian 2 tầng, trạng thái Cross-Links) và tự đánh dấu `milestoneUpdates` khi khép trọn Hồ Sơ.

---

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
