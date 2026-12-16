# Thư Mục Các Bộ Truyện (`novels/`)

Mỗi bộ truyện sống trong một thư mục con độc lập dạng `01-<ten-bo>/`, `02-<ten-bo>/`… tự chứa trọn bộ World Bible, Sổ Cái Nhất Quán, dàn khung, cấu hình kiểm định `novel-audit.config.json`, `tien-do.json`, chương viết (`chuong/`) và kho lạnh (`luu-tru/`).

## Khởi tạo bộ truyện đầu tiên

Chạy từ thư mục gốc `novel-writing-kit/`:

```bash
python3 tools/audit-novel-chapter.py \
  --project novels/01-ten-bo \
  --init-config --scaffold \
  --preset co-trang-tien-hiep \
  --title "Tên Truyện Của Bạn"
```

*(Các preset hỗ trợ: `dark-fantasy-quy-bi`, `co-trang-tien-hiep`, `do-thi-viet-nam`, `trinh-tham-kinh-di`, `sci-fi`, `generic`.)*

## Danh sách các bộ truyện của bạn

| # | Bộ truyện | Thể loại / Preset | Tiến độ | Thư mục |
| :-: | :--- | :--- | :--- | :--- |
| 01 | *(chưa khởi tạo)* | | | `novels/01-<ten-bo>/` |
