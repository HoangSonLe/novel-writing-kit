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
    - `skip_dialogue_polish` *(bool, mặc định `false`)*: chạy **PA1 Chuốt Thoại** (`tools/polish-dialogue-hybrid.py`) khóa cứng span `“...”` (0% trộn giọng văn kể) cho **Claude Opus** (`--model opus --effort high` hoặc Opus native) chuốt riêng thoại + **Gemini High Diff-Guard** duyệt `KEEP_CLAUDE | MERGE | KEEP_OLD` theo 3 lỗi cứng ngay trước hậu kiểm 14 cổng.
- **Luồng Vùng Xanh v2.0 (Zero-Quality-Loss Pipeline) bên trong `write_chapter_workflow.py`:**
  1. **Pha 0 (Python 0-token):** Chạy `tools/audit-novel-chapter.py --context-pack` lấy gói ngữ cảnh phẫu thuật (~9,5K–10K token, **luôn nạp 100% `### 3B. Bảng Trigger Phe Phái Đang Mở`** không lọc nhân vật) + nạp `skills/ban-loi-nong-o1.md` (~2,4K token).
  2. **Pha 1 (Writer · `inherit`):** Viết thẳng file `chuong/qX-cNN.md` chuẩn độ dài config + khối `## Continuity Delta`, giữ sạch 100% TTS/Lore/POV/Zero Idiot-Ball và tự rà 11 điểm Pha B.
  3. **Pha 2 + 2B Hợp Nhất (1 lần Audit JSON + 2 Critic song song + 1 lượt sửa gộp):**
     - Chạy 14 cổng `tools/audit-novel-chapter.py --chapter <file> --json` + Local Lint.
     - Chạy **song song** 2 Critic độc lập đều trên **`inherit`** (bỏ hẳn `flash`): `Critic-Logic` (soi POV/Tri thức P0, Hình học/Thời gian P0, Số học tồn kho P0, **Trigger Đa Phe / Chống Bẫy Hổ Giấy P0**, Zero Idiot-Ball & khớp Delta) `||` `Critic-Craft` (soi từ hiện đại lạc thời đại, thoại/xưng hô/ngoại hình, độ dài, *One-Time Exposition*, điểm dừng cứng).
     - Gom toàn bộ lỗi vào **đúng 1 lượt sửa duy nhất** của chính Writer, rồi hậu kiểm 0-token 14 cổng (tối đa `max_fix_rounds`). Nếu vẫn còn lỗi cứng → dừng, **không** chạy đồng bộ.
  4. **Pha 3 (Clerk · `inherit` + Sync 0-token) & Gối Đầu khi `count > 1`:**
     - Khi `count > 1` và `pipeline=true`: ngay sau khi Ch. N chốt bản cuối, chạy **song song** Pha 3 của Ch. N (Clerk cập nhật `so-cai-nhat-quan.md` + `tools/sync-novel-chapter.py --skip-build`) `||` Pha 1 của Ch. N+1 (Writer nhận đủ 320 chữ đuôi thật + `Continuity Delta` thật của Ch. N). Trước khi Ch. N+1 vào Pha 2+2B, tự ghép lại Mục 3 (Sổ Cái hậu-Ch. N) & Mục 7 mới nhất.
     - Chương cuối batch chạy full `tools/sync-novel-chapter.py --audit-gate` (`--sync-check` + dashboard tùy chọn nếu cấu hình). Chạm mốc `milestoneChapters` → tự chạy thêm `--audit-outline`.

---

## Chế Độ 1B — Viết Hồ Sơ / Truyện Ngắn Kho Sưu Tầm Mở (`write_anthology_workflow.py` v2.0)

Áp dụng cho **tuyển tập mở / kho hồ sơ độc lập** (*Anthology / Folklore Archive*: dị bản cổ tích, đồng dao/bài vè, truyền miệng đô thị, hồ sơ kỳ án đa thời đại có Khung Lưu Trữ 2 tầng: Tầng B = khung lưu trữ hiện tại, Tầng A = thân truyện độc lập nhiều thời đại).

- **Trên Antigravity (gọi thẳng `run_workflow`):**
  - `ScriptPath`: đường dẫn tới `write_anthology_workflow.py` (trong `~/.gemini/config/skills/sang-tac-tieu-thuyet/` hoặc `skills/antigravity/sang-tac-tieu-thuyet/` của repo)
  - `Args` (tùy chọn): giống `write_chapter_workflow.py` (`project`, `count`, `next_chapter`, `extra_notes`, `fix_warnings`, `max_fix_rounds`, `pipeline`) + thêm:
    - `chapters` *(list[int] hoặc chuỗi `"3,4,5,6"`, tùy chọn)*: chọn tường minh danh sách chương / nhiều Hồ Sơ độc lập cần viết trong cùng 1 batch.
    - `fanout` *(bool, mặc định `true`)*: bật chế độ **Fan-Out / Serial-Merge** khi batch chứa `>= 2` Hồ Sơ độc lập (`false` để ép chạy tuần tự/gối đầu từng chương).
    - `max_parallel_dossiers` *(int, mặc định `4`)*: số Hồ Sơ tối đa chạy song song mỗi đợt Fan-Out.
    - `framing_mode` *(string, mặc định `"auto"`)*: tự nhận diện từ dàn khung hoặc ép tường minh `"standalone"` *(Lời Dẫn + Thân Truyện + Lời Bạt)* | `"open"` *(Lời Dẫn + Phần 1)* | `"middle"` *(Thân Truyện thuần)* | `"close"` *(Phần Kết + Lời Bạt)* khi viết 1 chương.
- **Kiến trúc `write_anthology_workflow.py` v2.0 (Fan-Out / Serial-Merge):**
  1. **Pha 0 đồng bộ trước khi rẽ nhánh:** Tự dò đường dẫn đa-layout 0-hardcode, nạp sạch `--context-pack` cho từng chương, tự nhận diện khung 3 phần (cắt sạch dòng `ĐIỂM DỪNG CỨNG` của chương kế), tự trích xuất năm bối cảnh Tầng A động (không hardcode năm) và gom thành các **Hồ Sơ độc lập**.
  2. **Pha 1 + 2B Fan-Out song song (`parallel()` theo từng Hồ Sơ độc lập):**
     - Khi batch có `>= 2` Hồ Sơ độc lập và `fanout=true`, toàn bộ Pha 1 (`Writer · inherit`) → Pha 2+2B (`14 cổng JSON` + Local Anthology Lint + `Critic-Logic inherit || Critic-Craft inherit` + 1 lượt sửa gộp + hậu kiểm) chạy **song song giữa các Hồ Sơ độc lập** (theo đợt `max_parallel_dossiers`).
     - **Trong cùng 1 Hồ Sơ nhiều chương** (`open → middle → close`), các chương vẫn chạy **tuần tự nội bộ**, tự ghép Mục 2 trực tiếp từ file chương liền trước của chính Hồ Sơ đó để chống race condition.
     - Khi batch chỉ có 1 chương hoặc 1 Hồ Sơ nhiều chương → tự giữ động cơ gối đầu Zero-Quality-Loss (`Pha 3 Ch. N || Pha 1 Ch. N+1`).
  3. **Pha 3 Serial-Merge tuần tự 1 lượt & Build Dashboard 1 lần duy nhất:**
     - Sau khi mọi Hồ Sơ chốt file chương trên đĩa, sắp tăng dần theo số chương → chạy kiểm định liên chương 14 cổng (tự đối soát nhẹ `Continuity Delta` bằng Reconciler `inherit` nếu lệch đếm G10/G11) → chạy tuần tự `Anthology Clerk (inherit)` + `sync-novel-chapter.py --audit-gate --skip-build` cho từng chương để Sổ Cái & `tien-do.json` nối tiếp chuẩn xác 100%.
     - Chương cuối cùng của batch chạy full `sync-novel-chapter.py --audit-gate` → **build Dashboard + `--sync-check` đúng 1 lần duy nhất** (có `finally` dự phòng).
  4. **Kỷ luật chuyên biệt Anthology:** Đọc đúng `pronouns.forbidRuralKinship`, khóa chống lệch mốc 2 tầng G10 (chỉ giữ 1 ngày `DD/MM/YYYY` Tầng B trong `Continuity Delta`), giữ tinh thần *Mystery Folklore* không giảng luật siêu nhiên và *Plot Twist Cameo* gọn lạnh không chất đống lời nguyền lên Main.

---

### Dự phòng thủ công (Claude Code / Cursor / Codex / CLI)

1. **Lên / rà dàn khung chương chưa viết (Dual-Gate Auto-Next — Claude Fable + Gemini Neon XHigh):** khi người dùng nói *"dual-gate dàn khung tiếp"*, *"lên dàn khung tiếp"* hoặc *"next dàn khung"*, làm đúng [`runbook-dan-khung-dual-gate.md`](runbook-dan-khung-dual-gate.md) cùng thư mục + `tools/dual-gate-outline.py` (`next` / `pack` / `critique` / `approve`).
2. Chạy `py -3 tools/audit-novel-chapter.py --project novels/<ten-bo> --context-pack` và chỉ đọc `skills/ban-loi-nong-o1.md`.
3. Viết `chuong/qX-cNN.md`, chạy `py -3 tools/audit-novel-chapter.py --project novels/<ten-bo> --latest` và sửa sạch lỗi/cảnh báo.
4. Cập nhật `so-cai-nhat-quan.md` và chạy:
   `py -3 tools/sync-novel-chapter.py --project novels/<ten-bo> --latest --audit-gate --meta-json <patch.json> --extra-updated "so-cai-nhat-quan.md"`

---

## Chế Độ 2 — Sửa / Vá Chương Cũ (*Blind Fresh Rewrite V3.4 — Đa Backend + PA1 Opus Thoại, Fallback Tự Động, `parallel(3)`, 0 `flash`*) Hoặc Nhận Góp Ý Tác Giả

- **Vá chương cũ lộ nặng mùi AI (khuyến nghị):** Gọi `run_workflow` với `rewrite_chapter_workflow.py` (`chapter_num` hoặc `chapters: [2, 3, 4, 5]`, `max_parallel: 3`, mặc định `dry_run: true` lưu vào `chuong/_thu-nghiem/` kèm `use_dry_run_prev: true` tự nối từ `test-qX-c(N-1)-v3.md` và `use_cached_fact_sheet: true` tự nạp `chuong/_thu-nghiem/_fact-sheets/fs-qX-cNN.md` nếu đã trích sẵn hàng loạt bằng `tools/extract-fact-sheets-cli.py` để bỏ qua Pha A `0` token; có thêm `stop_after_write: true` để dừng sau Pha B + B.2 + 14 cổng). Hỗ trợ sẵn 3 preset lệnh tắt: **`preset: "combo1"`** *(Pha A Gemini High · Pha B `inherit` · Pha B.2 PA1 Opus chuốt riêng thoại `“...”` + Gemini High Diff-Guard · Pha C/D Claude Opus)*, **`preset: "combo2"`** *(Pha A Gemini High · Pha B Claude Opus — tự tắt Pha B.2 · Pha C/D `inherit` soi chéo)* và **`preset: "combo3"`** *(100% thuần Antigravity, 0 CLI ngoài)*, cùng `no_cli: true`, `skip_dialogue_polish` và các khóa tùy chỉnh backend. Quy trình V3.4 (**0 `flash`**): Pha A trích *Blind Fact Sheet* → Pha B viết mới mù bản cũ → **Pha B.2 PA1 Chuốt Thoại** (`tools/polish-dialogue-hybrid.py`, khóa span `“...”`, Opus chuốt thoại + Gemini High Diff-Guard, 0% trộn giọng văn kể) → Pha B.5 (0 token) ghép Delta & Pre-Audit 14 cổng → Pha C *Full-Original Surgical Diff* → Pha D tái kiểm 14 cổng.
- **Luật chung khi viết lại ([Cẩm nang 04](../../../cam-nang/04-quy-trinh-va-checklist.md), Chế độ 2):** Pha B được tự thêm cảnh/chi tiết/thoại/mẩu quá khứ ngoài Fact Sheet, **đúng là giữ** (không trái canon hay chương trước/sau, không vượt tri thức POV, không lộ tri thức bị khóa, không sai vật lý/mốc thời gian; kể lại sự kiện chương cũ thì phải khớp đúng chương đó). Pha C chỉ bắt lỗi làm gãy truyện, tối đa 3 chi tiết đắt bị rơi mỗi chương và mọi câu răn đời; chỉ vá phần tự thêm khi sai (đúng thì giữ, có hệ quả cho chương sau thì ghi lại); không chuốt câu chữ theo luật. *(Prompt Pha B/C trong `rewrite_chapter_workflow.py` vẫn giữ khóa cũ, chặt hơn: No Backstory Invention.)*
- **Lệnh tắt `"V3.3 chương X-Y"` / `"V3.4 chương X-Y"` trên Claude Code (không có `run_workflow`):** làm đúng [`runbook-v33-claude-code.md`](runbook-v33-claude-code.md) cùng thư mục. Pha A dùng fact sheet trích sẵn bằng `tools/extract-fact-sheets-cli.py` (6 mục, Mục 6 *CHI TIẾT ĐẮT*). Pha B dùng Gemini Neon XHigh viết mù bản cũ qua `agy`; **Pha B.2** chạy `tools/polish-dialogue-hybrid.py` (khóa span `“...”`, Opus chuốt thoại + Gemini High Diff-Guard, 0% đụng văn kể). Ở Pha C, Opus effort high (`claude -p`, chỉ quyền Read) soát logic, canon và chi tiết rơi rồi trả danh sách lỗi; Gemini Neon XHigh vá bằng giọng của mình qua patch "đoạn cũ → đoạn mới". Mặc định dry-run.
- **Chuốt thoại hàng loạt độc lập (PA1 CLI):** `py -3 tools/polish-dialogue-hybrid.py --project novels/<ten-bo> --chapters "1-5" --dry-run`.
- **Sửa nhẹ thủ công hoặc góp ý luật:** Đọc `CLAUDE.md` trước khi làm; sau khi sửa chạy `tools/audit-novel-chapter.py --project <bo> --chapter <file>` và `tools/sync-novel-chapter.py --project <bo> --chapter <file> --audit-gate`.

---

## Chế Độ 3 — Mở Bộ Truyện Mới Hoặc Tra Cứu Luật Đa Thể Loại

- Đọc `skills/sang-tac-va-bien-tap-tieu-thuyet.md` và `cam-nang/README.md`.
- Khởi tạo khung chuẩn `O(1)` (tự chép đủ 8 file mẫu từ `cam-nang/mau/`) bằng 1 lệnh:
  `py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --init-config --scaffold --preset <preset> --title "<Tên Truyện>"`
