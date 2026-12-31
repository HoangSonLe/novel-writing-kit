# Novel Writing Kit — Bộ Khung Sáng Tác Tiểu Thuyết Trường Thiên Tiếng Việt Cùng AI (`O(1)`)

> Bộ dàn khung hoàn chỉnh (Cẩm nang thiết luật · 8 mẫu World Bible · Skill khử mùi AI · 14 cổng kiểm định 0-token · Đồng bộ tự động · Xuất EPUB chuẩn TTS · Workflow đa-agent) giúp bạn đồng sáng tác **tiểu thuyết nguyên sang tiếng Việt quy mô hàng trăm đến hàng nghìn chương** cùng AI mà **không cháy token, không vỡ logic, không "mùi AI"**.

---

## Mục Lục

1. [Hệ thống này giải quyết vấn đề gì?](#1-hệ-thống-này-giải-quyết-vấn-đề-gì)
2. [Cấu trúc thư mục](#2-cấu-trúc-thư-mục)
3. [Bắt đầu nhanh trong 5 phút (Quick Start)](#3-bắt-đầu-nhanh-trong-5-phút-quick-start)
4. [Chu trình viết 1 chương chuẩn `O(1)`](#4-chu-trình-viết-1-chương-chuẩn-o1)
5. [8 điều PHẢI CHÚ Ý (Bẫy hay gặp & Kinh nghiệm thực chiến)](#5-8-điều-phải-chú-ý-bẫy-hay-gặp--kinh-nghiệm-thực-chiến)
6. [14 cổng kiểm định cơ học 0-token & 6 Preset thể loại](#6-14-cổng-kiểm-định-cơ-học-0-token--6-preset-thể-loại)
7. [Dùng với từng AI Agent (Claude Code · Antigravity · Cursor · Codex)](#7-dùng-với-từng-ai-agent-claude-code--antigravity--cursor--codex)
8. [Bảng lệnh tra cứu nhanh](#8-bảng-lệnh-tra-cứu-nhanh)
9. [Giấy phép](#9-giấy-phép)

---

## 1. Hệ thống này giải quyết vấn đề gì?

Khi viết truyện dài bằng AI theo cách thông thường (dán chương cũ vào chat), bạn sẽ đụng 4 bức tường chỉ sau 15–30 chương:
1. **Cháy ngữ cảnh & "lú" chi tiết:** Truyện càng dài, chi phí token càng phình tuyến tính `O(N)`; AI quên mất vết sẹo bên trái hay phải, đếm sai tiền/đạn, quên giao kèo 10 chương trước.
2. **Văn sặc mùi AI & văn dịch máy:** Lặp *"không chỉ... mà còn"*, *"một cách..."*, câu kết triết lý rỗng (*"mọi thứ chỉ mới bắt đầu..."*), cú pháp thoại dịch sát tiếng Anh (`“...,” hắn nói`), nhân vật nói chuyện như đọc nhật ký giờ giấc.
3. **Phản diện bị "hàng trí" & tự hòa giải xung đột:** Xu hướng RLHF khiến AI làm ngu đối thủ để Main thắng dễ, hoặc làm nhân vật tha thứ/giác ngộ quá vội.
4. **Hổng đường dài:** Chương mới viết lệch kế hoạch một chút nhưng không cập nhật lại dàn khung tương lai → 10 chương sau sập logic.

**Novel Writing Kit** giải quyết trọn gói bằng **kiến trúc `O(1)` 4 tầng + Kiểm toán cơ học 0-token**:
- **Chi phí token ổn định `~12K token/chương` dù viết tới Chương 1.000:** Python script trích **Surgical Context Pack** (`--context-pack`, 0 token LLM) chỉ gom đúng beat chương sắp viết, 320 chữ đuôi + `Continuity Delta` chương trước, 3–5 nhân vật có mặt trong cảnh, tồn kho, giao kèo, Voice Sample và callback kho lạnh.
- **14 cổng kiểm định Python chạy trong `< 0,5 giây` (0 token):** Bắt tự động độ dài, vệ sinh TTS tiếng Việt, AI slop, lệch hệ xưng hô, rò rỉ Lore theo Quyển, vết sẹo trái–phải, lịch pháp, số học tồn kho liên chương `N-1 → N` và kiểm toán dàn khung tương lai.
- **Đồng bộ 0-token sau khi viết:** `sync-novel-chapter.py` tự đếm chữ, cập nhật `tien-do.json`, đánh dấu `ĐÃ VIẾT` trong `dan-khung-*.md` và kiểm tra đồng bộ `--sync-check`.
- **Tự tiến hóa theo gu của bạn:** Cơ chế *Nuôi Cẩm Nang Chung từ góp ý* giúp AI khái quát hóa mọi góp ý hay của bạn vào bộ luật dùng chung cho các chương và các bộ truyện sau.

---

## 2. Cấu trúc thư mục

```text
novel-writing-kit/
├── README.md                              ← Bạn đang đọc file này
├── CLAUDE.md · GEMINI.md · AGENTS.md      ← Prompt nhập môn tự động cho AI Agent
├── LICENSE                                ← MIT License
├── cam-nang/                              ← Cẩm Nang Sáng Tác Chung (luật & công thức đa thể loại)
│   ├── README.md                          ← Bản đồ cẩm nang & lối tắt theo tình huống
│   ├── 01-thiet-luat-cot-loi.md           ← 7 thông số định vị · 8 Thiết Luật · Kho DNA
│   ├── 02-ky-thuat-van-chuong.md          ← Vệ sinh TTS · 3 hệ xưng hô · 7 nhóm cấm AI · Khóa ngày-giờ 3 tầng
│   ├── 03-kien-truc-truong-thien.md       ← Quy mô · Nhịp 45/35/20 · Anti-Treadmill · 6 trục kiểm toán · Anti-Truman-Show · Hệ sức mạnh · Nhân vật 5 chiều
│   ├── 04-quy-trinh-va-checklist.md       ← Thứ tự thao tác Giai đoạn 0→1 · Vòng lặp chương · Nén cuối Hồi
│   ├── 05-kho-tac-pham-va-lego.md         ← Tra cứu nguội: 380+ tác phẩm (Truyện · Game · Anime · Phim · Comics) & Ma trận Lego sạch IP
│   └── mau/                               ← 8 file khung trống chuẩn O(1) (tự động chép khi --scaffold)
│       ├── thiet-lap-co-ban.md
│       ├── story-bible.md
│       ├── so-cai-nhat-quan.md
│       ├── ho-so-nhan-vat.md
│       ├── he-thong-suc-manh.md
│       ├── he-thong-the-luc.md
│       ├── lo-trinh-cac-arc.md
│       └── dan-khung-hoi.md
├── skills/
│   ├── sang-tac-va-bien-tap-tieu-thuyet.md ← Skill đầy đủ: 5 Kỷ luật vàng · Genre Switcher · Bộ lọc AI · Tự kiểm 11 điểm
│   ├── ban-loi-nong-o1.md                  ← Bản nén ~2,4K token nạp cùng --context-pack khi viết nối tiếp
│   └── antigravity/
│       └── sang-tac-tieu-thuyet/          ← Skill + 2 Pipeline đa-model cho Antigravity (`run_workflow`)
│           ├── SKILL.md
│           ├── write_chapter_workflow.py  ← Pipeline Vùng Xanh v2.0 cho truyện dài kỳ tuyến tính
│           └── write_anthology_workflow.py ← Pipeline Anthology v2.0 (Fan-Out / Serial-Merge) cho kho sưu tầm mở / tuyển tập hồ sơ độc lập
├── tools/                                 ← Công cụ Python thuần chuẩn (không cần cài thêm thư viện ngoài)
│   ├── audit-novel-chapter.py             ← 14 cổng kiểm định · --context-pack · --audit-outline · --init-config --scaffold
│   ├── sync-novel-chapter.py              ← Đồng bộ 0-token hậu kỳ (tien-do.json · ĐÃ VIẾT · --audit-gate · --sync-check)
│   ├── polish-dialogue-hybrid.py          ← PA1 Chuốt thoại `“...”` lai đa model (Claude Opus + Gemini High Diff-Guard, 0% trộn giọng văn kể)
│   └── build-novel-ebook.py               ← Đóng gói file .epub chuẩn đọc điện thoại & nghe TTS tiếng Việt
├── novels/                                ← Nơi đặt các bộ truyện của bạn (vd: novels/01-ten-bo/)
└── exports/                               ← Nơi xuất file .epub
```

> **Yêu cầu môi trường:** Chỉ cần **Python 3.10+** (không cần `pip install` bất kỳ gói ngoài nào — 100% thư viện chuẩn).

---

## 3. Bắt đầu nhanh trong 5 phút (Quick Start)

### Bước 1 — Clone repo & khởi tạo bộ truyện mới bằng 1 lệnh

```bash
git clone https://github.com/HoangSonLe/novel-writing-kit.git
cd novel-writing-kit
```

Chạy lệnh khởi tạo (trên Windows dùng `py -3` hoặc `python`, macOS/Linux dùng `python3`):

```bash
python3 tools/audit-novel-chapter.py \
  --project novels/01-ten-bo \
  --init-config --scaffold \
  --preset co-trang-tien-hiep \
  --title "Tên Truyện Của Bạn"
```

Lệnh này tự động tạo trọn bộ `novels/01-ten-bo/`:
- `novel-audit.config.json` (đã điền sẵn luật theo preset thể loại bạn chọn)
- `tien-do.json`, thư mục `chuong/` và kho lạnh `luu-tru/`
- Đủ **8 file khung mẫu** từ `cam-nang/mau/` (đã điền sẵn tên truyện, khớp 100% tiêu đề mà `--context-pack` và Cổng 14 đọc)

### Bước 2 — Chốt Giai đoạn 0 & Giai đoạn 1 cùng AI (trước khi viết Chương 1)

Mở thư mục repo bằng AI Agent của bạn (Claude Code, Antigravity, Cursor, Codex...) và nhắn:

> *"Mở bộ truyện mới trong `novels/01-ten-bo`. Hãy cùng tôi chốt 7 thông số định vị trong `thiet-lap-co-ban.md` rồi dựng World Bible theo `cam-nang/04-quy-trinh-va-checklist.md` Mục A."*

Thứ tự dựng chuẩn (mỗi bước dựa trên bước trước):
1. `thiet-lap-co-ban.md` — 7 thông số định vị, 2 câu tóm truyện, Main muốn/sợ/thiếu gì, các mục *Ghi đè luật chung* (nếu có).
2. `story-bible.md` — **Đoạn văn mẫu khóa giọng (150–300 chữ)** + bảng khóa xưng hô + trục tư tưởng thế giới.
3. `he-thong-suc-manh.md` & `he-thong-the-luc.md` — quy tắc đánh đổi, trần sức mạnh, vòng khắc chế, phe phái & kinh tế.
4. `lo-trinh-cac-arc.md` & `ho-so-nhan-vat.md` — tháp bí mật, lộ trình mở khóa Lore theo Quyển, hồ sơ nhân vật 5 chiều.
5. `dan-khung-q1-hoi1.md` — chia Chặng và gạch đầu dòng beats cho từng chương Hồi 1.
6. `so-cai-nhat-quan.md` — điền tồn kho ban đầu, vết sẹo/ngoại hình cố định (Model Sheet), đồng hồ đếm ngược đầu tiên.
7. Tinh chỉnh `novel-audit.config.json` — điền `loreLeaksByVolume`, `immutableTraits`, `trackedResources`, `homophonePairs`, `outlineAudit.milestoneChapters`, `lockedFacts`.

Chạy cổng kiểm tra dàn khung trước khi vào Chương 1:

```bash
python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --audit-outline
```

---

## 4. Chu trình viết 1 chương chuẩn `O(1)`

```text
[1] python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --context-pack
       ↳ Xuất gói ngữ cảnh phẫu thuật ~9,5K token (0 token LLM)
[2] AI chỉ đọc gói trên + skills/ban-loi-nong-o1.md (~2,4K token)
       ↳ Bung dàn ý thành chương sống → lưu novels/01-ten-bo/chuong/q1-c01.md
       ↳ Cuối chương luôn có khối --- + ## Continuity Delta
[3] python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --latest
       ↳ 14 cổng kiểm định cơ học 0-token (< 0,5s) + AI rà 11 điểm ngữ nghĩa Pha B
       ↳ Sửa sạch toàn bộ ERROR (và cảnh báo cần thiết)
[4] Cập nhật so-cai-nhat-quan.md (Tồn kho · Giao kèo · 1 dòng Timeline · Watchlist)
       ↳ Nếu chương vừa viết lệch dàn khung → sửa ngay beat tương lai trong dan-khung-*.md
[5] python3 tools/sync-novel-chapter.py --project novels/01-ten-bo --latest --audit-gate --extra-updated so-cai-nhat-quan.md
       ↳ Tự động 0-token: chạy lại 14 cổng → cập nhật tien-do.json → đánh dấu ĐÃ VIẾT → chạy --sync-check
```

Khi cần xuất bản đọc thử trên điện thoại hoặc nghe bằng app TTS tiếng Việt:

```bash
python3 tools/build-novel-ebook.py --project novels/01-ten-bo --author "Bút Danh Của Bạn"
# → Xuất ra exports/01-ten-bo.epub (tự động cắt bỏ khối Continuity Delta và kiểm tra vệ sinh TTS)
```

---

## 5. 8 điều PHẢI CHÚ Ý (Bẫy hay gặp & Kinh nghiệm thực chiến)

Đây là những điểm cốt tử giúp hệ thống chạy mượt qua hàng trăm chương — bỏ qua chúng là hệ thống mất tác dụng ngay:

### Chú ý 1 — Tuyệt đối giữ kỷ luật `O(1)`: ĐỪNG cho AI đọc lại full truyện hay full JSON
- Khi viết tiếp chương mới, **cấm** AI mở `tien-do.json`, mở toàn bộ `story-bible.md` hay đọc lại nhiều chương cũ. Mọi thứ cần thiết đã được `--context-pack` cắt đúng chỗ và ghép thành ~9,5K token.
- Luôn giữ `so-cai-nhat-quan.md` **dưới 260 dòng**. Hết mỗi Hồi (25–35 chương), thực hiện **Nén cuốn chiếu (*Rolling Archive*)**: dời timeline chi tiết + NPC hết vai sang `luu-tru/qX-hoiY-ledger.md`, chỉ để lại 4–6 dòng Biên Niên Hồi trong Sổ Cái Nóng. Khi chương sau nhắc lại sự kiện/NPC cũ, `--context-pack` sẽ **tự động móc callback từ `luu-tru/`**.

### Chú ý 2 — Không đổi tên file & tiêu đề chuẩn mà Tool bám vào
- Giữ đúng tên file `lo-trinh-cac-arc.md`, `story-bible.md`, `so-cai-nhat-quan.md`, `dan-khung-*.md`, file chương dạng `q1-c01.md` (`q<Quyển>-c<Chương 2 chữ số>.md`).
- Trong `so-cai-nhat-quan.md`, **không đổi tên** các tiêu đề gốc (`### 2. Sổ Tồn Kho…`, `### 3. Sổ Giao Kèo…`, `#### B. Dòng Thời Gian…`) và trong `story-bible.md` giữ `## 2. Đoạn Văn Mẫu…`, `## 5. Bảng Khóa Nhân Vật…` để `--context-pack` bóc tách chính xác.
- Trong `dan-khung-*.md`, giữ định dạng tiêu đề chương dạng `1. **Chương 1: Tên Chương** (POV: ...)` để tool nhận diện đúng beat và điểm dừng cứng chống viết lấn chương sau.

### Chú ý 3 — Luôn viết **Đoạn văn mẫu khóa giọng (Voice Sample)** trước Chương 1
- Không một danh sách tính từ nào (*"giọng lạnh, thực tế, giàu chất điện ảnh"*) khóa phong cách tốt bằng **150–300 chữ văn mẫu thật** dán vào Mục 2 của `story-bible.md`.
- `--context-pack` tự động bơm đoạn mẫu này vào mỗi chương sắp viết (và tự cảnh báo nếu đoạn mẫu lỡ chứa thuật ngữ Lore bị khóa ở Quyển hiện tại).

### Chú ý 4 — Cấu hình `novel-audit.config.json` càng kỹ, AI càng khó sai
- Đừng để trống các mảng trong `novel-audit.config.json` sau khi dựng xong World Bible! Ít nhất hãy điền 5 khóa "ăn tiền" nhất:
  1. `loreLeaksByVolume`: danh sách thuật ngữ tầng sâu **cấm lộ** ở Quyển 1, Quyển 2…
  2. `immutableTraits`: ngoại hình bất biến trái/phải của nhân vật (vd: sẹo má trái, mất ngón tay phải → máy bắt ngay nếu chương viết nhầm sang bên phải).
  3. `trackedResources`: các tài nguyên cần kiểm toán số học liên chương `N-1 → N` (tiền, đạn, thuốc, linh thạch…).
  4. `homophonePairs`: cặp tên nhân vật/địa danh dễ trùng âm khi nghe TTS.
  5. `outlineAudit.milestoneChapters` & `lockedFacts`: các mốc kết Chặng (vd `[8, 16, 25]`) để máy tự bật `[FORWARD AUDIT DUE]` và khóa sự thật bất biến trên toàn bộ dàn khung.

### Chú ý 5 — Khóa ngày–giờ 3 tầng & Khối `Continuity Delta`
- Lỗi AI rất hay dính là bê nguyên ngày giờ trong dàn ý vào miệng nhân vật (*"tối mười bảy mày bắn tao..."*) → nghe cực giả. Hệ thống tách rạch ròi 3 tầng:
  - **Lời thoại (`maxDialogueCalendarDates = 0`):** chỉ nói thời gian tương đối & tên biến cố (*"đêm nay", "mấy hôm trước dưới cống"*).
  - **Văn kể:** tả bằng ánh sáng, thời tiết, nhịp chuông (`maxBodyCalendarDates <= 1`, `maxExactMinuteClocks <= 1`).
  - **Khối `## Continuity Delta` cuối file chương:** ghi ngày–giờ số dạng `DD/MM/YYYY` và số dư tồn kho chính xác để máy kiểm toán tự động (file EPUB sẽ tự cắt bỏ khối này khi đóng gói).

### Chú ý 6 — Đồng bộ ngược dàn khung, Kiểm toán tương lai 6 trục & Chống vòng lặp "cày–rèn–buff"
- Kiểm định Chương `N` với Chương `N-1` chỉ khóa được **quá khứ**. Ngay khi một chương vừa viết làm lệch kế hoạch (mất đồ sớm hơn dự kiến, đổi mốc hẹn, thương tích dài ngày), hãy **sửa ngay các beat tương lai** trong `dan-khung-*.md`.
- Cuối mỗi Chặng (7–10 chương), khi tool báo `[FORWARD AUDIT DUE]`, chạy `--audit-outline` và soát đủ **6 trục**: *(1) Giao kèo & hạn chót*, *(2) Tuổi tác & nhịp trôi thời gian*, *(3) Động cơ đi/ở lại của Main*, *(4) Tồn kho No-Asspull*, *(5) Đáp án nội bộ cho phục bút đã gieo*, và *(6) Chống vòng lặp cày–rèn–buff (`Anti-Treadmill`: cấm lặp `gặp khó → rèn/buff → vượt ải` 2 Chặng liên tiếp, cấm dời vạch đích `Anti-Goalpost-Moving`, bắt buộc đổi vĩnh viễn ít nhất 1 trục hiện trạng phi-chỉ-số như quan hệ/vị thế/sự thật/cục diện phe)* — đồng thời rà **Ngưỡng chấp nhận thế giới quan (*Anti-Truman-Show*)** để thế giới vận hành độc lập chứ không tự dọn sẵn kẻ địch đúng cấp hay cơ duyên tiện tay cho Main.

### Chú ý 7 — Tảng Băng Trôi 80/20: Cấm biến truyện thành sổ kế toán chế đồ hay báo cáo kỹ thuật
- Hậu trường vẫn tính toán chặt 100% logic & số học *No-Asspull*, nhưng lên trang **chỉ giữ 20% hình ảnh sờ–nghe–thấy trực quan**:
  - **Đồ nào dùng mới nhắc (*No Inline Inventory Audit*):** Không lôi tồn kho, số dư đạn/tiền, vết sẹo/thương tích cũ không tham gia vào cảnh hiện tại ra điểm danh trong thân văn — mọi số dư cộng–trừ chốt gọn trong `## Continuity Delta`.
  - **Chống sổ kế toán chế đồ (*One-Time Craft & Off-Screen Maintenance*):** Chỉ tả kỹ thao tác chế đồ lần đầu (2–3 mảnh cốt lõi, không đọc hóa đơn ốc vít/giá lẻ); từ lần thứ 2 trở đi nén gọn 1–3 câu.
  - **Chống tường chữ kỹ thuật & chẻ lẻ thời gian:** Khóa **tối đa 1 thuật ngữ riêng của truyện trong cùng 1 câu**, cấm thuật ngữ sách giáo khoa điện/giải phẫu nặng nề và cấm chẻ khoảnh khắc thành phép cộng phần mười giây (`0,4s + 0,4s + 0,3s`). Càng lên cảnh giới trung–cao càng **co giãn (*Zoom-Out*)** để dồn 80–90% dung lượng về cốt truyện chính, phe phái và bước ngoặt nhân vật.
  - **Sạch bản quyền chuyển thể (*IP-Clean*):** Ở Giai đoạn 0, áp dụng *3 Nguồn Xa Họ + 1 Lõi Tự Sinh* và *Studio E&O Clearance Test* trong `cam-nang/01-thiet-luat-cot-loi.md` — cấm bê nguyên *high-concept chữ ký* của 1 IP đơn lẻ.

### Chú ý 8 — Mọi luật chung đều được phép "Ghi đè có chủ đích"
- Bộ khung mặc định tối ưu cho truyện đấu trí – sinh tồn – trường thiên thực tế. Nếu bộ truyện của bạn thuộc dòng hài hước, đời thường, hoặc cần phong cách riêng, **đừng xóa luật chung trong `cam-nang/`** — hãy ghi rõ vào mục **"Ghi đè luật chung"** trong `thiet-lap-co-ban.md` của bộ đó (luật riêng của bộ luôn thắng cẩm nang!).
- Khuyến khích **giữ thói quen phản biện với AI**: trong `CLAUDE.md` đã bật quy tắc *Anti-Sycophancy / Devil's Advocate* — nếu bạn đưa ý tưởng làm gãy canon, hạ trí nhân vật hoặc sai logic, AI sẽ phản bác thẳng kèm phương án tối ưu trước khi sửa file.

---

## 6. 14 cổng kiểm định cơ học 0-token & 6 Preset thể loại

### 14 cổng trong `tools/audit-novel-chapter.py`

| Cổng | Kiểm định tự động |
| :-: | :--- |
| **1** | Độ dài chuẩn (`minWords`–`maxWords`) & quy chuẩn tiêu đề H1 (3–6 chữ, không `&` `/`, không spoil) |
| **2** | Vệ sinh TTS tiếng Việt, dấu câu kết đoạn, dấu ba chấm `…`, cấm `/` & rác Markdown (`**bold**`, `` `code` ``) |
| **3** | Chống in nghiêng nhầm tên riêng (`*Tên Riêng*`) |
| **4** | Danh sách đen AI slop, sáo ngữ dịch Âu–Mỹ, sáo ngữ convert Trung & câu kết triết lý kiểu AI |
| **5** | Hệ xưng hô theo Preset thể loại (cấm cặp lỗi `tôi – ngươi`, từ lạc tông vùng miền/thời đại) |
| **6** | Chống rò rỉ Lore Loại 2 theo từng Quyển (`loreLeaksByVolume`) & danh sách từ cũ/cấm toàn cục |
| **7** | Tiền tệ, lịch bản địa (hỗ trợ lịch 30 ngày hoặc 31 ngày) & đơn vị đo lường |
| **8** | Lỗi đánh máy & lặp từ vấp TTS (tự phân biệt với từ láy tiếng Việt hợp lệ) |
| **9** | Khóa bất biến ngoại hình nhân vật (trái–phải mắt/tay/sẹo) & chống trùng âm tên gọi khi nghe TTS |
| **10** | Luật bối cảnh (giới nghiêm, ràng buộc chặng) & tính đơn điệu dòng thời gian (không nhảy lùi ngày) |
| **11** | Kiểm toán tồn kho tài nguyên liên chương (`Ch. N-1 → N` qua `Continuity Delta`) |
| **12** | Nhịp văn học & chống lặp nạng từ (tường chữ quá dài, mở đoạn lặp, khóa ngày–giờ 3 tầng, chống lặp kính ngữ, cảnh báo thiếu thoại `< 10%` có miễn trừ phục kích/đấu tốc độ cao & lặp thước đo bước chân `> 6`) |
| **13** | Cấu trúc `Continuity Delta`, trần 260 dòng Sổ Cái Nóng `O(1)` & đối chiếu đồng bộ `--sync-check` |
| **14** | Kiểm toán dàn khung tương lai (`--audit-outline` trên `dan-khung-*.md` & `lo-trinh-cac-arc.md`) |

### 6 Preset thể loại dựng sẵn (`--preset`)

| Preset | Phù hợp với | Điểm nhấn cấu hình mặc định |
| :--- | :--- | :--- |
| `dark-fantasy-quy-bi` | Huyền huyễn u tối, quỷ bí, phương Tây cận đại | Ngặt nhất: 2.000–3.500 chữ linh hoạt (*Zero Padding*), khóa mùi nhật ký 3 tầng, cấm từ hiện đại & họ hàng Việt làng xóm |
| `co-trang-tien-hiep` | Cổ trang, kiếm hiệp, tiên hiệp, cung đấu | 2.000–3.500 chữ linh hoạt, lịch 30 ngày, cấm từ Tây hóa/hiện đại (*ok, logic, phần trăm, nhún vai...*) |
| `do-thi-viet-nam` | Đô thị, đời thường, tâm lý, tech-thriller Việt Nam | 2.000–3.200 chữ linh hoạt, cấm thoại dịch phim Mỹ & từ cổ trang lạc tông |
| `trinh-tham-kinh-di` | Trinh thám, kinh dị, linh dị hiện đại | 2.000–3.200 chữ linh hoạt, đoạn văn gọn hơn (`maxParagraphWords: 200`) giữ nhịp căng |
| `sci-fi` | Khoa học viễn tưởng, cyberpunk, space opera | 2.000–3.500 chữ linh hoạt, miễn kiểm từ khoa học hiện đại |
| `generic` | Thể loại khác / tự tùy biến từ đầu | 2.000–3.500 chữ linh hoạt, cấu hình nền sạch dễ mở rộng |

---

## 7. Dùng với từng AI Agent (Claude Code · Antigravity · Cursor · Codex)

Repo đã tích hợp sẵn 3 file nhập môn ở thư mục gốc (`CLAUDE.md`, `GEMINI.md`, `AGENTS.md`) — chỉ cần mở thư mục repo là AI tự nắm toàn bộ kiến trúc `O(1)`:

- **Claude Code / Cursor / Codex / CLI bất kỳ:**
  - Mở repo, AI tự đọc `CLAUDE.md` (hoặc `AGENTS.md`).
  - Khi bạn nhắn *"viết tiếp chương N cho bộ 01-ten-bo"*, AI tự chạy `--context-pack` → đọc `skills/ban-loi-nong-o1.md` → viết → chạy `--latest` sửa sạch lỗi → cập nhật Sổ Cái → chạy `sync-novel-chapter.py --latest --audit-gate`.
- **Google Antigravity (hỗ trợ Pipeline Đa-Model Tự Động Hóa Toàn Phần):**
  - Chép thư mục `skills/antigravity/sang-tac-tieu-thuyet/` vào `~/.gemini/config/skills/sang-tac-tieu-thuyet/` (Windows: `%USERPROFILE%\.gemini\config\skills\sang-tac-tieu-thuyet\`).
  - Khi bạn nhắn *"viết tiếp 3 chương cho bộ 01-ten-bo"*, Antigravity kích hoạt `run_workflow` chạy đúng 1 trong 2 pipeline chuyên biệt:
    - **`write_chapter_workflow.py` (Pipeline Vùng Xanh v2.0 — Truyện dài kỳ tuyến tính):**
      - **Pha 0 (0-token):** Python sinh `--context-pack`.
      - **Pha 1 (`Writer · inherit`):** Model mạnh nhất viết toàn văn chương + `Continuity Delta`.
      - **Pha 2+2B (Song song):** Chạy 14 cổng JSON + Local Lint (gồm kiểm báo cáo kỹ thuật & chẻ lẻ phần mười giây) + **2 Critic song song** (`Critic-Logic · inherit` soi POV/Hình học/Tồn kho/Zero Idiot-Ball/Anti-Truman-Show `||` `Critic-Craft · flash` soi 4 trục: từ thời đại & báo cáo kỹ thuật / thoại–xưng hô / chống sổ kế toán chế đồ / chống điểm danh đồ thừa) → gom toàn bộ lỗi vào **1 lượt sửa duy nhất** + hậu kiểm 0-token.
      - **Pha 3 Gối Đầu (`Clerk · flash` + Sync 0-token):** Khi viết nhiều chương (`count > 1`), chạy song song đồng bộ Chương `N` với viết nháp Chương `N+1` (vẫn ghép Sổ Cái mới nhất 100% trước khi kiểm định Chương `N+1`).
    - **`write_anthology_workflow.py` (Pipeline Anthology v2.0 Fan-Out / Serial-Merge — Kho sưu tầm mở / Tuyển tập hồ sơ độc lập):**
      - Tự nhận diện vai trò khung hồ sơ (`standalone` / `open` / `middle` / `close`), tự trích xuất năm bối cảnh Tầng A động (không hardcode năm), tự dò thư mục đa-layout và khóa chống lệch mốc 2 tầng (Tầng A lịch sử / Tầng B hiện tại) trong `Continuity Delta`.
      - **Fan-Out song song nhiều Hồ Sơ độc lập (`fanout=true`):** Khi batch có `>= 2` Hồ Sơ độc lập (qua `count` hoặc `chapters`), chạy `parallel()` toàn bộ Pha 0→1→2+2B cho từng Hồ Sơ độc lập (trong cùng 1 Hồ Sơ nhiều chương vẫn chạy tuần tự nội bộ và ghép Mục 2 race-free từ chương liền trước của chính Hồ Sơ đó).
      - **2 Critic Anthology song song:** `Critic-Logic · inherit` (xác thực thời đại Tầng A, kỷ luật *Mystery Folklore* không giảng luật siêu nhiên, *Plot Twist Cameo* gọn lạnh, cách ly POV & Cross-Links) `||` `Critic-Craft · flash` (khung 3 phần, phân hóa giọng Tầng B/Tầng A, khóa trượt đại từ hội thoại, chất văn dân gian & vệ sinh TTS).
      - **Serial-Merge Pha 3 tuần tự 1 lượt & Build Dashboard 1 lần:** Đối soát liên chương 14 cổng (tự vá nhẹ Delta nếu cần) → chạy tuần tự `Anthology Clerk (flash)` + `sync-novel-chapter.py --audit-gate --skip-build` theo thứ tự số chương tăng dần → chỉ build Dashboard & `--sync-check` đúng 1 lần ở chương cuối batch.

---

## 8. Bảng lệnh tra cứu nhanh

> Thay `python3` bằng `py -3` hoặc `python` trên Windows. Nếu `novels/` chỉ có **đúng 1 bộ truyện**, bạn có thể bỏ `--project novels/01-ten-bo`.

```bash
# 1. Khởi tạo bộ truyện mới (tạo config + scaffold + chép đủ 8 file mẫu)
python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --init-config --scaffold --preset generic --title "Tên Truyện"

# 2. Xuất gói ngữ cảnh O(1) trước khi viết chương kế tiếp
python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --context-pack

# 3. Kiểm định 14 cổng cho chương mới nhất (kèm đối chiếu tồn kho & timeline với Ch. N-1)
python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --latest

# 4. Kiểm định toàn bộ kho chương + thống kê nhịp văn, mật độ thoại, nạng từ
python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --all --stats

# 5. Kiểm toán dàn khung tương lai (Cổng 14)
python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --audit-outline

# 6. Đồng bộ 0-token sau khi viết xong & đã cập nhật so-cai-nhat-quan.md
python3 tools/sync-novel-chapter.py --project novels/01-ten-bo --latest --audit-gate --extra-updated so-cai-nhat-quan.md

# 7. Xuất Ebook .epub tối ưu đọc điện thoại & nghe TTS tiếng Việt
python3 tools/build-novel-ebook.py --project novels/01-ten-bo --author "Bút Danh"
```

---

## 9. Giấy phép

Phát hành theo giấy phép [MIT License](./LICENSE). Bạn có thể tự do sử dụng, tùy biến theo gu sáng tác riêng và chia sẻ lại kèm giữ nguyên thông báo bản quyền.
