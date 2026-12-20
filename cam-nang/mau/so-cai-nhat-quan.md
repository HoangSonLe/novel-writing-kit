# Sổ Cái Nhất Quán & Dựng Hình — 《<Tên Truyện>》

> Nguồn sự thật duy nhất (*Single Source of Truth*) cho ngoại hình, vết sẹo, đạo cụ, số học tài nguyên, dòng thời gian, phương hướng không gian và phục bút. **Giữ file dưới 260 dòng** (`ledger.maxLines`); cuối mỗi Hồi dời chi tiết sang `luu-tru/`.
>
> *(Mẫu: **không đổi tên** các tiêu đề `### 2. Sổ Tồn Kho…`, `### 3. Sổ Giao Kèo…`, `### 3B. Bảng Trigger…`, `#### B. Dòng Thời Gian…` — lệnh `--context-pack` tìm đúng các tiêu đề này. Được thêm chú thích phía sau tiêu đề.)*

---

## I. Quy tắc vận hành — bộ nhớ `O(1)` 4 tầng

1. **Tầng 1 — Ngữ cảnh nóng:** trước mỗi chương chỉ nạp đuôi chương N−1 + Continuity Delta, beats chương sắp viết, các bảng trong file này và 3–5 nhân vật có mặt (`--context-pack`).
2. **Tầng 2 — Nén cuốn chiếu:** file này chỉ giữ chi tiết của **Hồi đang viết**. Khép Hồi → dời timeline chi tiết và NPC hết vai sang `luu-tru/qX-hoiY-ledger.md`, để lại 4–6 dòng Biên Niên.
3. **Tầng 3 — Truy xuất khi callback:** nhắc lại chuyện Hồi cũ → `Grep` đúng từ khóa trong `luu-tru/` hoặc `chuong/`.
4. **Tầng 4 — Cổng tự kiểm:** sau mỗi chương chạy `audit-novel-chapter.py --latest`, rồi vòng tự kiểm ngữ nghĩa.
5. **Chuỗi đồng bộ:** `chuong/*.md` → audit → file này → `tien-do.json` → `dan-khung` → `story-bible.md` Mục 7.
6. **Quá khứ bất biến:** chi tiết đã xuất bản không được đổi nếu không có biến cố giải thích ngay trong truyện.

---

## II. Bảng 1 — Model Sheet nhân vật

### Nhóm A — Tuyến xuyên truyện & chủ chốt Quyển hiện tại

| # | Nhân vật & tuổi | Dáng người · Gương mặt · Vết sẹo cố định (ghi rõ trái/phải) | Trang phục & đạo cụ nhận diện | Tật hành vi · Mùi | Trạng thái hiện tại *(chốt Ch. N)* |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | | | | | |

### Nhóm B — NPC phụ đang hoạt động (Hồi hiện tại)

> NPC hết vai ở Hồi đã khép nằm trong `luu-tru/`.

| Tên / Vai | Vị trí & ngoại hình / dấu hiệu nhận biết | Tình trạng hiện tại |
| :--- | :--- | :--- |
| | | |

---

## III. Bảng 2 — Số học, kinh tế & dòng thời gian

### 1. Khung tiền tệ & giá chuẩn

- **Tỉ giá:** `1 <đơn vị lớn> = <x> <đơn vị vừa> = <y> <đơn vị nhỏ>`
- **Giá tham chiếu:** bữa ăn rẻ, một đêm trọ, lương ngày công, một liều thuốc, một viên đạn…

### 2. Sổ Tồn Kho Chính Xác *(chốt <giờ> ngày <DD/MM/năm> · Ch. N)*

| Hạng mục | Đầu Ch. 1 | Biến động | **Số dư chốt** |
| :--- | :---: | :--- | :--- |
| Tiền mặt | | | |
| | | | |

### 3. Sổ Giao Kèo, Lời Hứa & Đồng Hồ Đang Mở (*Active Deals & Clocks*)

| # | Giao kèo / Đồng hồ | Các bên & chiều nghĩa vụ (ai đưa / ai lo gì) | Mốc gieo | Hạn chót / Trạng thái |
| :-: | :--- | :--- | :---: | :--- |
| 1 | | | Ch. | |

### 3B. Bảng Trigger Phe Phái Đang Mở (*Active Faction Traps & Off-Screen Triggers*)

> Chỉ giữ tối đa `3–5` dòng bẫy/chốt chặn/phục kích **đang mở (`OPEN`)** của các phe ngoài POV; xóa hoặc đổi sang `CLOSED` ngay khi đã nổ/hủy để giữ trần dòng Sổ Cái. `--context-pack` **luôn nạp 100%** bảng này (không lọc theo tên nhân vật), và cổng `G13` bắt buộc cuối chương có dòng `Kiểm toán Trigger:` chốt rõ từng mã `OPEN`.

| Mã | Phe & Bố trí | Điều kiện nổ (*Trigger*) | Tác động bắt buộc (*Consequence*) | Trạng thái |
| :-: | :--- | :--- | :--- | :-: |
| TR-01 | *(trống — chỉ điền khi có bẫy đang bật)* | | | CLOSED |

### 4. Dòng Thời Gian Tuyệt Đối

> **Quy ước lịch:** <số tháng> × <số ngày> + <ngày ngoài tháng> · **Mốc 0:** <sự kiện> = `<DD/MM/năm>` (`Ngày 0`).

#### A. Biên Niên Các Hồi Đã Khép

- **Hồi 1 (`Ch. 1–N · DD/MM → DD/MM/năm`):** <4–6 dòng tóm sự kiện, số dư, ai chết, ai biết gì> — *Kho lạnh: [luu-tru/q1-hoi1-ledger.md](./luu-tru/q1-hoi1-ledger.md)*

#### B. Dòng Thời Gian Chi Tiết Hồi Đang Mở *(Hồi <Y> · `Ch. <a>–<b>`)*

- **Ch. N (*Tên Chương* · `hh:mm → hh:mm` ngày `DD/MM/năm` · Ngày X):** <biến cố cốt lõi; biến động tồn kho `+/-`; ai biết gì>

---

## IV. Bảng 3 — Bản đồ không gian & hướng quay

```text
                 [ BẮC ]
                    │
 [ TÂY ] ──── [ TRUNG TÂM ] ──── [ ĐÔNG ]
                    │
                 [ NAM ]
```

- Hướng gió chủ đạo, nguồn sáng, lối thoát của các địa điểm hay dùng.

---

## V. Bảng 4 — Sổ Phục Bút & Khẩu Súng Chekhov

| Mã | Phục bút / Bí mật | Gieo tại | Trạng thái hiện tại | Dự kiến mở / Trả |
| :---: | :--- | :---: | :--- | :--- |
| PB-01 | | Ch. | | |

---

## VI. Bảng 5 — Khái niệm công khai đã giới thiệu cho độc giả

| Khái niệm / Chức danh / Tổ chức (Loại 1) | Nhắc lần đầu | Đã neo vị thế? | Vị trí đã lồng / Kế hoạch lồng |
| :--- | :---: | :---: | :--- |
| | Ch. | | |

---

## VII. Bảng 6 — Watchlist: những điều tuyệt đối không được viết sai

1. **Số dư sống còn:** 
2. **Ngày giờ hiện tại & tuổi:** 
3. **Tiền tệ:** 
4. **Vết sẹo / tay thuận / mắt (trái–phải):** 
5. **Ai biết bí mật nào:** 

---

## VIII. Bảng 7 — Trạng thái các thế lực *(cập nhật cuối mỗi Quyển)*

| Thế lực | Thủ lĩnh hiện tại | Quan hệ với Main | Biến động gần nhất | Dư chấn ngoài màn hình |
| :--- | :--- | :--- | :--- | :--- |
| | | | | |
