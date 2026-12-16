# GEMINI.md — Novel Writing Kit Entry Prompt (Gemini / Antigravity)

> **Single Source of Truth:** Toàn bộ quy tắc vận hành, định tuyến 3 chế độ, nuôi cẩm nang và nguyên tắc phản biện nằm trong [`CLAUDE.md`](./CLAUDE.md). Luôn đọc `CLAUDE.md` đầu tiên ở mọi phiên làm việc (ngoại lệ duy nhất: Làn Nhanh Viết Chương `O(1)` bên dưới) và không nhân bản luật sang file này.

## Quy tắc bổ sung riêng cho Gemini / Antigravity

1. **Làn nhanh viết chương mới (`O(1)`):**
   - Khi người dùng **chỉ** nhờ viết / viết tiếp chương mới cho bộ truyện đã có thư mục trong `novels/<ten-bo>/` → bỏ qua đọc full file, ưu tiên gọi thẳng `run_workflow` với `skills/antigravity/sang-tac-tieu-thuyet/write_chapter_workflow.py` (hoặc skill cục bộ `sang-tac-tieu-thuyet` nếu đã cài trong `~/.gemini/config/skills/`).
   - Ngay khi người dùng góp ý văn phong/luật, nhờ sửa luật/tool, chuốt/review chương cũ hoặc mở bộ mới → đọc `CLAUDE.md` trước khi thực hiện.
2. **Đóng gói Ebook chỉ khi được yêu cầu:** Không tự chạy `tools/build-novel-ebook.py` trong vòng lặp viết chương thông thường; chỉ chạy khi người dùng yêu cầu xuất `.epub`.
3. **Giữ sạch repo:** Không tạo thư mục cấu hình cục bộ kiểu `.agents/` bên trong repo; cài skill cục bộ ở `~/.gemini/config/skills/`.
