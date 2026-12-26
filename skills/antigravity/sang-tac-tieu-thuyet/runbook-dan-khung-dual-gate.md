# Runbook — Dual-Gate Dàn Khung Chương Mới (Claude Fable lập & giữ Canon · Gemini Neon XHigh phản biện độ sống)

> Dùng khi người dùng nói ngắn (không cần nhớ đang ở chương / Chặng / Hồi nào):
> - **"dual-gate dàn khung tiếp"**, **"lên dàn khung tiếp"**, **"next dàn khung"**, **"rà dàn khung tiếp"** *(tự chọn nếu `novels/` chỉ có 1 bộ, hoặc kèm `--project <ten-bo>`)*.
> - Biến thể tùy chọn: thêm **"gối đầu"** (`--advance`), **"cả hồi"** (`--scope hoi`), **"hồi mới"** (`--new-hoi`), hoặc chỉ đích danh **"chương A–B"** (`--chapters A-B`).
>
> **Nguyên tắc cốt lõi (Asymmetric Dual-Gate):**
> - **Claude Fable (`--effort high`, bật `xhigh` ở Hồi chuyển Quyển / đại chiến đa phe):** giữ vai **Kiến Trúc & Canon** — dựng/rà dàn khung theo nguyên tắc **CHẶT LOGIC – MỞ DIỄN XUẤT**, giữ quyền quyết về canon, khung vĩ mô (`lo-trinh-cac-arc.md`), mốc lịch, tồn kho, khóa lore và ranh giới tri thức POV.
> - **Gemini Neon XHigh (`gemini-4-neon-xhigh` qua `agy` CLI):** giữ vai **Người Cầm Bút Phản Biện** — chỉ soi 4 trục sở trường (mạch nối từ chương trước, độ dày beat chống tua nhanh/mùi AI, độ mở diễn xuất chống thoại mẫu & câu răn đời, tính thực chiến/vật lý/không hạ trí), giữ quyền quyết về độ dày beat và khoảng thở diễn xuất.
> - **Cổng chặn cứng:** Tối đa **2 vòng phản biện**. Chỉ khi **cả Fable và Neon XHigh cùng `APPROVE`** và qua Cổng 14 `--audit-outline` (`0` lỗi đỏ) mới chốt dàn khung và mở khóa sang bước viết chương tiếp theo.

---

## Đường dẫn & Công cụ (tính từ gốc repo)

- `TOOL` = `tools/dual-gate-outline.py`
- `AUDIT` = `tools/audit-novel-chapter.py`
- `PROJ` = `novels/<ten-bo>` *(tự phát hiện nếu `novels/` chỉ có 1 bộ; truyền `--project <ten-bo>` khi có nhiều bộ)*
- `SCR` = thư mục tạm của phiên (lưu `pack.md`, `draft-r*.md`, `fable-notes-r2.md`, log Neon `.jsonl` / `.md`). **Không ghi file nháp/log vào thư mục gốc của bộ truyện.**
- `BAK` = `<PROJ>/chuong/_thu-nghiem/_dual-gate/_bak/` *(backup tự động trước khi ghi đè bất kỳ `dan-khung-*.md` nào)*
- Luôn chạy Python bằng `py -3` (Windows) hoặc `python3` (macOS/Linux) với `PYTHONUTF8=1`.

---

## Ràng buộc cứng

1. **KHÔNG viết chương truyện** trong runbook này; **KHÔNG sửa** `chuong/q*-c*.md`, `so-cai-nhat-quan.md`, `tien-do.json`.
2. **Tiết kiệm token O(1):** KHÔNG đọc toàn bộ `tien-do.json`, `so-cai-nhat-quan.md`, `lo-trinh-cac-arc.md` hay chương cũ. Dùng `TOOL pack` (0 token); chỉ `Grep` có chọn lọc vào `ho-so-nhan-vat.md`, `he-thong-*.md` khi cần kiểm chi tiết canon.
3. **Chưa `APPROVE` kép = CẤM sửa `dan-khung-*.md` chính thức.** Mọi chỉnh sửa trong Vòng 1–2 chỉ ghi vào `SCR/draft-r1.md` và `SCR/draft-r2.md`.
4. **Cấm Neon đọc file dự án:** luôn gọi Neon qua `TOOL critique` (script tự chạy `agy` trong thư mục tạm trống, khóa 0-tool-call và tự chia lô `<= 26.000` ký tự để không đụng giới hạn dòng lệnh Windows).
5. **Khóa định dạng CHẶT LOGIC – MỞ DIỄN XUẤT:**
   - **Chặt 100%:** `3–5` beat nhân–quả/chương, mốc lịch, tồn kho, khóa POV (ai biết / chưa biết gì), phục bút gieo–gặt, `Trigger` phe ngoài khung (nếu mở), bảng cấy *Anti-Forgotten-Lore* theo `cam-nang/mau/dan-khung-hoi.md`.
   - **Mở 100%:** CẤM viết sẵn thoại mẫu, CẤM viết câu triết lý/răn đời, CẤM chỉ đạo cử chỉ vi mô hay miêu tả không khí dài dòng làm bó tay lúc Neon viết.

---

## 0) Auto-Next & Nạp Gói Ngữ Cảnh (0 token)

Chạy 1 lệnh dò bước kế tiếp:

```bash
py -3 tools/dual-gate-outline.py next --json [--project "<ten-bo>"] [--advance] [--scope chang|hoi] [--chapters A-B] [--new-hoi]
```

Xử lý ngay theo trường `mode`:

- **`mode == "READY_TO_WRITE"`** *(Chặng sắp viết đã đạt Dual-Gate `APPROVE` và hash chưa đổi)*:
  - **DỪNG ngay** — không đốt token rà lại vô ích.
  - Báo cho tác giả: Chặng `Ch. A–B` (`outlineFile`) **đã duyệt sẵn**; chương tiếp theo cần viết là **Chương `nextUnwrittenChapter`** (`nextWriteTargetFile`).
  - Hỏi gọn: muốn **viết tiếp Chương `N`** ngay, hay chạy `--advance` để rà gối đầu `peekNext`?

- **`mode == "REVIEW_CHANG"`** *(Chặng chứa chương chưa viết kế tiếp chưa duyệt hoặc `STALE`)* hoặc **`mode == "DRAFT_NEW_HOI"`** *(chương chưa viết kế tiếp chưa có trong bất kỳ `dan-khung-*.md` nào)*:
  - Xuất gói ngữ cảnh (0 token):
    ```bash
    py -3 tools/dual-gate-outline.py pack --out "<SCR>/pack.md" --emit-draft "<SCR>/draft-r1.md" --json [cùng các cờ ở trên]
    ```
  - Đọc `<SCR>/pack.md`.

---

## 1) Fable Rà / Lập Bản Nháp (`SCR/draft-r1.md`)

- **Nếu `mode == "REVIEW_CHANG"`:**
  - Đối chiếu `<SCR>/draft-r1.md` với: (a) mạch nối 5 đoạn cuối + `Continuity Delta` chương vừa viết; (b) trạng thái Sổ Cái & `Trigger OPEN`; (c) khóa `loreLeaksByVolume` / `knowledgeGuards` / `immutableTraits`; (d) dòng khung vĩ mô (`lo-trinh-cac-arc.md`); (e) lỗi Cổng 14 (nếu có).
  - Nếu có điểm lệch canon, lộ lore sớm, thiếu neo vĩ mô, hoặc đoạn beat bị cứng/viết thoại mẫu → sửa trực tiếp vào `<SCR>/draft-r1.md`. Nếu bản hiện có đã sạch về mặt kiến trúc, giữ nguyên `<SCR>/draft-r1.md` để gửi Neon phản biện.
- **Nếu `mode == "DRAFT_NEW_HOI"`:**
  - Dựng trọn file dàn khung Hồi mới vào `<SCR>/draft-r1.md` theo đúng khung `cam-nang/mau/dan-khung-hoi.md` trong gói, khớp 100% dòng vĩ mô Hồi đó (đối thủ chính, ẩn số, thắng thật, cái mất bắt buộc, mốc thời gian, khóa 6 trục, bảng *Anti-Forgotten-Lore* 5–8 mục), chia thành 4–5 Chặng rõ ràng.
  - Chỉ `Grep` bổ sung vào `ho-so-nhan-vat.md` / `he-thong-*.md` khi cần tra tuổi, cấp bậc, ngoại hình hoặc công thức cụ thể.

---

## 2) Phản Biện Vòng 1 — Gemini Neon XHigh

Gọi script (tự cắt lô nếu dài, tự kiểm 0-tool-call, tự retry 1 lần):

```bash
py -3 tools/dual-gate-outline.py critique --draft "<SCR>/draft-r1.md" --round 1 --volume <vol> --out-dir "<SCR>" --json [--project "<ten-bo>"]
```

- **`verdict == "ERROR"`:** DỪNG và báo lỗi gọi `agy` (tuyệt đối không tự duyệt một chiều).
- **`verdict == "APPROVE"`:** Sang thẳng **Bước 4**.
- **`verdict == "REVISE"`:** Đọc `<SCR>/neon-r1-combined.md` và sang **Bước 3**.

---

## 3) Phân Xử Lệch Vai & Phản Biện Vòng 2 (tối đa 2 vòng)

Áp đúng **Luật phân xử**:

| Loại góp ý của Neon | Bên giữ quyền quyết | Hành động bắt buộc của Fable |
| :--- | :--- | :--- |
| **Canon, mốc lịch, tồn kho, khóa lore, ranh giới POV, luật khung vĩ mô** | **Fable** | Kiểm chứng lại nguồn canon; nếu Neon hiểu nhầm canon thì **giữ nguyên** và ghi rõ dẫn chứng ngắn gọn vào `<SCR>/fable-notes-r2.md`. Nếu Neon chỉ trúng lỗi canon thật → sửa ngay. |
| **Quá tải beat (nhồi sự kiện gây tua nhanh/mùi AI), nhịp cảnh gắt/loãng, gài thoại mẫu/câu răn đời, sạn vật lý thực chiến** | **Neon** | **Tiếp thu trực tiếp:** gọt beat phụ, nới nhịp hoặc tách chương, xóa thoại mẫu/câu răn đời khỏi dàn khung. |

Ghi bản đã chỉnh vào `<SCR>/draft-r2.md` và bản ghi chú phân xử ngắn (mục nào đã tiếp thu, mục nào giữ canon vì sao) vào `<SCR>/fable-notes-r2.md`, rồi chạy Vòng 2:

```bash
py -3 tools/dual-gate-outline.py critique --draft "<SCR>/draft-r2.md" --round 2 --fable-notes "<SCR>/fable-notes-r2.md" --volume <vol> --out-dir "<SCR>" --json [--project "<ten-bo>"]
```

- **`verdict == "APPROVE"`:** Sang **Bước 4**.
- **`verdict == "REVISE"` (hết 2 vòng vẫn lệch nhau) hoặc `"ERROR"`:**
  - **DỪNG CỨNG (DEADLOCK).** KHÔNG sửa file `dan-khung-*.md` chính thức.
  - Trình **Bảng Bất Đồng Fable vs Neon** (ngắn gọn từng điểm kèm đề xuất lựa chọn A/B) để tác giả chốt trước khi sửa tiếp.

---

## 4) Trình Tác Giả Chốt, Áp Vào `dan-khung-*.md` & Khóa `approve`

Khi cả **Fable và Neon XHigh cùng `APPROVE`**:

1. **Trình gọn cho tác giả duyệt trước khi ghi file chính** (trừ khi tác giả đã cho phép auto-apply trong tin nhắn):
   - Phạm vi đã rà/lập: `<outlineFile>` · `Ch. A–B` (`1` hay `2` vòng).
   - Các điểm Fable đã chỉnh / các điểm Neon đã soi & cách xử lý (tối đa 8 gạch đầu dòng súc tích).
   - Nếu là `DRAFT_NEW_HOI`: tóm tắt khung 4–5 Chặng, Thắng thật, Cái Mất và các phục bút chính.
2. **Sau khi tác giả xác nhận (hoặc khi `REVIEW_CHANG` không đổi nội dung file gốc mà chỉ cần khóa dấu duyệt):**
   - Nếu có thay đổi file hiện hữu: sao lưu file gốc sang `<BAK>/<outlineFile>.<YYYYMMDD-HHMM>.md` trước, rồi thay **chính xác cụm Chặng mục tiêu** (giữ nguyên 100% các chương `ĐÃ VIẾT`, các Chặng khác và đúng kiểu xuống dòng CRLF/LF của file gốc — cấm tạo `\r\r\n`).
   - Nếu là `DRAFT_NEW_HOI`: lưu thẳng `<SCR>/draft-r<k>.md` thành `<PROJ>/<outlineFile>`.
   - Chạy lệnh khóa duyệt (script tự chạy Cổng 14 `--audit-outline` trước; còn lỗi đỏ sẽ báo chặn):
     ```bash
     py -3 tools/dual-gate-outline.py approve --outline "<outlineFile>" --chapters "<A-B>" --rounds <1|2> --notes "<tóm tắt ngắn>" [--project "<ten-bo>"]
     ```

---

## 5) Báo Cáo & Bàn Giao Sang Bước Viết Tiếp

Kết thúc bằng khối báo cáo ngắn:

- **Trạng thái Dual-Gate:** `APPROVED` (`Fable High/XHigh` + `Gemini Neon XHigh` · `N` vòng · Cổng 14: `0` lỗi đỏ).
- **Tệp đã khóa:** `<outlineFile>` (`Ch. A–B`) · Backup (nếu sửa): `<BAK>/...`.
- **Bước tiếp theo:** Sẵn sàng viết **Chương `nextUnwrittenChapter`** (`chuong/qV-cNN.md`) — chỉ cần nói **"viết tiếp"** (hoặc gọi `write_chapter_workflow.py` không cần truyền `next_chapter`, pipeline tự nhận đúng chương kế tiếp).
