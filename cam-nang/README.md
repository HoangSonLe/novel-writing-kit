# Cẩm Nang Sáng Tác Chung — Dùng Lại Cho Mọi Bộ Truyện

> Bộ luật, công thức, checklist và file mẫu **không gắn với bộ truyện cụ thể nào**. Mọi bộ mới trong thư mục `novels/` khởi động từ đây. Nội dung được đúc rút qua thực chiến viết tiểu thuyết trường thiên tiếng Việt cùng AI, đã khái quát hóa hoàn toàn và thay bằng ví dụ trung tính để áp dụng cho mọi thể loại.

---

## 1. Bản đồ cẩm nang

| File | Trả lời câu hỏi | Khi nào mở |
| :--- | :--- | :--- |
| [01-thiet-luat-cot-loi.md](./01-thiet-luat-cot-loi.md) | Truyện hay cần tuân theo luật gì? Lấy cảm hứng từ đâu? | Giai đoạn 0 (định vị bộ mới) · khi tranh luận hướng đi lớn |
| [02-ky-thuat-van-chuong.md](./02-ky-thuat-van-chuong.md) | Viết từng câu, từng cảnh thế nào cho ra chất văn và không có mùi AI? | Mỗi lần viết hoặc biên tập chương |
| [03-kien-truc-truong-thien.md](./03-kien-truc-truong-thien.md) | Dựng thế giới, hệ sức mạnh, dàn nhân vật, arc, chiến đấu và thế lực thế nào để chạy bền hàng trăm chương? | Khi dựng World Bible, lộ trình arc, hồ sơ nhân vật |
| [04-quy-trinh-va-checklist.md](./04-quy-trinh-va-checklist.md) | Thứ tự thao tác, lệnh tool, checklist trước/sau chương, cuối Chặng/Hồi/Quyển | Mỗi phiên làm việc |
| [05-kho-tac-pham-va-lego.md](./05-kho-tac-pham-va-lego.md) | *(Tra cứu nguội — không nạp khi viết chương)* 380+ tác phẩm (Top 10 webnovel TQ, văn học 8 khu vực, 160+ Game · Anime · Phim · Comics Marvel/DC/Image), 12 thể loại & Ma trận Lego Nguyên Sang chuẩn sạch bản quyền phim | Khi lên ý tưởng bộ mới, kiểm tra sạch IP (Studio E&O), trộn thể loại, gỡ bí cơ chế |
| [mau/](./mau/) | File khung trống để chép sang bộ mới | Khi khởi tạo bộ truyện mới |

### Các file mẫu trong `mau/`

| Mẫu | Chép sang bộ mới thành | Ghi chú |
| :--- | :--- | :--- |
| [thiet-lap-co-ban.md](./mau/thiet-lap-co-ban.md) | `thiet-lap-co-ban.md` | Giai đoạn 0: định vị, ràng buộc, chọn DNA, ghi đè luật riêng |
| [story-bible.md](./mau/story-bible.md) | `story-bible.md` | Khóa giọng, quy ước viết, trục thế giới, xưng hô, nhật ký liên thông |
| [so-cai-nhat-quan.md](./mau/so-cai-nhat-quan.md) | `so-cai-nhat-quan.md` | Sổ Cái Nóng đủ 6 bảng; tiêu đề đã khớp `--context-pack` |
| [ho-so-nhan-vat.md](./mau/ho-so-nhan-vat.md) | `ho-so-nhan-vat.md` | Hồ sơ 5 chiều + khung vai trò Cách B |
| [he-thong-suc-manh.md](./mau/he-thong-suc-manh.md) | tên tùy bộ (vd `he-thong-<ten>.md`) | Bậc, cái giá, trần, khắc chế, thang hoành tráng |
| [he-thong-the-luc.md](./mau/he-thong-the-luc.md) | `he-thong-the-luc.md` | Phe phái, kinh tế, thang chức danh |
| [lo-trinh-cac-arc.md](./mau/lo-trinh-cac-arc.md) | `lo-trinh-cac-arc.md` | **Giữ đúng tên** để Cổng 14 (`--audit-outline`) quét được |
| [dan-khung-hoi.md](./mau/dan-khung-hoi.md) | `dan-khung-qX-hoiY.md` | Một file mỗi Hồi; tên phải khớp `dan-khung-*.md` để Cổng 14 quét được |

---

## 2. Phân vai giữa Cẩm nang, Skill và Tool

| Thành phần | Vị trí | Vai trò |
| :--- | :--- | :--- |
| **Cẩm nang (thư mục này)** | `cam-nang/` | Kho luật & công thức (*cái gì* và *vì sao*). Nguồn chuẩn cho kiến trúc trường thiên, thiết luật và file mẫu. |
| **Skill viết chương** | [skills/sang-tac-va-bien-tap-tieu-thuyet.md](../skills/sang-tac-va-bien-tap-tieu-thuyet.md) & [Bản lõi nóng O(1)](../skills/ban-loi-nong-o1.md) | Kỷ luật thực thi từng chương (*làm thế nào*): 5 kỷ luật bung dàn ý, kỹ thuật văn, bộ lọc mùi AI, quy trình 5 bước. Nguồn chuẩn cho mọi thứ diễn ra *bên trong* một chương. |
| **Tool kiểm định & đồng bộ** | [tools/audit-novel-chapter.py](../tools/audit-novel-chapter.py) · [sync-novel-chapter.py](../tools/sync-novel-chapter.py) | 14 cổng cơ học 0 token, gói `--context-pack` O(1), đồng bộ tự động 0 token, 6 preset thể loại. |
| **Dữ liệu riêng từng bộ** | `novels/01-<ten-bo>/`, `novels/02-<ten-bo>/`… | World Bible, Sổ Cái, dàn khung, chương. Không chép ngược chi tiết riêng vào cẩm nang. |

Khi hai nguồn nói khác nhau: **luật riêng trong `story-bible.md` của bộ đang viết thắng cẩm nang**, nhưng mọi ghi đè phải được ghi rõ ở mục "Ghi đè luật chung" trong `thiet-lap-co-ban.md` của bộ đó.

---

## 3. Lối tắt theo tình huống

| Tình huống | Mở |
| :--- | :--- |
| Mở bộ mới | [04](./04-quy-trinh-va-checklist.md) Mục A, rồi chép `mau/` |
| Tìm ý tưởng bộ mới / trộn thể loại / tra cứu DNA & kiểm tra sạch bản quyền phim | [05](./05-kho-tac-pham-va-lego.md) (380+ tác phẩm Truyện · Văn học · Game · Anime · Phim · Comics & Ma trận Lego sạch IP) |
| Sắp viết chương | [04](./04-quy-trinh-va-checklist.md) Mục B + Skill viết chương |
| Đối thủ có vẻ "ngu" | [01](./01-thiet-luat-cot-loi.md) Thiết Luật 1 + Skill §I.3 |
| Văn đọc như máy dịch / có mùi AI | [02](./02-ky-thuat-van-chuong.md) Mục 3 |
| Không biết nên lộ bí mật lúc nào | [03](./03-kien-truc-truong-thien.md) Mục 4 |
| Trận đánh nhạt hoặc lặp | [03](./03-kien-truc-truong-thien.md) Mục 6 |
| Truyện loãng giữa Hồi | [03](./03-kien-truc-truong-thien.md) Mục 2 và Mục 8 |
| Kết Hồi, dời Sổ Cái sang kho lạnh | [04](./04-quy-trinh-va-checklist.md) Mục F |

---

## 4. Nguyên tắc nuôi cẩm nang

> Agent **chủ động** rút luật chung từ mọi góp ý của tác giả, ghi vào đây (hoặc Skill) rồi báo cáo ở cuối câu trả lời — không chờ được nhắc. Quy trình đầy đủ: [04 Mục G](./04-quy-trinh-va-checklist.md); quy tắc gốc cho mọi agent: [`CLAUDE.md`](../CLAUDE.md), mục *Nuôi Cẩm Nang Chung từ góp ý*.

1. **Bài học mới phải khái quát hóa trước khi vào đây.** Ví dụ: lỗi "nhân vật đọc số ngày lịch trong thoại" ở một bộ → ghi thành luật chung về ngày tháng trên trang, không ghi tên nhân vật.
2. **Một luật chỉ có một nơi chuẩn.** Luật thực thi trong chương sống ở Skill; luật kiến trúc sống ở `03`; cẩm nang chỉ tóm tắt và dẫn link sang Skill khi trùng.
3. **Luật mới có thể máy kiểm được** → bổ sung thêm khóa vào `novel-audit.config.json` (hoặc preset trong tool) thay vì chỉ ghi chữ.
4. Nếu dùng Git, commit rõ lý do mỗi lần cập nhật luật để dễ theo dõi quá trình tiến hóa bộ khung.
