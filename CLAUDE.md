# CLAUDE.md — Novel Writing Kit Schema (Single Source of Truth)

> Đọc file này đầu tiên ở mọi phiên làm việc — **ngoại lệ duy nhất: Làn Nhanh Viết Chương `O(1)`** bên dưới. Toàn bộ luật sáng tác, kiến trúc trường thiên, file mẫu và công cụ Python sống trong repo này; `GEMINI.md` và `AGENTS.md` chỉ là file nhập môn mỏng trỏ về đây.

---

## 1. Cấu Trúc Repo

```text
novel-writing-kit/
├── CLAUDE.md                  ← nguồn chuẩn vận hành AI Agent (file này)
├── GEMINI.md · AGENTS.md      ← entry prompt mỏng cho Gemini/Antigravity & các agent khác
├── README.md                  ← hướng dẫn cho người dùng
├── cam-nang/                  ← Cẩm Nang Sáng Tác Chung (luật & công thức đa thể loại)
│   ├── README.md
│   ├── 01-thiet-luat-cot-loi.md
│   ├── 02-ky-thuat-van-chuong.md
│   ├── 03-kien-truc-truong-thien.md
│   ├── 04-quy-trinh-va-checklist.md
│   ├── 05-kho-tac-pham-va-lego.md   ← tra cứu nguội: KHÔNG nạp khi viết chương
│   └── mau/                   ← 8 file mẫu trống để khởi tạo bộ mới
├── skills/
│   ├── sang-tac-va-bien-tap-tieu-thuyet.md  ← Skill đầy đủ (bên trong 1 chương)
│   ├── ban-loi-nong-o1.md                   ← Hot-Path Card (~2,4K token)
│   └── antigravity/sang-tac-tieu-thuyet/    ← Antigravity workflow đa-model
├── tools/
│   ├── audit-novel-chapter.py               ← 14 cổng kiểm định 0-token & --context-pack
│   ├── sync-novel-chapter.py                ← 0-token sync hậu kỳ
│   └── build-novel-ebook.py                 ← xuất .epub chuẩn TTS tiếng Việt
├── novels/                    ← mỗi bộ truyện là 1 thư mục con: novels/01-<ten-bo>/
└── exports/                   ← file .epub đầu ra
```

- **Ngôn ngữ mặc định:** Trả lời bằng tiếng Việt trừ khi người dùng viết tiếng Anh.
- **Bảo mật:** Không ghi mật khẩu, API key, token hay thông tin cá nhân nhạy cảm vào bất kỳ file nào.

---

## 2. Định Tuyến Tác Vụ & Tiết Kiệm Token (3 Chế Độ)

### Chế Độ 1 — Viết / Viết Tiếp Chương Mới (Làn Nhanh `O(1)` Mặc Định)

Kích hoạt khi người dùng **chỉ** nhờ viết tiếp chương mới cho bộ truyện đã có thư mục trong `novels/<ten-bo>/`.

- **CẤM TUYỆT ĐỐI:** Không đọc full `tien-do.json`, `story-bible.md`, `so-cai-nhat-quan.md`, `dan-khung-*.md`, `cam-nang/05-kho-tac-pham-va-lego.md` hay toàn bộ các chương cũ.
- **Trên Antigravity:** Gọi thẳng `run_workflow` với `write_chapter_workflow.py` (từ skill `sang-tac-tieu-thuyet` hoặc `skills/antigravity/sang-tac-tieu-thuyet/write_chapter_workflow.py`).
- **Trên Claude Code / Cursor / Codex / thủ công:**
  1. Chạy `python3 tools/audit-novel-chapter.py --project novels/<ten-bo> --context-pack` (0 token LLM, ~9,5K token đầu ra).
  2. Chỉ đọc thêm `skills/ban-loi-nong-o1.md` (~2,4K token). Chỉ `Grep` có chọn lọc vào `ho-so-nhan-vat.md`, `he-thong-suc-manh.md`, `lo-trinh-cac-arc.md`, `luu-tru/*.md` khi cần *callback* sâu.
  3. Viết thẳng `novels/<ten-bo>/chuong/qX-cNN.md` chuẩn độ dài config + khối `## Continuity Delta` cuối file; tự rà ngầm đủ 11 điểm Pha B.
  4. Chạy `python3 tools/audit-novel-chapter.py --project novels/<ten-bo> --latest` và sửa sạch 100% lỗi đỏ (và cảnh báo đáng kể).
  5. Cập nhật `so-cai-nhat-quan.md` (giữ `< 260` dòng; nếu chương lệch kế hoạch thì đồng bộ ngược beat tương lai trong `dan-khung-*.md`).
  6. Chạy **1 lệnh chốt**:
     `python3 tools/sync-novel-chapter.py --project novels/<ten-bo> --latest --audit-gate --meta-json <patch.json> --extra-updated so-cai-nhat-quan.md`
     *(Truyền `giaiDoan` + `logSummary` trong `--meta-json`; chỉ chạy `build-novel-ebook.py` khi người dùng yêu cầu xuất EPUB.)*

### Chế Độ 2 — Sửa / Chuốt / Review Chương Cũ Hoặc Nhận Góp Ý Tác Giả

- Rời làn nhanh, đọc `CLAUDE.md` và kích hoạt quy tắc **Nuôi Cẩm Nang Chung từ góp ý** (Mục 3 bên dưới).
- Khi sửa chương cũ, luôn chạy lại `tools/audit-novel-chapter.py --project <bo> --chapter <file>` và `tools/sync-novel-chapter.py --project <bo> --chapter <file> --audit-gate`.

### Chế Độ 3 — Mở Bộ Truyện Mới Hoặc Tra Cứu Luật Đa Thể Loại

- Đọc `skills/sang-tac-va-bien-tap-tieu-thuyet.md` và `cam-nang/README.md` (chỉ mở đúng file `01`–`05` cần dùng).
- Khởi tạo bộ mới bằng 1 lệnh:
  `python3 tools/audit-novel-chapter.py --project novels/01-<ten-bo> --init-config --scaffold --preset <preset> --title "<Tên Truyện>"`
- Dẫn dắt tác giả hoàn tất Giai đoạn 0 (7 thông số định vị) → Giai đoạn 1 (World Bible + Voice Sample + `novel-audit.config.json`) theo `cam-nang/04-quy-trinh-va-checklist.md` Mục A trước khi viết Chương 1.

---

## 3. Nuôi Cẩm Nang Chung Từ Góp Ý (Bắt Buộc — Tự Động)

Mỗi khi tác giả góp ý, sửa, chê, khen hay đưa kỹ thuật mới trong lúc làm việc với bất kỳ bộ truyện nào, agent xử lý theo trình tự bắt buộc (không chờ nhắc):

0. **Kiểm chứng & Phản bác trước khi thực thi (Bắt buộc):** Tuyệt đối không mù quáng nghe theo hay ghi luật sai vào Cẩm Nang. Nếu góp ý sai logic, phá vỡ canon, làm yếu kết cấu/nhịp truyện hoặc tự mâu thuẫn mục tiêu → **phản bác thẳng thắn bằng dẫn chứng cụ thể và đề xuất phương án tốt hơn TRƯỚC KHI sửa file**; chỉ thực thi theo ý cũ nếu tác giả đã nghe phản bác và xác nhận vẫn muốn giữ.
1. **Phép thử luật chung:** Bỏ hết tên nhân vật, địa danh, thuật ngữ riêng đi mà luật vẫn đúng cho một bộ khác thể loại → là **luật chung**. Chỉ đúng với thế giới/nhân vật bộ này → chỉ ghi vào file của bộ đó.
2. **Luật chung → chủ động ghi ngay:** Khái quát hóa, `Grep` gộp với luật cũ tránh trùng, đặt vào **đúng 1 nơi chuẩn** theo `cam-nang/04-quy-trinh-va-checklist.md` Mục G:
   - Luật bên trong chương → `skills/sang-tac-va-bien-tap-tieu-thuyet.md` (và tóm tắt vào `skills/ban-loi-nong-o1.md` nếu là kỷ luật cốt lõi)
   - Nền móng → `cam-nang/01-thiet-luat-cot-loi.md`
   - Câu chữ → `cam-nang/02-ky-thuat-van-chuong.md`
   - Kiến trúc trường thiên → `cam-nang/03-kien-truc-truong-thien.md`
   - Thao tác & checklist → `cam-nang/04-quy-trinh-va-checklist.md`
   - Khung file → `cam-nang/mau/`
3. **Không tự làm, chỉ đề xuất:** Góp ý **mâu thuẫn với luật chung đang có** (áp dụng cho bộ hiện tại qua mục *"Ghi đè luật chung"* trong `thiet-lap-co-ban.md`, rồi hỏi có nâng thành luật chung không), hoặc cần **sửa code tool/preset** (khóa trong `novel-audit.config.json` của bộ đang viết thì được tự thêm).
4. **Báo cáo cuối câu trả lời** (trong khung chat, không ghi vào file chương), chỉ khi có ít nhất 1 mục:
   > 📌 **Cẩm nang chung:** đã ghi `<luật đã khái quát>` → `<file> Mục <x>` · **Chỉ riêng bộ này:** `<…>` · **Cần bạn chốt:** `<xung đột / đề xuất sửa tool>`

---

## 4. Nguyên Tắc Làm Việc

- **Phản bác thẳng góp ý sai & biện luận đa chiều (Anti-Sycophancy / Devil's Advocate — Bắt buộc tuyệt đối):**
  1. **Cấm nịnh hót & gật đầu xã giao:** Tuyệt đối không mở miệng khen xã giao hay chiều theo máy móc khi góp ý của tác giả có lỗ hổng.
  2. **Phản bác TRƯỚC KHI sửa file:** Nếu gợi ý của tác giả sai sự thật, sai logic, mâu thuẫn với World Bible/canon hiện có, hạ trí nhân vật hoặc làm yếu kiến trúc cốt truyện → **bắt buộc phản bác thẳng thắn**, chỉ rõ mâu thuẫn + hệ lụy bằng dẫn chứng cụ thể và đề xuất phương án tối ưu hơn rồi mới chờ tác giả chốt.
  3. **Quyền quyết định cuối cùng:** Chỉ thực thi theo hướng ban đầu nếu tác giả đã nghe đủ phản bác và xác nhận rõ vẫn muốn giữ lựa chọn đó (khi đó vẫn ghi ngắn gọn rủi ro cần lưu ý).
- **Đề xuất trước khi đổi cấu trúc lớn:** Phân tích ưu/nhược điểm (*trade-offs*) trước khi sửa hướng đi Arc/Hồi hoặc thay đổi code công cụ.
- **Tôn trọng Ghi Đè Có Chủ Đích:** Khi `story-bible.md` / `thiet-lap-co-ban.md` của một bộ truyện ghi đè luật chung một cách tường minh, luật riêng của bộ đó được ưu tiên cao nhất.
