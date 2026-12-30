# 04 — Quy Trình & Checklist

> Thứ tự thao tác cho mọi bộ truyện: khởi tạo, vòng lặp mỗi chương, chuỗi đồng bộ, đặt tên file, bảng lệnh và các mốc cuối Chặng/Hồi/Quyển. Kỷ luật chi tiết bên trong một chương (5 kỷ luật bung dàn ý, vòng tự kiểm 11 điểm) nằm ở [Skill viết chương](../skills/sang-tac-va-bien-tap-tieu-thuyet.md) Mục V — file này chỉ là bản đồ thao tác.

Trong các lệnh dưới đây, `<bo>` là đường dẫn thư mục bộ truyện, ví dụ `"novels/01-ten-bo"`. Chạy từ thư mục gốc của repo (`novel-writing-kit/`). Trên macOS/Linux thay `py -3` bằng `python3`.

---

## A. Khởi tạo bộ truyện mới (Giai đoạn 0 → 1)

### A.1. Giai đoạn 0 — Định vị (chưa viết chữ nào của truyện)

1. Tạo bộ mới dưới thư mục `novels/01-<ten-bo>/` bằng lệnh `--init-config --scaffold` (tự động chép sẵn 8 file mẫu từ `cam-nang/mau/` + sinh `novel-audit.config.json`, `tien-do.json`, `chuong/`, `luu-tru/`).
2. Mở `thiet-lap-co-ban.md`, chốt đủ **7 thông số định vị** ở [01](./01-thiet-luat-cot-loi.md) Mục 1. Thiếu thông số nào thì hỏi tác giả.
3. Chọn **3–6 mảnh DNA** từ [01](./01-thiet-luat-cot-loi.md) Mục 4 (hoặc tra sâu hơn ở [05](./05-kho-tac-pham-va-lego.md)); ghi mỗi mảnh sẽ dùng vào cơ chế nào.
4. Chọn thang quy mô ([03](./03-kien-truc-truong-thien.md) Mục 1) và tỉ lệ nhịp ([03](./03-kien-truc-truong-thien.md) Mục 2).
5. Ghi mọi luật chung bị đổi vào mục **"Ghi đè luật chung"**.

**Cổng ra Giai đoạn 0:** tóm được truyện trong 2 câu; biết Main muốn gì, sợ gì, thiếu gì; biết bí mật tầng cao nhất.

### A.2. Dựng khung thư mục & config (1 lệnh duy nhất)

```powershell
# Tự tạo config + chuong/ + luu-tru/ + tien-do.json + chép đủ 8 file mẫu từ cam-nang/mau/
py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --init-config --scaffold --preset <preset> --title "<Tên Truyện>"
```

| Preset | Hợp với |
| :--- | :--- |
| `dark-fantasy-quy-bi` | Huyền huyễn u tối, quỷ bí, phương Tây cận đại (luật ngặt nhất: 2.000–3.500 chữ linh hoạt *Zero Padding*, khóa mùi nhật ký, chống lặp kính ngữ & thiếu thoại) |
| `co-trang-tien-hiep` | Cổ trang, tiên hiệp, cung đấu |
| `do-thi-viet-nam` | Đô thị, đời thường Việt Nam |
| `trinh-tham-kinh-di` | Trinh thám, kinh dị hiện đại |
| `sci-fi` | Khoa học viễn tưởng |
| `generic` | Còn lại; 2.000–3.500 chữ linh hoạt, ít khóa |

### A.3. Giai đoạn 1 — Dựng World Bible (trước Chương 1)

Làm theo thứ tự, mỗi bước dựa trên bước trước:

1. `story-bible.md` — giọng, ngôi kể, hệ xưng hô ([02](./02-ky-thuat-van-chuong.md) Mục 2), trục tư tưởng, lịch, tầng lớp ([03](./03-kien-truc-truong-thien.md) Mục 10).
2. Hệ sức mạnh — bậc, cái giá, trần, khắc chế ([03](./03-kien-truc-truong-thien.md) Mục 5–6).
3. `he-thong-the-luc.md` — phe phái, trục xung đột, thang chức danh ([03](./03-kien-truc-truong-thien.md) Mục 9).
4. `lo-trinh-cac-arc.md` — tháp bí mật, lộ trình mở khóa, ma trận chống loãng, bi kịch ([03](./03-kien-truc-truong-thien.md) Mục 3, 4, 8).
5. `ho-so-nhan-vat.md` — hồ sơ 5 chiều cho nhân vật xuyên truyện + Quyển 1; khung vai trò cho các Quyển sau ([03](./03-kien-truc-truong-thien.md) Mục 7).
6. `dan-khung-q1-hoi1.md` — chia Chặng, đánh số chương, beats và lập **Bảng Cấy Tài Sản World Bible Hồi (*Anti-Forgotten-Lore Gate*)** gồm `5–8` tài sản đã thiết kế trong World Bible (đặc trưng thế lực, địa danh, dị tượng, di vật, phương tiện, tầng lớp…) sẽ được cấy tự nhiên trên trang trong Hồi đó (chống điểm mù của quy trình ngữ cảnh `O(1)` khiến thiết lập đắt bị "chết trên giấy").
7. Điền `novel-audit.config.json`: `loreLeaksByVolume`, `globalBannedTerms`, `immutableTraits`, `homophonePairs`, `trackedResources`, `worldRules`, `outlineAudit.milestoneChapters` và `lockedFacts`.
8. Viết **đoạn văn mẫu khóa giọng** ([02](./02-ky-thuat-van-chuong.md) Mục 8) và dán vào `story-bible.md`.

**Cổng ra Giai đoạn 1:** chạy `--audit-outline` sạch lỗi; Sổ Cái có tồn kho đầu truyện và đồng hồ đếm ngược đầu tiên.

---

## B. Vòng lặp mỗi chương

### Bước 1 — Nạp ngữ cảnh nóng `O(1)` (Tự động 100% · ~9,5K–10K token)

**Không đọc lại các chương cũ và không mở full `tien-do.json`, `story-bible.md`, `so-cai-nhat-quan.md` hay `dan-khung-*.md`.** Chạy:

```powershell
py -3 tools/audit-novel-chapter.py --project <bo> --context-pack
```

*(Thêm `--next-chapter <N>` nếu muốn chỉ định số chương khác chương kế tiếp; thêm `--json` cho pipeline tự động.)*

Gói **Surgical Context Pack** tự động trích đủ toàn bộ mảnh cần viết:
- beat đúng Chương `N` từ `dan-khung-*.md` + điểm dừng cứng chống viết lấn Chương `N+1` + kỷ luật khóa cứng đầu Hồi;
- đuôi Chương `N-1` + `Continuity Delta`, Sổ Tồn Kho, Sổ Giao Kèo, **Bảng Trigger Phe Phái đang mở (`### 3B` · luôn nạp 100%, không bị bộ lọc nhân vật cắt)** & 3 mốc timeline gần nhất;
- lọc phẫu thuật đúng **3–5 nhân vật xuất hiện trong beat** từ Bảng 1 Sổ Cái + Bản đồ không gian + Bảng 4 Sổ Phục Bút + Bảng 6 Watchlist;
- trích đúng **Voice Sample + khóa xưng hô** của các nhân vật đó từ `story-bible.md` (có guard tự cảnh báo Lore Loại 2) + ràng buộc `novel-audit.config.json` + callback tự động từ `luu-tru/` (theo cả số chương lẫn tên NPC lưu trữ).

Kết hợp với bản luật viết gọn [Bản lõi nóng O(1)](../skills/ban-loi-nong-o1.md) (~1,5–2K token dương tính V3) và `--context-pack` chế độ Slim mặc định (tự nén lịch sử tích lũy dài trong Sổ Cái) → tổng ngữ cảnh giữ sạch **~8–12K token** dù truyện dài hàng nghìn chương *(giải phóng băng thông suy nghĩ cho nhà văn thay vì ngộp 30K+ token sổ sách)*. Trên Antigravity, toàn bộ Bước 1–4 + Mục C được tự động hóa bằng `run_workflow` **100% `inherit` (0 `flash`)** (viết kèm *Sổ Tay Cảnh* + phản biện Logic/Craft/Humanizer + ghi Sổ Cái + Python 0-token đồng bộ).

### Bước 2 — Phân cảnh & viết nháp

Theo Skill Mục V Bước 2 và 5 kỷ luật bung dàn ý. Lưu vào `chuong/qX-cNN.md`.

### Bước 3 — Tự kiểm 2 pha

```powershell
py -3 tools/audit-novel-chapter.py --project <bo> --latest
```

- **Pha A (máy):** sửa đến khi hết lỗi đỏ. Cảnh báo vàng thì đọc và quyết định.
- **Pha B (người/AI đọc):** vòng tự kiểm 11 điểm trong Skill — chống hạ trí đối thủ, xưng hô, nhân vật biết vượt POV, số học/tồn kho, câu kết triết lý.

### Bước 3.5 — Đồng bộ ngược dàn khung

- Chương vừa viết lệch kế hoạch (giao kèo đến sớm/muộn, mất đồ, vết thương dài ngày, đổi tuổi/mốc hẹn) → **sửa ngay các beat tương lai** trong `dan-khung-*.md`.
- Tool báo `[FORWARD AUDIT DUE]` (chạm mốc cuối Chặng) → chạy `--audit-outline` và soát **6 trục** ở [03](./03-kien-truc-truong-thien.md) Mục 3.3.

### Bước 4 — Chốt chương với Continuity Delta

Cuối file chương, sau một dòng `---`, thêm khối hậu trường (tool đọc khối này để kiểm timeline và tồn kho):

```markdown
---

## Continuity Delta

- Thời gian / Địa điểm kết chương: 20h30 ngày 14/03/812 · gác mái nhà trọ phố Cối Xay.
- Trạng thái nhân vật & Vật phẩm / Cái giá vừa trả: Main rạn xương sườn trái; còn 7 xu, 3 viên đạn bạc.
- Thông tin / Phục bút vừa gieo hoặc vừa lộ: bức thư có dấu sáp xanh (chỉ Main biết).
- Kiểm toán Trigger *(bắt buộc khi Sổ Cái có mã `OPEN`)*: `TR-01`: CHƯA CHẠM TRIGGER (Main chưa rẽ hướng đông) · `TR-02`: KÍCH HOẠT (khóa cửa nam, ép Main bỏ đường rút).
- Điểm dừng: Main đứng trước cửa, nghe tiếng gõ thứ hai.
```

| Dòng | Bắt buộc | Tool đọc gì |
| :--- | :-: | :--- |
| Chứa chữ **"Thời gian"** | Có | Mốc ngày cuối cùng dạng `DD/MM` hoặc `DD/MM/năm` → kiểm ngày không đi lùi, cảnh báo nhảy > 30 ngày |
| Chứa chữ **"Trạng thái"** | Có | Cùng các dòng có "vật phẩm"/"tài nguyên": số dư các khóa `trackedResources` → đối chiếu chương N−1 |
| Chứa chữ **"Kiểm toán Trigger"** + đủ mã `OPEN` | Khi có Trigger `OPEN` | Kiểm mọi bẫy/chốt chặn đang mở ở `### 3B` Sổ Cái đều có chốt trạng thái (`KÍCH HOẠT` / `CHƯA CHẠM TRIGGER` / `HỦY`), chống bỏ quên phe thứ 3 |
| Ít nhất một trong: **Điểm dừng / Thông tin / Phục bút / Nhân vật / Diễn biến** | Có | Kiểm sự hiện diện |

Ngày trong khối Delta luôn viết số (cho máy), dù trong thân chương tránh đọc số ngày lịch ([02](./02-ky-thuat-van-chuong.md) Mục 3.3). Ebook và dashboard tự cắt khối này trước khi xuất.

---

## C. Chuỗi đồng bộ sau mỗi chương (0-Token Sync Engine)

Thứ tự cố định — bỏ một mắt xích là `--sync-check` sẽ bắt:

```text
chuong/qX-cNN.md  (đã có Continuity Delta)
  → audit-novel-chapter.py --latest sạch lỗi
  → so-cai-nhat-quan.md   (Tồn kho · Giao kèo · 1 dòng timeline · trạng thái nhân vật · Watchlist)
  → [Tùy chọn nếu lệch dàn khung/canon mới] sửa beat tương lai dan-khung-*.md / story-bible.md Mục 7
  → py -3 tools/sync-novel-chapter.py --project <bo> --latest --audit-gate [--meta-json patch.json]
      ↳ tự chạy 14 cổng kiểm định trước (còn lỗi đỏ thì chặn sync, không ghi gì)
      ↳ tự động 0-token: upsert tien-do.json (bảo toàn trường viết tay khi chạy lại, giữ tiền tố kỷ nguyên mocNienBieu)
      ↳ chương mới nên truyền `--meta-json` có `giaiDoan` (viết lại từ Mục 7 của `--context-pack`; script tự đếm lại `Tổng N chương · X chữ`) + `logSummary` + các trường tùy biến trong `metaExtras` khi chương làm đổi
      ↳ tự đánh dấu ĐÃ VIẾT trong dan-khung-*.md + ghi nhật ký tùy chọn (`--log-file`) + chạy `paths.dashboardScript` (nếu bộ có khai báo) + `--sync-check`
```

Kiểm đồng bộ riêng lẻ (nếu cần): `py -3 tools/audit-novel-chapter.py --project <bo> --sync-check`.

### C.2. Kỷ luật biên tập & viết lại chương cũ (*Edit-Safety & Blind Fresh Rewrite V3*)

Khi sửa chương cũ đã viết, phân biệt rõ 2 chế độ:

- **Chế độ 1 — Sửa phẫu thuật nhẹ** (chương vốn đã sạch giọng, chỉ sửa chính tả/canon nhỏ): nạp lại `story-bible.md` + `novel-audit.config.json`, chỉ sửa đúng điểm lỗi, giữ nguyên xương sống và rà `git diff`.
- **Chế độ 2 — Viết mới "mù bản cũ" (*Blind Fresh Rewrite V3.2 — `parallel(3)`, 0 `flash`*)** khi chương cũ lộ nặng mùi AI (bố cục flycam, nhồi tính từ đồ vật, định nghĩa kiểu từ điển, lặp `—` / `trái–phải` / giọng báo cáo) — vì đọc bản AI cũ rồi chuốt lại thường chỉ ra "AI nhẹ" do dính nguyên khung câu cũ:
  1. **Pha A (Trích bảng dữ kiện 2 luồng cô đọng `<= 1.500` chữ — `High`/`inherit`):** Đọc chương `N` gốc + **5 đoạn cuối `Ch. N-1`** + **5 đoạn đầu `Ch. N+1`** để tách rõ: *(a) Sườn cảnh tự do diễn xuất* (để Pha B viết thoại & hành động tự nhiên sống động), và *(b) Kho Chi Tiết Lớn Bắt Buộc Giữ* (hồi tưởng lớn, khẩu khí đặc trưng, vật phẩm/tên lịch) + *Khóa Cấm Sai* (ranh giới tri thức POV cả nhân vật phụ đang ẩn náu, mọi tên riêng nối sang đầu `Ch. N+1`, đại từ theo tuổi, từ hiện đại sót cần tẩy sạch).
  2. **Pha B (Viết mới hoàn toàn — `inherit`, MÙ BẢN CŨ):** Nhà văn **TUYỆT ĐỐI KHÔNG đọc file `Ch. N` gốc**, tự do sáng tạo văn phong & đối thoại sống động từ Fact Sheet + [Bản lõi nóng O(1)](../skills/ban-loi-nong-o1.md), dệt đủ mọi chi tiết lớn, giữ trọn đất diễn. Được tự thêm cảnh, chi tiết, thoại hay mẩu quá khứ ngoài Fact Sheet để văn sống (**tự thêm đúng là giữ**), miễn là không trái canon hay sự kiện đã viết ở chương trước/sau, không để nhân vật thấy hay biết điều chưa thể biết, không lộ tri thức bị khóa, không sai vật lý hay mốc thời gian. Riêng khi kể lại sự kiện đã diễn ra ở chương cũ, phần thêm phải khớp đúng cách chương đó đã viết, kể cả những gì POV lúc ấy thấy được (thay luật cũ *No Backstory Invention*; Pha B mù chương cũ nên đây là chỗ dễ sai nhất, Pha C phải đối chiếu).
  3. **Pha B.5 + Pha C (*Pre-Audit 0-token* + *Full-Original Surgical Diff* — `inherit`):** Ghép `Continuity Delta` và chạy trước 14 cổng `audit-novel-chapter.py` (0 token), đưa danh sách lỗi vào cùng 1 lượt Pha C đối chiếu bản mới trực tiếp với **toàn văn chương `N` gốc** + 5 đoạn `Ch. N-1`/`N+1` — **tuyệt đối không phá văn phong linh động của Pha B**. Pha C chỉ bắt lỗi làm gãy truyện: canon/số đếm, POV nhân vật phụ, phần tự thêm sai (theo điều kiện ở Pha B), vật lý/trình tự, mốc thời gian, thiếu tên nối sang `Ch. N+1`, phục bút bị rơi, từ hiện đại sót. Cộng thêm **tối đa 3 chi tiết đắt bị rơi mỗi chương** (thoại có khẩu khí riêng, cử chỉ "bụi đời", hình ảnh lạ chỉ bộ này có). Khác bản gốc về câu chữ, câu cụt, thêm bớt chi tiết nhỏ là chủ ý, **không chuốt theo luật**, vì chuốt theo luật chính là nguồn mùi AI. Phần tự thêm đúng thì giữ; nếu nó có hệ quả cho chương sau (người, vật, nợ, cái chết, quan hệ, địa danh) thì ghi lại để các chương sau khớp. Lỗi 14 cổng để vòng tái kiểm xử lý. Nếu soát bằng model khác, model soát chỉ trả danh sách lỗi, còn model đã viết Pha B tự vá để cả chương giữ một giọng; sau đó tái kiểm 14 cổng 0-token, chạy song song lô `max_parallel=3` (mặc định `dry_run=true` vào `chuong/_thu-nghiem/`) rồi đồng bộ tuần tự qua `sync-novel-chapter.py --no-outline --audit-gate`.
  4. **Soát chéo cả lô (sau khi viết xong cả lô, trước khi áp):** soát từng chương riêng thì không thấy khuôn lặp giữa các chương, nên đọc liền đoạn kết chương và câu mở cảnh của cả lô để bắt: *(a)* kết chương cùng một khuôn (vd thổi tắt đèn rồi bóng tối ập xuống); *(b)* câu mở cảnh lặp một công thức (thời tiết + chỗ ẩm tối + ánh đèn hay lửa than + mùi); *(c)* nhân vật giải thích thẳng vì sao mình chọn cách làm, thay vì để lộ qua hành động hay thoại ngầm. Khuôn nào gặp từ 2 lần trở lên trong lô thì giữ chỗ đắt nhất, các chỗ còn lại đổi cách kết hoặc cách mở. Hình ảnh cố ý lặp làm mô-típ (thưa, mỗi lần mang nghĩa khác) thì giữ.

---

## D. Đặt tên file & cấu trúc thư mục

```text
novel-writing-kit/
├── README.md                    ← hướng dẫn tổng quan, Quick Start & các lưu ý quan trọng
├── CLAUDE.md · GEMINI.md · AGENTS.md  ← quy tắc vận hành cho AI Agent
├── cam-nang/                    ← luật chung + mau/ (không chứa dữ liệu bộ nào)
├── skills/                      ← Skill đầy đủ + Bản lõi nóng O(1) + Antigravity workflow
├── tools/                       ← 3 script Python 0-token (audit · sync · build-ebook)
├── exports/                     ← nơi xuất file .epub
└── novels/
    ├── 01-<ten-bo-1>/
    └── 02-<ten-bo-2>/
        ├── README.md            ← trạng thái bộ, link các file (tùy chọn)
        ├── thiet-lap-co-ban.md  ← định vị + Ghi đè luật chung
        ├── story-bible.md
        ├── he-thong-suc-manh.md ← hệ sức mạnh (có thể đổi tên theo bộ)
        ├── he-thong-the-luc.md
        ├── ho-so-nhan-vat.md
        ├── lo-trinh-cac-arc.md  ← giữ đúng tên (Cổng 14)
        ├── dan-khung-q1-hoi1.md ← mẫu dan-khung-*.md (Cổng 14)
        ├── so-cai-nhat-quan.md  ← Sổ Cái Nóng < 260 dòng
        ├── tien-do.json
        ├── novel-audit.config.json
        ├── chuong/q1-c01.md …
        └── luu-tru/q1-hoi1-ledger.md …
```

| Quy ước | Mẫu | Ghi chú |
| :--- | :--- | :--- |
| File chương | `q1-c07.md` | Số Quyển + số chương toàn truyện, không đệm 0 cho Quyển; chương đệm 2 chữ số |
| Dòng đầu chương | `# Chương 7: Tên Chương` | Tên 3–6 chữ, không `&`, `/`, không spoil |
| Dàn khung | `dan-khung-q1-hoi2.md` | Một file mỗi Hồi |
| Kho lạnh | `luu-tru/q1-hoi1-ledger.md` | Timeline chi tiết + NPC hết vai của Hồi đã khép |
| Tài sản xuất bản | `exports/<ten-bo>.epub` | Tách ngoài thư mục bộ truyện |

---

## E. Bảng lệnh

| Mục đích | Lệnh (thêm `--project novels/<ten-bo>`) |
| :--- | :--- |
| Kiểm chương mới nhất (kèm đối chiếu N−1) | `py -3 tools/audit-novel-chapter.py --project <bo> --latest` |
| Kiểm một chương | `py -3 tools/audit-novel-chapter.py --project <bo> --chapter q1-c07.md` |
| Kiểm toàn kho + timeline + tồn kho + sync + dàn khung | `py -3 tools/audit-novel-chapter.py --project <bo> --all` |
| Thống kê nhịp văn, thoại, nạng từ | `py -3 tools/audit-novel-chapter.py --project <bo> --all --stats` |
| Gói ngữ cảnh phẫu thuật `O(1)` trước khi viết | `py -3 tools/audit-novel-chapter.py --project <bo> --context-pack` *(tùy chọn `--next-chapter N`, `--tail-words W`, `--json`)* |
| Đồng bộ 0-token sau khi viết (`tien-do.json`, `ĐÃ VIẾT`, `--sync-check`) | `py -3 tools/sync-novel-chapter.py --project <bo> --latest --audit-gate` *(tùy chọn `--chapter q1-c07.md`, `--meta-json patch.json`, `--dry-run`, `--json`)* |
| Đồng bộ `chuong/` ↔ `tien-do.json` ↔ Sổ Cái | `py -3 tools/audit-novel-chapter.py --project <bo> --sync-check` |
| Kiểm toán dàn khung tương lai (Cổng 14) | `py -3 tools/audit-novel-chapter.py --project <bo> --audit-outline` |
| Xuất Ebook `.epub` chuẩn TTS tiếng Việt | `py -3 tools/build-novel-ebook.py --project <bo> --author "<Bút Danh>"` |
| Ép số Quyển cho bộ lọc lore | Thêm `--volume 2` |
| Cho phép đại từ cổ ở cảnh thần cấp | Thêm `--allow-high-tier` |
| Xuất JSON cho tự động hóa | Thêm `--json` |
| Khởi tạo bộ mới (kèm 8 file mẫu + config + scaffold) | `py -3 tools/audit-novel-chapter.py --project <bo> --init-config --scaffold --preset <preset> --title "<Tên>"` *(thêm `--force` để ghi đè)* |

> **Mẹo:** Nếu thư mục `novels/` chỉ có **đúng 1 bộ truyện**, bạn có thể bỏ qua `--project <bo>` — tool sẽ tự nhận diện bộ duy nhất đó.

---

## F. Mốc cuối Chặng / Hồi / Quyển

### F.1. Cuối Chặng (7–10 chương)

- [ ] Chạy `--audit-outline`; soát 6 trục ([03](./03-kien-truc-truong-thien.md) Mục 3.3) cho các Chặng còn lại của Hồi.
- [ ] Chặng vừa qua có ít nhất 1 trận Main bị động không (tỉ lệ 45/35/20)?
- [ ] Có lặp mô-típ trận hay mô-típ mở chương không?
- [ ] **Chống vòng lặp cày–rèn–buff (*Anti-Treadmill*):** Chặng vừa qua có đổi phương thức giải quyết so với Chặng trước (không lặp công thức `gặp khó → rèn/buff → vượt ải`) và có thay đổi vĩnh viễn ít nhất 1 trục hiện trạng phi-chỉ-số (quan hệ / vị thế / tầng sự thật / cục diện phe) không?
- [ ] **Ngưỡng chấp nhận thế giới quan (*Anti-Truman-Show*):** Có đoạn nào mang mùi "thế giới tự dọn sẵn kẻ địch đúng cấp / vật liệu / cơ duyên vừa lúc Main cần" không?
- [ ] **Bảng Cấy Tài Sản World Bible (*Anti-Forgotten-Lore Gate*):** Các tài sản World Bible đã đăng ký ở đầu Hồi (`5–8` mục: di vật biểu tượng, dị tượng, đặc trưng thế lực/giai cấp, nhịp ngoài-Main) có thực sự lên trang tự nhiên chưa, hay đang bị "chết trên giấy" do thói quen chỉ nạp ngữ cảnh hẹp `O(1)`?
- [ ] Nhân vật cảnh nền / biến số đúng ngân sách Hồi chưa?
- [ ] *(Nếu là Tuyển tập Mở / Khép Cuốn):* Đếm lại quota thực tế trên bảng **Thẻ Khóa Sắc** (tỷ lệ phi-nhân-quả, ấm dị thật, điền dã/định dạng, nhịp giãn dư âm `50–60%`), kiểm `100%` Lời dẫn (`180–320`) & Hậu kiểm (`150–280`) đạt chuẩn, và rà tần suất motif bão hòa trong `crutchCaps`.

### F.2. Cuối Hồi (25–35 chương) — Nén cuốn chiếu

1. Chép toàn bộ timeline chi tiết của Hồi + NPC hết vai sang `luu-tru/qX-hoiY-ledger.md`.
2. Trong Sổ Cái Nóng, thay bằng **4–6 dòng Biên Niên Hồi** dưới `#### A. Biên Niên Các Hồi Đã Khép`, kèm link kho lạnh.
3. Mở `#### B. Dòng Thời Gian Chi Tiết Hồi Đang Mở` mới cho Hồi kế.
4. Giữ Sổ Cái **dưới 260 dòng** (tool cảnh báo khi vượt `ledger.maxLines`).
5. Cập nhật `README.md` của bộ và bảng các bộ ở README trung tâm.

### F.3. Cuối Quyển

- [ ] Cập nhật bảng **"Trạng thái các thế lực"** trong Sổ Cái.
- [ ] Rà `loreLeaksByVolume` của Quyển sau: thuật ngữ nào được mở, thuật ngữ nào vẫn khóa.
- [ ] Nâng hồ sơ nhân vật Quyển sau từ khung vai trò lên hồ sơ 5 chiều.
- [ ] Kiểm mắt xích nhân quả Quyển N → N+1 ([03](./03-kien-truc-truong-thien.md) Mục 3.1).
- [ ] Rút bài học về cẩm nang (Mục G).

---

## G. Cập nhật cẩm nang

**Khi nào:** mỗi lần tác giả góp ý, sửa, chê, khen hoặc đưa kỹ thuật mới (ở bất kỳ bộ nào), và ở mốc cuối Chặng/Hồi/Quyển (Mục F). Agent **chủ động làm rồi báo cáo**, không chờ nhắc — quy tắc gốc nằm ở [`CLAUDE.md`](../CLAUDE.md), mục *Nuôi Cẩm Nang Chung từ góp ý*.

**Phép thử luật chung:** bỏ hết tên nhân vật, địa danh, thuật ngữ riêng mà luật vẫn đúng cho một bộ khác thể loại.

0. **Kiểm chứng & phản bác trước khi tiếp thu (Bắt buộc):** Nếu góp ý của tác giả sai logic, phá canon, làm yếu truyện hoặc mâu thuẫn mục tiêu → phản bác thẳng bằng dẫn chứng cụ thể và đề xuất phương án tối ưu trước khi sửa hay ghi luật; tuyệt đối không mù quáng ghi góp ý sai vào cẩm nang.
1. **Khái quát hóa**: bỏ tên nhân vật, địa danh, thuật ngữ riêng; thay bằng ví dụ trung tính.
2. **Tìm trước khi ghi**: `Grep` cẩm nang và Skill; đã có luật tương tự thì bổ sung vào đó, không tạo bản trùng.
3. Đặt vào **đúng một nơi**: luật trong chương → Skill; kiến trúc → [03](./03-kien-truc-truong-thien.md); câu chữ → [02](./02-ky-thuat-van-chuong.md); thao tác → file này; luật nền → [01](./01-thiet-luat-cot-loi.md).
4. Máy kiểm được → thêm khóa vào `novel-audit.config.json` của bộ đang viết; nếu phải sửa code tool hoặc preset thì chỉ **đề xuất** trong báo cáo.
5. Mẫu đổi cấu trúc → sửa `mau/` tương ứng.
6. **Mâu thuẫn với luật chung đang có** → không sửa cẩm nang; ghi vào mục "Ghi đè luật chung" trong `thiet-lap-co-ban.md` của bộ đó và hỏi tác giả có nâng thành luật chung không.
7. **Báo cáo** ở cuối câu trả lời (khung chat, không ghi vào file chương):
   > 📌 **Cẩm nang chung:** đã ghi `<luật đã khái quát>` → `<file> Mục <x>` · **Chỉ riêng bộ này:** `<…>` · **Cần bạn chốt:** `<xung đột / đề xuất sửa tool>`
