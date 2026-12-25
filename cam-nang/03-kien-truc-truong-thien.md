# 03 — Kiến Trúc Trường Thiên

> Cách dựng một bộ truyện **chạy bền hàng trăm đến hàng nghìn chương** mà không loãng, không mâu thuẫn, không để Main vô địch: quy mô, nhịp độ, arc, kiến trúc bí mật, hệ sức mạnh, chiến đấu, dàn nhân vật, thế lực và thế giới sống. Các con số trong file này là **mặc định đã kiểm chứng** ở bộ đầu tay; bộ mới được phép đổi, nhưng ghi lý do vào mục "Ghi đè luật chung" của `thiet-lap-co-ban.md`.

---

## 1. Quy mô & cấu trúc

### 1.1. Thang quy mô (gợi ý — chọn ở Giai đoạn 0)

| Mức | Tên | Số chương (≈3.000 chữ) | Cấu trúc | Hợp với |
| :-: | :--- | :--- | :--- | :--- |
| **0** | Truyện vừa | 30–100 | 1 Quyển · 2–4 Hồi | Thử giọng, thể loại mới, truyện một vụ án |
| **1** | Trường thiên gọn | 150–400 | 2–3 Quyển | Một hành trình rõ đầu–cuối, ít tầng bí mật |
| **2** | Trường thiên thế giới sống | 600–1.000 | 4–6 Quyển · 20–25 Hồi | Thế giới nhiều tầng, chuyển thể series nhiều mùa |
| **3** | Siêu trường thiên | 1.000+ | 6+ Quyển hoặc nhiều Bộ cùng Verse | Chỉ khi Mức 2 đã chạy ổn và còn kho bí mật đủ dày |

Quy mô lớn **không** làm truyện hay hơn. Chọn mức nhỏ nhất đủ chứa tháp bí mật (Mục 4) và lộ trình mở khóa (Mục 3).

### 1.2. Thang đơn vị

```text
Bộ (Verse) → Quyển (Arc lớn, 100–250 ch.) → Hồi (Sub-arc, 25–35 ch.) → Chặng (7–10 ch.) → Chương (1 beat chính)
```

| Đơn vị | Phải có | File |
| :--- | :--- | :--- |
| **Quyển** | Mục tiêu đóng arc + 1–2 cơ chế mới + mắt xích nhân quả sang quyển sau | `lo-trinh-cac-arc.md` |
| **Hồi** | Mục tiêu đóng Hồi, bối cảnh chính, đối thủ chính, ngân sách nhân vật cảnh nền / biến số | `dan-khung-qX-hoiY.md` (khung đầu file) |
| **Chặng** | Một cụm sự kiện có mở–thắt–mở; tên Chặng; khoảng thời gian trong truyện | `dan-khung-qX-hoiY.md` (`## Chặng N`) |
| **Chương** | Tên, POV, beats; sau khi viết đánh dấu **ĐÃ VIẾT** | `dan-khung-qX-hoiY.md` (mục đánh số) |

**Ngân sách độ tuổi và thời gian:** ghi từ đầu tổng số năm câu chuyện trải qua và tuổi các nhân vật trụ cột ở mỗi Quyển. Truyện trải hàng chục năm thì thời gian phải *thấy được* qua mùa, sự già đi, đổi thế hệ.

**Biên độ số chương có trần (*Bounded Flexibility* · `±15–20%` hai chiều):** Số chương từng Quyển/Hồi là **dải mục tiêu**, không phải con số chết làm nghẹt cốt truyện, nhưng cũng cấm thả nổi vô hạn (vì thực tế "linh hoạt không trần" gần như chỉ phình một chiều). Chỉ nới thêm chương khi phát sinh xung đột/bước ngoặt thật không thể nén (khóa chặt *Anti-Stretch Beat Density*, Mục 6.2), và **chủ động đóng Hồi sớm** nếu đã khép trọn mục tiêu thay vì bôi chữ cho đủ số tròn.

---

## 2. Nhịp độ toàn truyện

### 2.1. Tỉ lệ thế giới sống (mặc định 30 / 40 / 30)

| Phần | Nội dung | Vì sao |
| :-: | :--- | :--- |
| **~30%** | Đời sống, không khí giai cấp, chuyện riêng nhân vật phụ (ăn, chợ, sửa vặt, nghe tin đồn) | Để áp lực và quan hệ tự hình thành; không có nó, cao trào không có gì để mất |
| **~40%** | Điều tra, sinh tồn, tích lũy năng lực, dựng vỏ bọc | Thân truyện; nơi người đọc thấy Main thông minh |
| **~30%** | Đấu trí 2–3 tầng, bùng nổ cao trào | Phần thưởng |

Đổi tỉ lệ theo thể loại (trinh thám có thể 20/55/25; hành động 20/35/45) nhưng ghi lại trong `story-bible.md`.

**Kỷ luật Đời Sống Đa Tầng & Trần Motif Vặt (*Mundane Motif Cap*):** Tỉ lệ đời sống (`~22–30%` tùy tông truyện) giúp giữ hơi ấm và trọng lượng mất mát, **nhưng không đồng nghĩa với việc lặp một motif sinh hoạt nhỏ** (vd: tính xu lẻ, cãi vã sổ nợ vặt, mua sắm lặp lại). Mỗi cảnh đời sống phải đồng thời **gieo hoặc gặt ít nhất `1` hạt cảm xúc, quan hệ, manh mối hoặc tương phản giai cấp**, và nên **khóa trần mọi motif sinh hoạt vặt đơn lẻ ở mức `≤ 5%`** dung lượng một Hồi để tránh gây ngán và nhường đất cho bức tranh xã hội rộng hơn.

### 2.2. Nhịp co giãn (*Elastic Pacing*)

- **Chậm** — đầu Chặng mới hoặc sau biến cố lớn: vài ngày đời thường thật có chủ đích trước khi đẩy biến cố.
- **Trung** — điều tra, chuẩn bị: căng dần bằng từng manh mối lệch chuẩn nhỏ trong đời thường.
- **Nhanh** — cao trào, truy đuổi, phản săn: câu ngắn, dứt khoát, ít tính từ.

Cấm lướt sự kiện kiểu tóm tắt kịch bản ở bất kỳ nhịp nào.

**Nhịp Đàn Xếp (*Accordion Pacing* — cho truyện trải dài nhiều năm):** Khi niên biểu giữa các Quyển tăng tốc gấp nhiều lần (từ vài ngày/chương ở đầu truyện lên hàng tuần–tháng/chương ở giai đoạn cao vị), tuyệt đối **không** ép mỗi chương tóm tắt vài tuần làm khô cảnh đinh, cũng **không** bò từng ngày gây phình chương. Giữ nguyên phép giãn **`2–4` chương cho 1 đêm cao trào / đại chiến**, rồi cắt **bước nhảy thời gian sạch theo tháng → quý → năm** ngay giữa các Chặng/Hồi yên tĩnh (đầu chương kế neo rõ mùa, dấu vết lão hóa và dư chấn thế lực).

### 2.3. Nhịp trong một Hồi (khuôn tham khảo 4 Chặng)

| Chặng | Chức năng |
| :-: | :--- |
| 1 | Hậu quả Hồi trước + đời sống + gieo áp lực mới |
| 2 | Leo thang; **một trận bị đánh úp** hoặc mất thế (Main bị động) |
| 3 | Đổi không gian; chuẩn bị bài bản; một biến số phá kế hoạch |
| 4 | Cao trào đóng Hồi; trả giá; mở móc sang Hồi sau |

**Chống Vòng Lặp Cày–Rèn–Buff–Đánh (*Anti-Treadmill & Anti-Grind-Loop* — Bắt buộc mọi Hồi/Chặng):**
Khuôn 4 Chặng trên chỉ là nhịp tham chiếu; **tuyệt đối không** để truyện rơi vào vòng lặp công thức `gặp khó → đi rèn/chế đồ/tự buff → vượt ải → gặp kẻ khó hơn → lặp lại` (ngay cả khi cảnh rèn đã nén gọn 1–3 câu, lặp cấu trúc cốt truyện vẫn gây chán):
1. **Xoay vòng loại hình xung đột & phương thức giải quyết (*Conflict & Resolution Diversity*):** Cấm giải quyết **2 Chặng liên tiếp** bằng cùng một công thức *"rèn đồ / nâng bậc / buff mới để thắng giao đấu"*. Xen kẽ các trục giải quyết khác chất: **đàm phán & mặc cả lợi ích** · **điều tra & bóc trần bí mật** · **rút lui cắt lỗ & sống sót dưới thế yếu** · **lựa chọn đạo đức / bảo vệ quan hệ (thứ sức mạnh không giải nổi)** · **đổi phe / phá bàn cờ chính trị** · rồi mới tới trận thực chiến. Khi lên bậc, **bản chất bài toán phải đổi chất**, không chỉ nhân đôi chỉ số đối thủ (*Anti-Numbers-Go-Up*).
2. **Thay đổi hiện trạng không thể đảo ngược (*Irreversible Status-Quo Shift / Anti-Reset*) & Cấm dời vạch đích (*Anti-Goalpost-Moving*):** Khép mỗi Chặng lớn hoặc Hồi, cấm để Main *"mạnh thêm một nấc rồi quay về đúng vị thế cũ để cày tiếp"* và cấm đẩy mốc mục tiêu ra xa 2–3 lần liên tiếp để xóa công sức tích lũy kiểu câu chương; muốn nối sang Hồi sau phải để Main chạm đích rồi **lật sự thật mới khiến mục tiêu tự đổi chất**. Phải biến đổi vĩnh viễn ít nhất **1 trong 4 trục phi-chỉ-số**: *(a) Quan hệ cốt lõi* (thêm đồng minh thật / rạn vỡ / mất người), *(b) Vị thế xã hội / địa bàn / danh phận*, *(c) Bức tranh sự thật thế giới* (lật tầng bí mật đổi mục tiêu Main), hoặc *(d) Cục diện phe phái* (một thế lực sụp, luật chơi mới ra đời).
3. **Giữ cân bằng với *No-Asspull*:** Không xóa bỏ việc chuẩn bị hay tích lũy (xóa sẽ phá tính thuyết phục của thế giới); tách rạch ròi: **rèn luyện/chuẩn bị là nhịp nền thưa hoặc đẩy hậu trường (*off-screen*)**, không biến nó thành trục kịch tính lặp lại của từng Chặng.
4. **Đoạt Đồ Trong Lằn Đạn (*Loot-In-Crossfire*):** Mọi chặng săn nguyên liệu, mở kho cổ, tầm bảo hay thu hồi tang vật bắt buộc gắn thẳng thao tác lấy đồ vào vùng xung đột lợi ích (đồng đội có tâm cơ lệch pha, phe thứ ba rình *hoàng tước tại hậu*, hoặc đồ quý kẹt ngay trong miệng bẫy/dị vật). Cấm cấu trúc *"đọc checklist mua đồ → đi bộ nhặt xong sạch sẽ → gặp quái vô tri → cả nhóm lành lặn trở về"*; và tránh để chuỗi 3+ chương liên tiếp Main độc hành không có đối thoại hay ma sát người–với–người.

---

## 3. Thiết kế arc

### 3.1. Bốn tiêu chí bắt buộc của mọi arc

1. **Động cơ bức bách.** Main không bao giờ "đi dạo gặp chuyện". Mỗi bước vào arc mới xuất phát từ đồng hồ đếm ngược, người cần bảo vệ, nợ máu/truy nã, hoặc manh mối sống còn để tiến cấp.
2. **Mục tiêu đóng arc cụ thể.** Người đọc biết rõ Main cần đoạt gì hoặc phá cục diện nào.
3. **Mở khóa đúng lúc.** Mỗi Quyển chỉ thêm **1–2 lớp luật chơi mới**, vừa khít nấc sức mạnh hiện tại.
4. **Mắt xích nhân quả.** Kết quả và cái giá của Quyển N là nguyên nhân trực tiếp đẩy sang Quyển N+1.

### 3.2. Bảng lộ trình mở khóa (mẫu cột)

| Quyển | Thời lượng & tuổi | Mốc sức mạnh & danh tính | Cơ chế mở khóa ở Quyển này |
| :-: | :--- | :--- | :--- |
| Q1 | ~x năm · Main x–y tuổi | Bậc khởi điểm → … · danh tính thật | 2–4 cơ chế nền, gắn nguồn cảm hứng |
| … | … | … | … |

Mỗi cơ chế ghi nguồn DNA (xem [01](./01-thiet-luat-cot-loi.md) Mục 4) để biết đang mượn tinh thần của ai và tránh mượn trùng.

### 3.3. Kiểm toán lỗ hổng tương lai — 6 trục

Mỗi lần chốt dàn khung một Hồi (và sau mỗi Chặng), soát 6 trục cho các Chặng còn lại:

1. **Tài nguyên sống còn** (thuốc, tiền, đạn, lương thực) — đủ đến đâu, khi nào cạn, nguồn kế tiếp là gì.
2. **Tuổi tác & thời gian** — mốc lịch, mùa, lễ hội, tuổi các nhân vật.
3. **Động cơ ở lại / rời đi** — vì sao Main còn ở bối cảnh này.
4. **Tồn kho & vật tư (No-Asspull)** — món nào phải gieo trước trận nào.
5. **Đáp án nội bộ & phục bút** — câu trả lời thật của mọi bí ẩn đang mở, và phục bút nào trả ở đâu.
6. **Chống vòng lặp cày–rèn–buff & đổi hiện trạng (*Anti-Treadmill*):** phương thức giải quyết của Chặng kế có khác Chặng vừa qua không (tránh lặp `gặp khó → rèn/buff → vượt ải`), và kết Chặng/Hồi có thay đổi vĩnh viễn ít nhất 1 trục hiện trạng phi-chỉ-số (quan hệ / vị thế / sự thật / cục diện phe) không.

---

## 4. Kiến trúc tri thức & bí mật

### 4.1. Tháp bí mật

Chia chân tướng thế giới thành **3–5 tầng**, mỗi tầng lộ ở một chặng Quyển. Mỗi tầng phải **lật nghĩa** tầng dưới, không chỉ thêm thông tin.

| Tầng | Nội dung | Lộ khi |
| :-: | :--- | :--- |
| 1 | Lịch sử chính thống mà dân thường tin | Đầu Q1 |
| 2 | Mặt tối kinh tế–quyền lực đằng sau lịch sử ấy (và vì sao nó *cũng có lý*) | Cuối Q1 → Q2 |
| 3 | Sự thật lịch sử bị xóa | Giữa truyện |
| 4 | Chân lý tối hậu + câu hỏi đạo đức cuối cùng của tác phẩm | Quyển cuối |

**Phản diện hai mặt:** tầng 2 nên cho thấy chính sách áp bức vừa là công cụ cai trị vừa là *hàng rào sinh tồn thật*. Khi cả kẻ áp bức lẫn kẻ phá vòng vây đều có bi kịch và cái giá, thế giới hết một màu.

### 4.2. Phân tầng hiểu biết theo nhân vật

Gắn mỗi nhân vật với một **tầng hiểu biết** (0 = dân thường … 5 = tồn tại cổ xưa), ghi trong bảng xưng hô và hồ sơ. Nhân vật **không được nói hoặc nghĩ** điều vượt tầng của mình.

**Ngoại lệ theo vị trí (*Role Clearance Override*):** người cấp thấp vẫn có thể biết lệch tầng *một mảng chuyên biệt* nhờ chức vụ (thủ thư biết chữ cổ, quản đốc biết đường dây hàng lậu, nhân chứng thảm họa biết hiểm họa). Ghi rõ mảng nào, vì sao, và họ **không** biết gì.

### 4.3. Năm kênh xuất xứ tri thức (luôn kèm cái giá)

Không ai "tự nhiên mà biết". Mọi mảnh tri thức Loại 2 đi qua một trong 5 kênh:

| # | Kênh | Cái giá điển hình |
| :-: | :--- | :--- |
| 1 | Truyền thừa, cổ thư | Bị truy tội, mất bộ phận cơ thể, đổi tài nguyên sống |
| 2 | Điều tra thực địa, lời khai | Thời gian, nguy hiểm, lộ thân phận |
| 3 | Trực giác từ chính hệ sức mạnh (khi tiến cấp) | Sốt, chảy máu, ảo thanh, mất kiểm soát |
| 4 | Tiếng vọng nguyền rủa, lời mớ kẻ điên | Nửa thật nửa độc, ô nhiễm, mất ký ức ngắn |
| 5 | Đặc quyền chức vụ có khóa | Bị trói bằng lời thề hoặc giám sát sinh tử |

Luật viết đi kèm (giấu tên trước nguồn, neo thứ bậc lần đầu, giải thích một lần): [02](./02-ky-thuat-van-chuong.md) Mục 5.

### 4.4. Khóa máy kiểm

Liệt kê thuật ngữ Loại 2 của từng Quyển vào `loreLeaksByVolume` trong `novel-audit.config.json` — tool sẽ chặn nếu chúng lọt vào chương trước thời điểm mở.

---

## 5. Hệ sức mạnh

Mẫu trống: [mau/he-thong-suc-manh.md](./mau/he-thong-suc-manh.md).

### 5.1. Giới hạn trong trận (không có "thanh mana")

Thay vì "hết năng lượng thì ngồi hồi", khóa sức mạnh bằng **tải tích lũy + ngưỡng**:

- Mỗi lần dùng năng lực đẩy **tải** lên theo tần suất. Về lý thuyết vẫn gồng được, nhưng vượt **ngưỡng** sẽ trượt qua **3 nấc mất kiểm soát**: (1) triệu chứng còn cứu được → (2) biến dị vĩnh viễn một phần → (3) mất hẳn nhân tính.
- **Xả tải gắn với kinh tế:** cách hạ tải (thuốc, nghỉ ngơi, nghi thức) tốn tiền hoặc tài nguyên khan hiếm → sức mạnh kéo theo áp lực đời sống.
- **Vật dẫn & lời thề:** nhiều năng lực cần vật chuẩn bị trước (đạn, thuốc, bùa) — nối thẳng vào luật No-Asspull (Mục 6). Ràng buộc tự đặt càng khắt khe thì tải càng thấp và uy lực càng cao.

### 5.2. Khan hiếm & bảo toàn

- Nguồn sức mạnh **hữu hạn**, không tự sinh thêm. Càng lên cao càng khan hiếm → động cơ xung đột tự nhiên (săn đồng đạo, tranh di tích).
- Đỉnh tháp có **số ghế cố định**: ghế đã kín thì muốn lên phải lật đổ người đang ngồi.
- Cái chết của kẻ mạnh để lại **dấu vết lên thực tại** (vùng dị thường tạm thời) → không thể giết người cấp cao một cách lặng lẽ.

### 5.3. Cân bằng & khắc chế (chống Main vô địch)

- **Không hệ nào toàn năng.** Mỗi hệ có sân nhà và **ít nhất 2 hệ khắc chế cứng**. Lập bảng 4 cột: *Hệ · Sân nhà · Khắc chế tốt · Bị khắc chế bởi*.
- **Kết quả trận = Chuẩn bị × Thông tin × Địa hình × Khắc chế × Ràng buộc**, không phải "cao hơn nửa bậc là thắng".
- **Ghi rõ điểm yếu chí mạng của Main** ngay từ đầu, và cho Main thua chiến thuật thật vì những điểm yếu ấy.

### 5.4. Chênh lệch phi tuyến

Khoảng cách giữa hai bậc **nở rộng dần** khi lên cao:

| Vùng | Chênh lệch mỗi bậc | Lật kèo được không |
| :--- | :--- | :--- |
| Thấp | ~1,5–2× (chiến thuật) | Được, chênh 1 bậc nhờ khắc chế + chuẩn bị + đọc vị |
| Giữa | Nhảy từ kỹ năng cá nhân sang kiểm soát môi trường | Khó; cần khắc chế cứng + bẫy nhiều tầng |
| Ranh giới loài | Một bước rộng hơn mọi bước trước cộng lại | Không, nếu đối đầu trực diện |
| Đỉnh | Mỗi bậc là một tầng tồn tại | Không |

**Bốn khe sống còn** khi kẻ yếu buộc phải đối mặt kẻ hơn ≥ 2 bậc (đối đầu trực diện = chết trong một nhịp thở):

1. Kẻ mạnh **ngại bung toàn lực** vì tự hại mình hoặc để lại dấu vết.
2. Kẻ mạnh chỉ cử **phân thân, tay sai**, hoặc đang bị thương.
3. **Luật lệ, giao kèo, chính trị** trói tay kẻ mạnh.
4. Kẻ yếu không cần thắng — chỉ cần **trốn, câu giờ, đổi mục tiêu ván cờ**.

**Kỷ Luật Cấp Bậc Đại Kế Hoạch (*Macro-Tier Scale Integrity*):** Khi nhân vật chính còn ở tầng thấp, tuyệt đối không để Main phá vỡ lõi đại kế hoạch của thế lực tầng đỉnh một cách phi lý (chỉ có thể chạm vào rìa, cắt lỗ, cứu một phần người/vùng hoặc đoạt mảnh manh mối để bảo vệ logic thế giới). Tuy nhiên, để tránh cảm giác bất lực hoặc thua triền miên làm độc giả nản, **mỗi Hồi bắt buộc có ít nhất `1` chiến thắng thật sự ở đúng tầm vóc của Main đi kèm `1` cái Mất rõ ràng** — cả hai đều làm thay đổi hiện trạng vĩnh viễn, không phải thắng giả hay mất giả.

### 5.5. Hậu cần không dịch chuyển tức thời

Thế giới rộng thì phải giải bài toán đường xa bằng **kênh thực tế**: ngân hàng/thư tín ký gửi, tuyến giao thông có mùa, chợ đen đổi hàng, săn tài nguyên tại chỗ, khai quật di tích địa phương. Mỗi kênh có phí, độ trễ và để lại dấu vết.

### 5.6. Chiều sâu bộ kỹ năng & Đúc quy tắc cá nhân (chống cảm giác yếu/khô và lặp trận)

Giữ trần phá hủy ở bậc thấp chặt chẽ là cần thiết để bảo vệ đấu trí, nhưng **không được để hệ thống bị khô hoặc nghèo chiêu**:

- **Bộ công cụ 3 mảnh thay vì "1 bậc = 1 chiêu":** Mỗi bậc (đặc biệt bậc thấp–trung) nên mở khóa **1 năng lực lõi + 2 tiểu kỹ năng thực chiến/cơ động/bổ trợ** (cộng dồn từ các bậc dưới). Tránh nhốt cả một bậc vào kỹ năng nghề nghiệp hậu trường mà thiếu công cụ ứng chiến tại chỗ — sức hấp dẫn của bậc thấp nằm ở **độ linh hoạt ghép combo**, không phải sức phá hủy thô.
- **Ràng buộc cá nhân đúc "Quy tắc riêng" (chống cộng chỉ số phẳng):** Điều kiện tự trói không chỉ đổi lấy `%` sát thương hay xuyên giáp, mà nên vận hành **2 tầng**: *(1) giảm tải/tăng lực đẩy* và *(2) đúc một cơ chế/quy tắc chiến đấu độc bản* mang dấu ấn cá nhân (nối cộng hưởng vật, đóng dấu truy vết, tráo trạng thái nhỏ…) — tạo *Zero Mirror-Match* thật sự.
- **Tầng kỹ nghệ nền dùng chung (Shared Craft Layer):** Ngoài kỹ năng riêng từng nhánh, nên có một tầng kỹ nghệ phổ thông tiêu hao vật liệu thật và tải tích lũy (cảm ứng nền, vật phẩm dùng một lần, nghi thức thực địa nhỏ, kỹ nghệ thuần hóa/ép quá tải bảo vật) với trần hỗ trợ rõ ràng — vừa giúp nhân vật lấp điểm mù của nhánh mình, vừa nối thẳng chiến đấu vào kinh tế chợ đen/học thuật.
- **Cân bằng tỷ lệ mô tả:** Không để tài liệu hệ thống viết 70% luật phạt nhưng chỉ mô tả năng lực mỗi bậc trong 1 dòng cộc lốc — sẽ khiến chính tác giả thấy hệ thống bị bóp nghẹt và khó dựng cảnh mãn nhãn.
- **Chống chồng chất ràng buộc & khớp hạn tài nguyên với nhịp thời gian (*Anti-Constraint-Stacking & Expiry-Pacing Alignment*):** Không đặt thời hạn hết hiệu lực của vũ khí/bùa chú ngắn hơn nhịp bước nhảy thời gian trung bình của truyện (nếu truyện hay nhảy 1–3 tuần mà trang bị hết hạn sau 7 ngày, nhân vật sẽ bị nhốt vào vòng lặp bảo trì/cày đồ nhàm chán). Tránh xếp chồng quá nhiều phạt phụ lên kỹ năng thực chiến nền ở bậc thấp làm nhân vật bị bó tay; thiết kế chuẩn ngay từ gốc với cơ chế **tái sử dụng / tái chế phôi cũ** và giữ trần tự nhiên qua tải tinh thần, trọng lượng mang theo cùng nguyên liệu thật thay vì đẻ thêm luật chắp vá sửa lời thề về sau.
- **Nâng tầng chi tiết theo cảnh giới (*Zoom-Out Granularity*):** Độ chi li về tiền lẻ, đạn dược và vật tư sinh tồn chỉ nên đặt nặng ở giai đoạn tầng đáy khởi đầu. Khi nhân vật lên tầng trung–cao, chủ động đẩy bảo trì, chế tạo lặp và vật tư phổ thông sang hậu trường (*off-screen*), **dịch chuyển đơn vị chi tiết văn chương lên tầm tương xứng** (*xu lẻ & đạn thường* → *cơ quan/bảo vật độc bản & địa chính trị* → *điều khoản luật & cái giá nhân tính*) và **dồn 80–90% dung lượng về cốt truyện chính, xung đột phe phái cùng bước ngoặt nhân vật** thay vì giải thích các tiểu tiết độc giả tự hiểu được — chỉ giữ lại 1–2 chi tiết nhỏ mang cảm xúc con người (*tia lửa ấm*) và giác quan vật lý sắc nét để văn không bị khô cứng hay bay bổng loãng chữ.
- **Di Vật Biểu Tượng Ít Mà Chất (*Signature Artifacts > Prop Bloat*):** Thay vì đẻ hàng chục đạo cụ dùng một lần rồi quên (*Prop Bloat*), mỗi bộ truyện trường thiên chỉ nên khóa nhóm **`5–8` Di Vật Biểu Tượng** có tên gọi, cơ chế độc bản, cái giá rõ ràng và **đổi chủ xuyên nhiều Quyển** (có nhân quả và kết cục rạch ròi: vỡ nát, đổi chủ, bị phong ấn hoặc làm ngòi nổ biến cố). Áp dụng kèm ***Nerf Guardrail***: cấm đột ngột hạ sức mạnh hay xóa tác dụng đã xác lập của món cũ chỉ để nhường đất cho món mới; mọi giới hạn hoặc cái giá làm suy hao món đồ phải được cài nhất quán ngay từ lần xuất hiện đầu tiên.
- **Định lượng bằng Neo Vật Lý & Thực Chứng Linh Hoạt Khi Lên Bậc (*Physical-Anchor Quantification & Story-Driven Calibration*):** Hệ sức mạnh đấu trí không được mờ ảo (dễ bị nghi *asspull*), nhưng cũng cấm biến thành bảng chỉ số RPG giết bầu không khí. Luôn thể hiện giới hạn (*đường truyền/điều kiện kích hoạt · ngưỡng kháng lực vật chết vs vật sống vs bậc trên · điểm mù · tải vận hành · cái giá cơ thể/tâm trí tức thì · cộng hưởng với bậc cũ*) bằng **neo vật lý và giác quan đời thực** (*"quá nửa mặt phố sẽ nhòe"*, *"mở căng quá cữ cháy một đầu thuốc là rát mắt"*), cấm thanh `%` tiêu hóa/lý trí hay số slot cứng trên trang truyện. Khi nhân vật lên bậc mới, **ưu tiên nhịp cốt truyện — tuyệt đối không ép điểm danh đủ hết mọi kỹ năng ngay đêm thức tỉnh hay đóng khung mốc số chương cố định**; tùy tình huống mà chọn lọc rải tự nhiên các mảnh neo hợp cảnh *(trực giác/thực nghiệm vừa khớp đêm lên bậc · một lần chạm trần/dội đau thật để lộ ranh giới cứng theo Định luật Sanderson #2 · pha cộng hưởng dọc hoặc khắc chế trong trận hợp mạch truyện · mặt thứ hai của chức danh & cái giá bào mòn phần người)*. **Rào chắn tối thiểu duy nhất:** không cần khoe hết kho chiêu khi chưa dùng tới, nhưng biến thể hoặc kỹ năng nào sắp dùng để lật kèo trận lớn thì phải có ít nhất một mỏ neo/giả thuyết trước trận (*No-Asspull*).

---

## 6. Chiến đấu & điện ảnh hóa

### 6.1. Luật No-Asspull — chuẩn bị 4 bước

Cấm sắp thua mới rút ra món đồ chưa từng nhắc tới. Mọi đạo cụ, đường rút, góc sáng phải **có trên trang trước trận**.

1. **Trinh sát & đọc vị:** quan sát tật, dấu vết, nguồn gốc để suy ra hệ sức mạnh, ràng buộc và tử huyệt đối thủ.
2. **Địa hình, thời tiết, giờ giấc:** gió, nước, độ dốc, điểm mù ánh sáng, giờ đổi ca — biến bối cảnh thành bẫy.
3. **Cảnh chế tác + Plan A/B + đường bỏ vỏ bọc:** cho thấy quá trình chuẩn bị trên trang — nhưng tuân chặt luật ***One-Time Craft & Off-Screen Maintenance*** ([02](./02-ky-thuat-van-chuong.md) Mục 5.5): chỉ tả kỹ thao tác chế tác lần đầu hoặc khi có món/biến cố mới; các lượt tái khắc, tái chế hay bổ sung lặp lại nén gọn 1–3 câu trong văn kể và khóa đủ số học ở `Continuity Delta`.
4. **Mồi & ép bài tẩy:** kéo đối thủ vào sân nhà hoặc ép họ dùng át chủ bài trước.

### 6.2. Tỉ lệ 45 / 35 / 20 (chống một màu)

| Tỉ lệ | Loại trận | Bắt buộc |
| :-: | :--- | :--- |
| ~45% | Main chủ động chuẩn bị 4 bước | — |
| ~35% | Main **bị phục kích / sập bẫy ngược / không kịp chuẩn bị** | Thua thế thật, mất vật tư, bị thương hoặc lộ chỗ trú; chỉ ứng biến bằng đồ mang sẵn và địa hình |
| ~20% | Hỗn chiến đa phe, biến số ngoài dự tính | Phá kế hoạch của cả hai bên |

- **Cấm lặp mô-típ** (vd: "mua đồ → dựng bẫy phòng kín → dụ địch vào") hai trận liên tiếp.
- **Phản mưu độc lập:** mọi nhân vật phụ chủ chốt đều tự giăng mồi ngược, cài dự phòng, soi sơ hở vỏ bọc của Main.
- **Khóa Bẫy Đa Phe (*No Paper-Tiger Setup & Event-Driven Trigger*):** Cấm để chương *Interlude* cho phe đối lập giăng bẫy úp sọt hoành tráng nếu dàn khung chưa định kích hoạt cái bẫy đó ở chặng kế (nếu cần để dành cao trào cho cuối Hồi, *Interlude* chỉ được dừng ở mức khoanh vùng / thả mồi chờ ngày G). Mọi bẫy/chốt chặn đang bật của phe ngoài POV phải đăng ký vào **Bảng Trigger (`### 3B`)** trong Sổ Cái (`Phe & Bố trí | Điều kiện nổ | Tác động bắt buộc | Trạng thái OPEN`), còn beat combat/đột nhập trong dàn khung ghi thêm 1 dòng *`Phe ngoài khung:`*. Khi điều kiện nổ đã chạm trên thực tế, cái bẫy **bắt buộc kích hoạt và tạo ma sát/cái giá thật** — cấm để phe địch "tàng hình" suốt trận rồi vài chương sau mới giải thích ngược (*off-screen retcon*), và cấm cho Main né trọn không tốn phí nhờ lối thoát phụ chưa từng gieo.
- **Khóa mật độ chương chống "nước văn" (*Anti-Stretch Beat Density*):** Trận vòng ngoài, đụng độ phụ hoặc đột phá nhỏ gói gọn trong **1 chương**; chỉ trận trùm đóng Hồi hoặc hỗn chiến đa phe mới kéo **2–4 chương**. Cấm giãn một tình huống nhỏ ra 2–3 chương khiến người viết buộc phải bôi chi tiết kỹ thuật/giải phẫu thừa để đủ định mức chữ.

### 6.3. Thang hoành tráng theo tầng sức mạnh

| Tầng | Quy mô | Ngôn ngữ hình ảnh |
| :-: | :--- | :--- |
| 1 · *Tactical Noir* | Ngõ, kho, hầm. Không nổ nhà. | Ánh sáng cắt bóng tối, bẫy cơ học domino, âm thanh cắt gắt |
| 2 · *Tactical Supernatural* | Một khu phố, dinh thự, đoàn tàu | Bẻ cong môi trường thực + đọc vị giữa giao tranh |
| 3 · *Reality-Warping* | Một quận đến cả thành phố | Xung đột khái niệm. **Bắt buộc *Scale Anchoring*:** đo sức mạnh qua dư chấn lên người thường và vật quen thuộc |
| 4 · *Mythic Cosmic* | Cả thành, cả vùng, quy luật kỷ nguyên | Đo sức kinh khủng qua việc chính những kẻ mạnh nhất cũng run sợ |

Mỗi giai đoạn giữ đúng **trần quy mô** của mình — không để Quyển 1 có trận phá thành.

### 6.4. Bốn quy tắc dựng cảnh trên trang

1. **Establishing shot:** khoảng cách, cao độ, hướng gió, nguồn sáng, lối thoát ngay đầu cảnh.
2. **Setup → Clash & Counter → Cost & Aftermath:** đối thủ luôn phản đòn thông minh; mọi thắng lợi trả giá thật.
3. **Âm thanh & đa giác quan:** mùi, âm cơ khí, nhịp câu ngắn ở cao trào.
4. **Chọn sẵn trận mẫu:** khi chốt luật chiến đấu, chỉ định ngay trận đầu tiên sẽ áp dụng đầy đủ để làm chuẩn cho các trận sau.
5. **Áp đảo thực cảm theo chênh lệch bậc (*Tier-Gap Dread & Earned Underdog Survival*):** Khi hai bên chênh cảnh giới, **bắt buộc phải thể hiện rõ áp lực chênh bậc ngay trên trang giấy tương xứng từng ngưỡng và tình hình trận đấu** — không để kẻ bậc trên đánh 1 nhịp rồi hạ phản xạ thành bao cát hay đứng thoại dài ở cự ly chết cho kẻ dưới thảnh thơi rút đồ:
   - *Cùng tầng / chênh 1 bậc (hoặc kẻ trên rạn mạch/bị thương/bị kẹp thế):* Kẻ bậc trên vẫn phải tạo **cảm giác ngột ngạt ở chính quyền năng đặc trưng của bậc đó** (đọc trước nhịp đánh, áp sát khóa thế, ép kẻ dưới mất vũ khí/chịu thương tích thật/phải đổi máu mới đặt nổi 1 mồi bẫy); không để pha cài bẫy hay phản sát trơn tru tiện tay mà thiếu lý do vật lý che lấp giác quan đối thủ; cuối trận chốt rõ cái giá và điều kiện thắng hẹp (lỗi của địch, địa hình, thế kẹp đa phe) để giữ trọn uy thế của bậc trên.
   - *Vượt ngưỡng tầng / chênh ≥ 2 bậc:* Phải tạo **áp lực sống còn lệch pha tuyệt đối** (đổi mục tiêu từ hạ gục sang câu giờ/phá vây/cắt dấu qua 4 khe sống còn ở Mục 5.4; trực diện kéo dài đồng nghĩa tử vong).

---

## 7. Dàn nhân vật

Mẫu trống: [mau/ho-so-nhan-vat.md](./mau/ho-so-nhan-vat.md).

### 7.1. Hồ sơ 5 chiều (cho nhân vật xuyên truyện và nhân vật chủ chốt của Quyển đang viết)

| Trường | Nội dung |
| :--- | :--- |
| Phạm vi arc | Xuất hiện từ đâu đến đâu, vai trò ở mỗi Quyển |
| Giao diện, mùi & tật | Vóc dáng, nét mặt/sẹo, trang phục, 1 mùi, 1–2 tật — khớp Model Sheet ở Sổ Cái |
| Hoàn cảnh & quá khứ | Chỉ những gì *tác động lên hành động hiện tại* |
| Tính cách nhiều chiều | Ít nhất một mâu thuẫn nội tại |
| Động cơ ngầm & giới hạn đạo đức | Muốn gì thật; điều gì không bao giờ làm (và khi nào sẽ phá) |
| Tầm hiểu biết | Tầng 0–5 + ngoại lệ vai trò (Mục 4.2) |
| Giọng thoại & xưng hô | Từ vựng, nhịp câu, xưng hô với từng nhóm (xem [02](./02-ky-thuat-van-chuong.md) Mục 2) |

### 7.2. Trưởng thành theo giai đoạn

Chia hành trình Main thành **3 giai đoạn trưởng thành** (vd: còn do dự học sinh tồn → thành thạo cắt lỗ → kẻ cầm cờ). Mỗi giai đoạn có cách ra quyết định và giọng nội tâm khác nhau.

### 7.3. Đa danh tính (nếu Main dùng vỏ bọc)

- Tối đa **2 danh tính hoạt động mỗi Quyển**; cả truyện khoảng 4 gương mặt + 1 kênh liên lạc ẩn danh.
- Mỗi danh tính có **chế độ**: *Spotlight* (công khai, nổi bật) hoặc *Shadow* (kín, giật dây).
- Bảng danh tính: `# · Danh tính · Chế độ & giai đoạn · Giao diện/tật/năng lực vỏ bọc · Mục đích`.

### 7.4. Cách B — dàn nhân vật theo vòng đời thật

- Mỗi Quyển có **3–5 nhân vật địa phương** gắn với bối cảnh Quyển đó, sống vòng đời thật (già đi, chết, rời đi).
- **1–2 cuộc tái ngộ** sau 8–15 năm trong truyện cho nhân vật cũ — đắt hơn giữ họ đi theo Main suốt.
- **Mỏ neo phàm nhân mờ dần có chủ đích (*Tốt nghiệp vòng cung + 3 Cửa Sổ Thoáng Qua*):** Với truyện *Main Solo* có khoảng cách tầng sức mạnh ngày càng lớn, không cần kéo nhân vật thân thiết phàm nhân xuyên suốt mọi Quyển sau (dễ biến thành tuyến chính thứ hai làm loãng sự cô độc). Thay vào đó: (1) dồn đất diễn trọn vẹn và **đóng xong vòng cung cá nhân (tốt nghiệp)** của họ ở giai đoạn đầu–giữa để không mang cảm giác bỏ quên; (2) từ các Quyển sau cho họ lùi mờ có chủ đích nhưng giữ **2–3 "cửa sổ thoáng qua" cực ngắn** *(một lá thư ngắn, một cái nhìn từ ngoài khung cửa kính thấy họ già đi và sống bình dị trong thế giới riêng, một cảnh vĩ thanh)* nhằm khóa độ giật thời gian, sự lão hóa và lý do đạo đức khi Main bảo vệ ánh sáng bình thường mà bản thân không còn bước vào được nữa.
- Hồ sơ 5 chiều đầy đủ **chỉ** cho nhân vật xuyên truyện + nhân vật Quyển đang viết. Quyển sau chỉ cần **khung vai trò** (*Role Blueprint*):

| Mã | Khung vai trò | Tầng giai cấp & thế lực | Chức năng kịch tính & nguồn cảm hứng |
| :-: | :--- | :--- | :--- |

Mỗi khung vai trò phải có: **tầng hiểu biết + ngoại lệ vai trò + 1–2 lớp mưu tính riêng + điểm neo trong thứ bậc thế lực**.

### 7.5. Đặt tên

- **Chống đồng âm khi nghe TTS:** hai nhân vật cùng xuất hiện không có tên nghe giống nhau (khóa bằng `homophonePairs` trong config).
- **Chống trùng gốc biệt danh & tín vật trong cùng 1 Hồi (*Anti-Silhouette-Collision*):** Cấm đặt nhiều biệt danh hoặc đạo cụ trùng gốc hình ảnh xuất hiện dày cùng lúc trong 1 Hồi (vd 3–4 kiểu mặt nạ/thẻ/xu na ná nhau khiến chính tác giả lẫn độc giả lẫn lộn); nhân vật cùng phe phải phân tách bằng 1 nét gọi khác hẳn nhau, đồng thời ưu tiên tái sử dụng đạo cụ cũ thay vì đẻ thêm tín vật mới mỗi vài chương.
- Ưu tiên **tên một từ** dễ nhớ cho nhân vật phụ; mỗi nhân vật có một "móc nhớ" (tật, mùi, câu cửa miệng) — *Memorable Cast*.
- Thống nhất một quy chuẩn đặt tên (vd: tên người kiểu Tây + thuật ngữ Hán–Việt 2–4 âm tiết) và ghi vào `story-bible.md`.

### 7.6. Chống cảm giác "main xuyên không" & "Ông thầy vạn năng" *(Anti-Mentor-Ex-Machina)*

Khi nhân vật chính bản địa có thân phận thấp nhưng nắm kiến thức, lý trí hoặc kỹ năng vượt mặt bằng giai cấp, **tuyệt đối không chỉ giải thích bằng câu kể *“học từ sư phụ hồi nhỏ”* hay trông chờ plot twist ở Quyển sau cứu lại** — độc giả sẽ mất niềm tin ngay ở 10 chương đầu:

- **Cho thấy vết sẹo học việc *(Show the Scar, Not Just the Answer)*:** Thay vì kể tóm tắt *"thầy từng dạy"*, rải các mảnh ký ức giác quan ngắn (`3–5` dòng) về **lần làm hỏng, vết bỏng/đòn phạt, mùi vị xưởng học việc và một câu thoại sống của người thầy** đúng lúc kỹ năng đó được dùng — không nhồi chương hồi tưởng dài làm chậm nhịp mở truyện.
- **Giữ ngôn ngữ tư duy & phản xạ đúng thời đại:** Nội tâm nhân vật bản địa dùng từ vựng nghề nghiệp/thời đại của họ (tránh từ khóa kỹ sư hiện đại quá sạch mùi thời đại như *xác suất, biến số, tối ưu hóa, hệ thống*), đồng thời vẫn còn quán tính cảm xúc, nỗi sợ vô thức của thế giới đó.
- **Chừa điểm mù ngoài chuyên môn & giữ độ chai lì khớp tiểu sử *(chống sửa quá tay)*:** Main giỏi đúng mảng được đào tạo, có thể lúng túng hoặc hớ ở mảng ngoài nghề, nhưng **tuyệt đối không hạ độ lỳ thành phản xạ yếu vía** (run gối, khô họng lạc giọng, mềm lòng sến) nếu tiểu sử đã là kẻ **trưởng thành sớm** từ đáy xã hội/chiến tranh; khi đó căng thẳng chỉ lộ qua tín hiệu thể lý cực kín và thái độ thực dụng tỉnh táo.
- **Chống di sản tiên tri *(Anti-Prophetic-Legacy)*:** Người thầy đã khuất tuyệt đối không được để lại chân danh mật vật, chẩn đoán chính xác hoặc khí cụ "đo ni đóng giày" cho một biến cố ngẫu nhiên xảy ra *sau ngày họ chết*. Di sản hợp lý chỉ dừng ở **tri thức tổng quát hoặc bản vẽ gốc còn khuyết thuộc đúng chuyên môn và tầng thế lực của họ**; chính nhân vật chính ở thì hiện tại phải tự đối chiếu triệu chứng, tự cải biên công cụ (chấp nhận sai số/điểm yếu thực tế) và tự nối đường đi — trả lại quyền chủ động (*agency*) cho Main.
- **Độ bền nhất quán của khí cụ *(Consistent Fragility / Anti-Schrödinger Artifact)*:** Một món đồ tự chế hoặc cải biên tạm không thể hôm nay che kín tuyệt đối `100%` trước cao thủ cùng/hơn bậc mà mấy chương sau lại hỏng vặt trước ma sát thường. Nếu khí cụ được thiết kế có giới hạn để buộc nâng cấp về sau, phải cho thấy **dấu hiệu rò rỉ/ma sát và cái giá bù tải thật ngay từ lần thực chiến đầu tiên**.
- **Ngoại truyện Hậu Kết soi ngược Khởi Điểm *(Post-Finale Origin Side Story)*:** Nếu muốn độc giả nhìn lại bước chân chập chững thuở học việc của Main bên người thầy, **đặt thành ngoại truyện sau Vĩ thanh chính truyện** thay vì làm Chương 0 hay nhồi hồi tưởng dài ở Quyển 1 (tránh lộ bí mật sớm và tránh tự trói tay *Immutable Past* với các Quyển sau, đồng thời tạo tương phản tối đa giữa đỉnh cao cô độc và thuở còn non nớt). Khóa khung & neo sẵn *callback* nhỏ xuyên chính truyện, giữ nhân vật người thầy đầy khiếm khuyết (không tẩy trắng thành hiền triết toàn năng), và dùng một khung đóng–mở ngắn (*bookend*) nối trực tiếp từ mốc hậu-kết về quá khứ.

---

## 8. Phân bổ chống loãng & trớ trêu bi kịch

### 8.1. Ma trận cảnh nền & biến số (*Grounding Cast* & *Chaos Friction*)

- Cả truyện chỉ khoảng **6 nhân vật cảnh nền** và **6–7 biến số phá kịch bản**, mỗi cái **khác hệ**, rải ~**1 điểm mỗi 1–2 Hồi**.
- **Để trắng `0`** ở các Hồi cao trào kết Quyển và đại chiến đỉnh.
- Mỗi nhân vật cảnh nền chỉ lên hình **1–3 nhịp ngắn** (3–6 câu) cách nhau nhiều chương.
- Quy mô điểm nhấn **tiến hóa theo tầm vóc Main** (cò buôn tầng đáy ở đầu truyện → quản gia quý tộc ở giữa → một người thường vô danh đắt giá nhất ở cuối).
- Bảng phân bổ đặt trong `lo-trinh-cac-arc.md`, cột: `Quyển/Hồi · Grounding · Chaos · Nhịp & chủ đích`.

Kho kiểu biến số (chọn, không lặp): đồng đội tạm thời hoảng loạn / tham công / ba hoa / trắc ẩn sai chỗ · phản bội thực dụng / phản bội vì sợ bị thủ tiêu trước / bán đứng giá rẻ · kẻ vô danh vô kỷ luật (lính bỏ ca, hàng dỏm, hiểu lầm dây chuyền) · đám đông hoảng loạn · thế lực thứ ba phá bàn cờ.

### 8.2. Trớ trêu bi kịch có nhân quả

- Cả bộ chỉ **3–4 cú đảo ngược chấp niệm lớn**, gắn vào nút kết Quyển hoặc tuyến nhân vật trụ cột.
- Kho mô-típ: kẻ ích kỷ nhất hy sinh vì lẽ lớn · người mong sum họp nhất trường tồn trong cô độc · kẻ mưu mô nhất bị chính mưu kế hại · người giữ đức tin nhất bị vùi trong dối trá · người muốn chết nhất phải sống · kẻ kiêu hãnh nhất phải cúi đầu · người nhỏ tuổi nhất đứng trước hàng bia mộ thế hệ trước.
- **Ba rào chắn chống bán thảm:** (1) bi kịch là hệ quả tất yếu của lựa chọn và luật thế giới; (2) liều lượng ít, có người tốt sống sót thật, có chiến thắng và hơi ấm thật; (3) Main không thoi thóp triền miên, không phá mỏ neo cảm xúc vô nghĩa.
- **Ranh giới đỏ của từng bộ** (vd: cấm một mô-típ cụ thể trên tuyến Main ↔ người thân) ghi ngay dưới bảng bi kịch.

---

## 9. Thế lực & cấp bậc

Mẫu trống: [mau/he-thong-the-luc.md](./mau/he-thong-the-luc.md).

### 9.1. Trục xung đột

Liệt kê **4–6 trục xung đột** giữa các phe (tôn giáo vs nhà nước, tài phiệt vs chấp pháp, chính thống vs phi chính thống…). Mỗi phe có lý lẽ sinh tồn riêng — không có phe "ác vì ác".

### 9.2. Thế giới sống

- Mỗi Hồi chỉ **2–4 thế lực** lên sân khấu; tối đa **1 đối thủ chính + 1 ẩn số**.
- Thế lực ngoài màn hình vẫn vận động: thể hiện dư chấn qua **giá cả, cáo thị, tin đồn, tái ngộ**.
- Sau mỗi Quyển, cập nhật bảng **"Trạng thái các thế lực"** trong Sổ Cái.

### 9.3. Chức danh & cấp bậc

1. **Ngân sách thuật ngữ:** cả bộ khoảng 15–20 chức danh riêng; mỗi Quyển thêm **3–4** thuật ngữ mới.
2. **Ưu tiên từ phổ thông** (trưởng xưởng, đội trưởng, quản sự) thay vì nặn từ riêng cho mọi cấp.
3. **Giới thiệu đúng lúc:** chức danh chỉ xuất hiện khi câu chuyện chạm tới, kèm neo thứ bậc lần đầu.
4. **Linh hoạt nhưng không sửa quá khứ:** được thêm chức danh mới, không được đổi chức danh đã xuất bản.

Bảng: `Mốc mở · Thế lực · Cấp bậc thấp → cao · Tầng & thực quyền`. Nhóm nhỏ, hội kín, băng đảng **không cần** bảng cấp bậc cứng — chỉ cần "ai ra lệnh, ai trả tiền".

---

## 10. Thế giới sống

Đặt trong `story-bible.md` Mục 3–4 của từng bộ.

### 10.1. Trục tư tưởng

Chọn **một trục tư tưởng chủ đạo** của thế giới (vd: tri thức bị độc quyền, tự do đổi lấy an toàn, ký ức bị viết lại). Kiểm bằng 3 câu hỏi:

1. Ai được lợi từ trật tự hiện tại, và họ duy trì nó bằng công cụ gì?
2. Vì sao thế giới chưa sụp — trật tự này *giải quyết* được vấn đề thật nào?
3. Kẻ phá vòng vây phải trả cái giá gì?

**Ngưỡng chấp nhận thế giới quan (*Worldview Buy-In & Anti-Truman-Show*):** Một thế giới chặt trên giấy vẫn có thể bị độc giả bác bỏ là "giả" hoặc "mùi game" nếu vi phạm 3 chốt tiếp nhận sau:
1. **Cầu nối Quen → Lạ (*Familiar-First Entry*):** Dẫn độc giả bước vào thế giới qua những nhu cầu, nỗi sợ và phép tính đời thường ai cũng hiểu (miếng cơm, tiền trọ, sĩ diện, quan hệ, luật tự nhiên quen thuộc), rồi mới bẻ **1–2 quy tắc dị thường** và cho thấy **cả xã hội bình thường thích nghi quanh quy tắc đó** (nghề nghiệp, giá cả, luật lệ, tai nạn). Thế giới càng lạ, phản ứng con người càng phải đời thật.
2. **Thế giới vận hành độc lập ngoài Main (*Anti-Level-Scaling / Anti-Game-Instance & Off-Main World Pulse*):** Tuyệt đối không để thế giới giống "phụ bản luyện cấp" xoay quanh nhân vật chính — cấm hiện tượng đi đâu cũng gặp đúng kẻ địch vừa tầm hoặc đúng lúc bí lại lòi ra đúng vật liệu/cơ duyên/sư phụ *(kể cả đồ trao từ người thân hay cameo nhân vật lớn đều phải có manh mối, cái giá và lý do vận hành khách quan của chính họ)*. Phải cho thấy thế giới tự vận động vì lợi ích của các phe khác: tồn tại cả những mối nguy vượt hẳn tầm Main buộc phải né, lẫn những biến cố/thị trường thay đổi mà không nhằm phục vụ việc nâng cấp của Main. **Định mức *Off-Main World Pulse*:** nên dành khoảng **`~30%` cảnh cắt song song / *Interlude*** và **`50–60%` tin đồn, mục rao hàng tại sàn giao dịch / chợ đen** cho những biến động không liên quan trực tiếp tới Main (tranh chấp vùng biên, đấu đá nội bộ tầng đỉnh, biến động giá cả/tuyến vận tải, dị biến địa phương) — để người đọc cảm nhận đại lục tự thở và các quân cờ lớn đang dịch chuyển từ trước khi va vào nhân vật chính.
3. **Nhịp mạnh lên hiếm & có lý (*Earned Progression Plausibility*):** Không ép đột phá, ngộ chiêu hay buff tiện tay mỗi lần đụng tường; nhiều bài toán phải giải bằng đúng vốn liếng đã có từ trước (hoặc chấp nhận thua/cắt lỗ/đổi hướng) để mỗi lần thăng cấp thực sự hiếm, nặng và thuyết phục.

### 10.2. Lịch sử theo kỷ nguyên

3–4 kỷ nguyên, mỗi kỷ có: biến cố mở, biến cố khép, thứ còn sót lại ở hiện tại (phế tích, từ ngữ, tập tục). Kỷ hiện tại phải có **phiên bản chính thống** (tầng 1 tháp bí mật) khác với sự thật.

### 10.3. Lịch pháp

- Chọn cấu trúc năm **dễ đọc khi nghe TTS** (vd: 12 tháng × 30 ngày + vài ngày lễ ngoài tháng) và ghi `maxDayPerMonth` vào config.
- Dùng **số tháng** trong dẫn truyện; tên tháng dân gian chỉ làm màu trong thoại người già.
- Gắn mỗi mùa với: thời tiết, hoạt động kinh tế, nguy hiểm, giá cả.
- Tuần, giờ giấc phân tầng theo giai cấp (tầng trên giờ chính xác, tầng dưới theo tiếng chuông hoặc ca làm).

### 10.4. Địa lý & quy mô

Kích thước lục địa, quy ước đơn vị đo, **thời gian di chuyển** giữa các điểm chính theo từng phương tiện, vùng chưa ai vượt qua (để mở cho phần sau). **Khóa đồng bộ la bàn & cự ly hai tầng:** bản đồ đại lục (vĩ mô) và bản đồ điểm khởi đầu (vi mô) phải khớp chặt bốn hướng Đông–Tây–Nam–Bắc và khoảng cách thực tế (nếu bản bộ thế lực nằm cách hàng trăm km thì cạnh điểm khởi đầu chỉ đặt *phân bến/trạm cửa ngõ*, tránh để âm thanh hay tầm nhìn xuyên cự ly phi lý).

### 10.5. Tầng lớp xã hội

Bảng 4–6 tầng: `Tầng · Tỉ lệ & đại diện · Đặc quyền, không gian & công cụ trói buộc`. Mỗi tầng có **công cụ trói buộc** cụ thể (thẻ cấp phát, hộ khẩu, nợ) — đó là nguồn xung đột. Cách show trên trang: [02](./02-ky-thuat-van-chuong.md) Mục 6.

### 10.6. Văn hóa & đời sống

| Hạng mục | Số lượng gợi ý |
| :--- | :--- |
| Lễ hội gắn mùa | 4 (mỗi mùa một), mỗi lễ có nghi thức và một chi tiết cho tầng trên, một cho tầng dưới |
| Nhóm phong tục & kiêng kỵ | 3 (tang lễ; đặt tên–hôn lễ–đồng dao; kiêng kỵ nghề nghiệp) |
| Mảng đời sống thực tế | 5: lương thực & nước · bệnh nghề nghiệp & kinh tế tận dụng · truyền tin & giải trí · khẩu ngữ & câu chửi · màu trang phục & hạ tầng |
| Tia lửa ấm | 3–4 chi tiết hy vọng nhỏ, gieo từ khoảng Hồi 2 |

Khóa sẵn trong World Bible nhưng **chỉ lồng khi câu chuyện chạm tới**, không viết thành chương giới thiệu.

---

## 11. Quá khứ bất biến (*Immutable Past*)

1. Mọi chi tiết đã xuất bản (hướng phố, vết sẹo, số đạn đã bắn, tuổi, chức danh) **không được đổi** ở chương sau nếu không có biến cố giải thích ngay trong mạch truyện.
2. Khi phát hiện mâu thuẫn giữa dàn khung và canon đã viết: **canon thắng**, sửa dàn khung (đồng bộ ngược).
3. Khi buộc phải đổi luật cốt lõi: dừng và hỏi tác giả (*Ask-Before-Override*), rồi ghi quyết định vào `story-bible.md` Mục 7.
4. Đưa sự thật bất biến quan trọng vào `immutableTraits` và `outlineAudit.lockedFacts` trong config để tool canh.
5. **Cổng Red-Team Nhân Quả Cấp Hồi (*Arc-Level Causal Red-Team Gate*):** Kiến trúc `O(1)` và 14 cổng kiểm định cơ học chỉ giữ chặt nhất quán cục bộ (`Ch. N-1 → N`), dễ mù trước lỗ hổng xuyên trục `100+` chương hoặc lỗi cài sẵn ngay trong dàn khung gốc. Tại **mỗi mốc kết Hồi (`30–40` chương) và ngay trước khi khóa dàn khung Hồi mới**, bắt buộc chạy 1 lượt kiểm toán đối kháng đứng hẳn góc nhìn *độc giả khó tính ghét plot armor*, đối chiếu độc lập 4 trục *(cấm lấy dàn khung làm chuẩn duy nhất để tự cho đậu)*:
   - *(a) Mốc tiền truyện, truy nguồn phát ngôn & đồng hồ cắt cảnh:* Ai đã chết/bị giam/mất quyền vào năm nào thì chỉ được biết và chuẩn bị đúng những gì tồn tại trước mốc đó (chống *Prophetic Legacy*); mọi chi tiết trong **lời khai, công văn, báo cáo và cảnh cắt song song** bắt buộc truy được đúng nguồn chứng kiến (cấm nhồi nhầm thông tin của nhân vật B / thư khố vào miệng nhân vật A, cấm đảo thứ tự báo cáo → phê chuẩn → tuần tra giữa các cảnh cắt).
   - *(b) Ngẫu nhiên vs sắp đặt:* Tách bạch biến cố ngẫu nhiên khỏi di sản định sẵn; kiểm chứng mọi động cơ khởi phát của phản diện (vì sao phe địch biết tin đúng lúc đó, vì sao chờ nhiều năm mới hành động).
   - *(c) Độ bền nhất quán của khí cụ & quy luật:* Mọi khí cụ tạm/cải biên sẽ hỏng ở Hồi sau bắt buộc lộ dấu ma sát và cái giá thật ngay từ lần thực chiến đầu tiên (chống *Schrödinger Artifact*).
   - *(d) Đồng bộ ngược Sổ Phục Bút, Lộ Trình & Chống trùng tên xuyên Quyển:* Rà chéo `tien-do.json` (*foreshadowing*) và `lo-trinh-cac-arc.md` để khóa cứng các phục bút đã đóng, đồng thời chạy `--audit-outline` quét chéo tên riêng mới với các Quyển trước để không vô tình lấy trùng tên NPC quần chúng từng thoáng qua ở Quyển cũ.

---

## 12. Kiến trúc Tuyển tập / Kho Sưu Tầm Mở (*Open-Ended Anthology*) & Khóa Đa Sắc

Dùng cho các bộ truyện cấu trúc **2 tầng mở** (Tầng A gồm các truyện ngắn/hồ sơ độc lập đa thời đại; Tầng B là khung lưu trữ/người dẫn truyện không chạy về đại chiến trùm cuối):

1. **Bắt buộc gắn "Thẻ Khóa Sắc 5 dòng" ngay trong dàn khung mỗi hồ sơ** để đo và giữ quota thật từ gốc (không chờ viết xong mới phát hiện lệch):
   - **Kỹ thuật xử lý / dị bản:** luân phiên *đẩy logic gốc · đảo góc nhìn / người kể không đáng tin · va chạm 2 quy tắc · ngụy tạo/Rashomon · kinh dị nhận thức* — **cấm kể lại 1-1 thứ tự beat của chất liệu gốc** (sửa chữ mà giữ sườn 1-1 thì lỗi tái sinh); với đồng dao/cổ tích/nghi lễ bắt buộc áp dụng **Kỹ thuật Bẻ Khóa Dân Gian (*Folklore Subversion*)** & Phép Thử Thay Thế tại [02](./02-ky-thuat-van-chuong.md) Mục 7.11 (xoay vòng lối *giữ lời bẻ nghĩa* và *đổi 1–2 chữ giữ vần lật bài*, không lặp một kiểu đổi câu kết).
   - **Sắc thái:** xoay vòng theo ma trận sắc thái riêng của bộ, **cấm 2 hồ sơ liên tiếp trùng cùng sắc thái và cùng kiểu kết**.
   - **Kiểu kết & khóa quota:** phá độc tôn *"ác giả ác báo"* bằng tỷ lệ tối thiểu **`~35–40%` phi-nhân-quả / lệch chuẩn đạo đức** (quy luật vô cảm, kẻ mưu mô thoát nhờ thế mạng, hoặc cái giá lệch bậc), xen khoảng sáng **`~1/8` ấm dị / đẹp buồn có cái giá thật** (tách bạch rõ với kết *minh oan hành chính* ấm áp thông thường).
   - **Neo Khẩu Khí & vùng/thời đại:** khóa sẵn nhịp câu, vốn từ nghề và khẩu ngữ vùng/thời đại riêng của Tầng A (xem [02](./02-ky-thuat-van-chuong.md) Mục 6.5).
   - **Định dạng tài liệu, đầu mối mở & nhịp dư âm/cameo:** đa dạng hình thức tài liệu (băng thu, thư thiếu trang, biên bản mâu thuẫn, tin nhắn, điền dã trực tiếp ~30%) và sau giai đoạn mở màn định hình không khí, **chủ động giãn tỷ lệ dư âm/cameo cuối hồ sơ về `~50–60%`** để độc giả không đoán trước được khi nào truyện khép hẳn trên giấy.
2. **Kỷ luật chương đầu của truyện 2–3 phần:** Chương đầu của hồ sơ nhiều phần **bắt buộc có bước ngoặt tự thân** (đảo chiều nhận thức, vết nứt nghi kỵ hoặc tổn thất cục bộ ngay trong chương) — cấm viết chương 1 chỉ dựng nền + cắt cliffhanger rồi dồn hết cao trào sang chương 2.
3. **Khóa trần chữ khung 2 tầng, Đa dạng Khung Kể & Không Cố Định Main (*7 Framing Modes & 7 Ending Modes*):**
   - **Cấm rập khuôn 1 khung kể & 1 người dẫn truyện duy nhất:** Tuyển tập 2 tầng lấy **Không Gian / Kho Lưu Trữ / Thế Giới Chung** làm trục thay vì trói cứng 1 cá nhân dẫn mọi chương. Khuyến khích xoay vòng nhiều người dẫn truyện (*thủ kho hiện tại · đồng nghiệp kỹ thuật · nhân chứng thế hệ trước/cựu thủ kho · hoặc Pure Standalone 0% khung Tầng B*) và luân phiên **7 kiểu khung kể** (cấm 2 hồ sơ liên tiếp dùng cùng 1 kiểu): *(1) Kho lưu trữ cổ điển* · *(2) Mở Lạnh (Cold Open / Late Frame Reveal — nhảy thẳng Tầng A, cuối chương mới dùng Hard Frame Cut vật lý + định danh không gian chuẩn TTS chuyển về Tầng B)* · *(3) Khung Kể Sống (Living/Interrupted Frame — quán cà phê/quán ăn đêm/chuyến tàu có ngắt nhịp đối thoại & vặn ngược chi tiết thật)* · *(4) Đan Xen 2 Dòng Thời Gian (Parallel Braided — chỉ cho hồ sơ 2 chương, tối đa 2–3 nhịp đan)* · *(5) Hiện Vật Ngôn Ngữ Trần (Rashomon / Fragmented Archive / tin nhắn số chuyển hóa sạch TTS)* · *(6) Góc Nhìn Nhân Vật Phụ Tầng B (Side-POV)* · *(7) Thực địa trực tiếp hoặc Meta-Archive tại chính kho*.
   - **Khóa trần chữ & Cấm Lời Dẫn/Bút Phê Spoil Đáp Án (*No-Spoiler Epigraph*):** Khi dùng Lời Dẫn hoặc Hậu Kiểm, giữ gọn **Lời Dẫn (`180–320` chữ)** và **Hậu Kiểm (`150–280` chữ)**; cắt sạch xác nhận hành chính thừa. Mọi bút phê, ghi chú lề hay lời dẫn mở đầu **chỉ được gieo câu hỏi, chi tiết lệch hoặc dự cảm lạnh** — **tuyệt đối cấm viết toạc quy tắc sống sót / cách phá luật ngay trang 1**.
   - **Xoay vòng 7 Kiểu Kết Bài (cấm lặp mô-típ *"đóng tủ → thấy 1 mảnh đồ rơi"* ở mọi hồ sơ):** *(1) Cắt ngang ngay đỉnh Tầng A (Hard Cut Standalone — 0% quay về Tầng B)* · *(2) Lật bản thể hồ sơ (Late Frame Reveal)* · *(3) Mảnh đối chiếu hành chính lạnh cắt im (Cold Bureaucratic Postscript)* · *(4) Cú lệch người ngồi đối diện (Living Frame Twist)* · *(5) Lát cắt nhiều năm sau của Tầng A (Uncanny Afterlife)* · *(6) Dị chứng Meta-Archive cắn thẳng lên tài liệu/mục lục* · *(7) Negative Space đời thường (chỉ dùng hiếm `1–2` lần/Cuốn)*. Cấm 2 hồ sơ liên tiếp dùng cùng 1 kiểu kết.
4. **Chống "kết êm an toàn" & Chống khung Tầng B "tẩy rợn" (*Fallible Fieldwork & Anti-Cozy-Frame-Wash*):**
   - **Người dẫn truyện điền dã cũng phải biết thua (*Fallible Fieldwork*):** Khi nhân vật khung Tầng B trực tiếp đi thực địa, **cấm** cấp "khiên hóa giải 100%" (vụ nào tới cũng cứu kịp, dẹp êm, không ai chết). Phải có tỷ lệ thật cho những chuyến điền dã **cứu không kịp, mất người ngay trước mắt, hoặc buộc phải rút lui mang theo hậu quả không vá lại được**.
   - **Phá thế độc tôn "phá án xong xuôi / thoát thân gọn":** Không để đa số hồ sơ rơi vào khuôn *"kẻ xấu ra tòa hoặc bị quả báo, người kể sống khỏe về nhà"*. Phải bảo đảm tỷ lệ thật cho **Bad Ending nặng đô / vô tội mất trắng / quy luật vô cảm không cho lối thoát miễn phí**.
   - **Cấm khung Tầng B "tẩy rợn" cuối chương (*Anti-Cozy-Frame-Wash*):** Sau hồ sơ nặng đô/chết chóc, **cấm** khép đoạn Tầng B bằng không khí bình yên tròn trịa (mỉm cười uống trà ấm giữa phố yên ả, về phòng nghe mưa ngủ ngon, hay lặp câu báo cáo máy móc trạng thái ổn định) làm tan sạch dư chấn kinh dị vừa dựng. Khi nghỉ cameo siêu nhiên vẫn phải giữ **độ lạnh tâm lý / phản xạ ám ảnh thật** hoặc chốt bằng **Khoảng trống kinh dị 1 milimét (*Negative Space*)** rồi cắt im lặng.
