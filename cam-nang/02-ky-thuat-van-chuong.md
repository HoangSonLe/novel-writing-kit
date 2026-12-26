# 02 — Kỹ Thuật Văn Chương & Vệ Sinh Văn Bản

> Mọi thứ diễn ra **bên trong một chương**: trình bày, xưng hô, bộ lọc mùi AI, kỹ thuật dựng cảnh, cách đưa tri thức lên trang, giọng văn. Phần kỷ luật thực thi chi tiết (5 kỷ luật bung dàn ý, quy trình 5 bước) sống ở [Skill viết chương](../skills/sang-tac-va-bien-tap-tieu-thuyet.md); file này tóm tắt, bổ sung các luật Skill chưa có và chỉ ra khóa cấu hình tool tương ứng.

---

## 1. Trình bày & vệ sinh văn bản

Chuẩn này tối ưu cho đọc trên điện thoại và **đọc bằng giọng máy (TTS) tiếng Việt**. Phần lớn đã có cổng kiểm trong `audit-novel-chapter.py` (khóa `tts` trong config).

| Hạng mục | Luật | Khóa config / cổng |
| :--- | :--- | :--- |
| **Lời thoại** | Chọn **một** kiểu cho cả bộ và giữ 100%: ngoặc kép cong `“...”` (khuyên dùng) hoặc gạch đầu dòng `—`. Luôn có dấu kết câu (`.` `?` `!` `…`) trước dấu đóng ngoặc (cấm dấu phẩy kiểu dịch tiếng Anh `,”`), tách rõ lời thoại với dẫn chuyện. Ví dụ: `“Trà nguội rồi.” Bà đặt chén xuống. “Uống đi hay đổ đi?”` | `tts.dialogueStyle`, `forbidStraightQuotes`, `forbidEnglishCommaQuote` |
| **Dấu ba chấm** | Dùng ký tự `…`, không gõ ba dấu chấm rời. | `forbidAsciiEllipsis` |
| **Dấu gạch ngang chú thích AI (`—`)** | **Cấm** kẹp `—` giải thích/định nghĩa giữa thân câu văn kể hoặc ngắt lời thoại kiểu LLM (*Zero AI Em-Dash*) — thay bằng dấu phẩy, dấu chấm tách câu, dấu hai chấm hoặc `…` cho câu bị ngắt (nếu bộ dùng `—` đầu dòng cho thoại thì chỉ giữ đúng ở đầu dòng thoại). | `style.crutchCaps` (`"—": { "max": 0, "fromChapter": N }`) |
| **Dấu gạch chéo** | Cấm `/` trong thân chương (TTS đọc thành "trên"). | `forbidSlash` |
| **Ngày tháng** | Nếu buộc phải nêu (trích công văn, đại lễ) thì viết bằng chữ; cấm `12/3`, cấm chữ số Ả Rập cho ngày tháng trong thân chương. Sổ Cái và `Continuity Delta` mới dùng dạng số `DD/MM/năm`. | `style.max*` (Mục 3.3) |
| **Markdown & ký tự hậu trường** | Trong thân chương: **cấm tuyệt đối dấu `*` ở mọi hình thức** — cấm `*in nghiêng*` (kể cả tượng thanh, trích dẫn, suy nghĩ nội tâm hay tên riêng — viết văn xuôi trần thuần Việt để TTS đọc file `.md` không bị đọc thành *"sao ... sao"*), cấm `**đậm**`, cấm dòng `* * *` / `***`, cấm `` `backtick` ``, dấu chấm giữa `·`, nháy đơn `'...'`, ngoặc đơn chú thích kiểu hậu trường `(còn X mũi tên)`, tượng thanh tiếng Anh IN HOA (`WEE-OOO`, `BANG`) và **cấm phá bức tường thứ 4** dưới mọi hình thức: gọi `"Quyển Một/Hai"`, `"chương đường / chương trước"`, tự giới thiệu lặp danh tính nhân vật kể sau Ch. 1, tự đếm mốc/chỉ số `Continuity Delta` trong văn xuôi, hay chèn giọng lời tựa/trailer tác giả (*"Tôi cứ nghĩ… Tôi đã nhầm"*, dán nhãn premise truyện kiểu *"một dị bản đang thở của…"*). | `forbidAsterisk`, `forbidMiddleDot`, `forbidSingleQuotes`, `forbidParentheses`, `forbidEnglishSfx`, `forbidFourthWall`, `customFourthWallRegex` |
| **Ngắt cảnh** | Đổi thời điểm hoặc địa điểm trong chương: dùng **dòng trống chuyển đoạn kết hợp câu neo không gian–thời gian rõ ràng ở đầu cảnh mới**. **Cấm** dùng `* * *`, `***` hay `---` giữa thân chương (`---` chỉ dành ngăn khối `Continuity Delta`). | Cổng `G2 · Ngắt cảnh` |
| **Nối mạch N → N+1** | Chương sau bắt tiếp trực tiếp hậu quả hoặc hành động cuối chương trước. Cấm nhảy cóc bỏ qua bước chuẩn bị, trao đồ, kiểm tra an toàn diễn ra "ngoài màn hình". | Tinh đọc tay |
| **Tên chương** | 3–6 chữ, giàu hình ảnh hoặc không khí, không ghép hai vế bằng `&` hay `/`, không lộ trước bước ngoặt. | `length.titleMinWords`, `titleMaxWords`, `forbidTitleChars` |
| **Độ dài** | Chốt một **khoảng linh hoạt** theo nhịp cảnh (ví dụ `2.000–3.500` chữ); chương hành động/đối đầu tốc độ cao kết đẹp ở `2.200–2.600` chữ — **tuyệt đối cấm vẽ thêm tả cảnh lặp hay chi tiết thừa chỉ để cố chạm mốc chữ** (*Zero Padding for Word-Count*). | `length.minWords`, `maxWords` |
| **Khối hậu trường** | Cuối mỗi chương, dưới đường `---`, có khối `Continuity Delta` 3 dòng (xem [04](./04-quy-trinh-va-checklist.md) Mục B). Mọi ngày–giờ chính xác chỉ sống ở đây. | Cổng Delta |
| **Xuất ebook** | Không biên dịch ebook trong lúc đang viết chương; chỉ chạy khi tác giả yêu cầu. | — |

---

## 2. Hệ xưng hô

Xưng hô là thứ làm lộ "văn dịch" nhanh nhất. Chốt ngay ở Giai đoạn 0, ghi vào `story-bible.md` và khóa bằng `pronouns` trong config.

### 2.1. Nguyên tắc chung (mọi thể loại)

1. **Một hệ duy nhất cho cả bộ.** Không trộn hệ Tây cận đại với họ hàng làng quê Việt (`cháu – bác`, `chú` gọi người dưng) trong cùng một thế giới.
2. **Cấm cặp lệch ngữ vực `tôi – ngươi`.** Một người hoặc xưng `ta – ngươi` (cổ, trên–dưới, phi nhân) hoặc `tôi – ông/anh/cậu` (hiện đại, ngang hàng lạnh). Không ghép nửa nọ nửa kia.
3. **Xưng hô và ngữ khí mệnh lệnh phải khớp vai vế, tuổi tác lẫn cảm xúc thật của cảnh.** Kẻ thù kề dao không gọi nhau `anh – em` thân mật (lạnh lùng dùng `tôi – ông/anh` kèm gọi thẳng họ tên). Bề dưới hoặc người trẻ có thể phá lễ, hỗn hay gắt lên **khi đúng tính cách và cơn giận hoặc bức xúc vượt ngưỡng** (cố ý bùng nổ với kẻ ngu hoặc đáng khinh); ngược lại, khi nhân vật đang **hoảng loạn cầu cứu** hoặc vốn phải giữ phép với bề trên (như học trò với thầy cô, trẻ nhỏ với người lớn), cấm trượt vô thức sang mệnh lệnh cộc kiểu dịch máy (vd gọi “Cô ơi” rồi quát “im đi” — phải giữ khẩu khí cầu khẩn đúng tuổi và phép tắc).
4. **Tách tầng bằng xưng hô.** Dành riêng `ta – ngươi` cho tầng phi nhân, thần tính hoặc quyền lực tuyệt đối để người đọc *nghe* thấy ranh giới giữa phàm và phi phàm.
5. **Nhân vật có thể đổi xưng hô — nhưng phải là một biến cố.** Một nhân vật giữ vỏ bọc hiền từ rồi hạ sang `ta – ngươi` khi lộ mặt thật là một cú nhấn kịch tính; ghi lại trong bảng xưng hô.
6. **Bảng xưng hô là bảng khóa.** Mỗi nhân vật chính một dòng: gọi ai, xưng gì, với kẻ thù thế nào, ngoại lệ nào (mẫu ở [mau/story-bible.md](./mau/story-bible.md)).
7. **Gọi chức danh không độc tôn phải gọn miệng, phân định họ/tên và KHÔNG lặp kính ngữ từng câu (*Anti-Sir-Spam*).** Với chức danh/cấp bậc có nhiều người cùng giữ (*Thanh tra, Chấp sự, Đội trưởng, Thẩm phán*…), **cấm** gọi trần chức danh dài (`Thưa <Chức danh dài>`) lẫn ghép lê thê `Thưa + <chức danh dài ≥ 3 âm tiết> + <Họ>` trong lời thoại giao tiếp thường ngày vì vừa sượng miệng vừa vấp nhịp TTS. Chuẩn tự nhiên: **thuộc hạ trực tiếp** dùng luôn `Thưa ngài` / `Rõ, thưa ngài` (chỉ gọi `Thưa Ngài <Họ>` khi cùng lúc có nhiều cấp trên đứng cạnh cần phân định); **người ngoài / lính gác / đối trọng lịch sự** mở đầu bằng `Thưa Ngài <Họ>` hoặc `Ngài <Họ>` rồi các lượt nối tiếp rút gọn thành `Ngài` / gọi thẳng họ lúc căng. **Kỷ luật mật độ kính ngữ:** trong một cuộc hội thoại liên tục giữa cùng cặp trên–dưới, chỉ bắt nhịp kính ngữ (`Thưa ngài`, `Thưa Đức …`, `Thưa Cha`) **1 lần ở câu nhập cảnh/báo cáo đầu** (hoặc thêm tối đa 1 lần ở câu chốt lệnh thật trang trọng); mọi lượt hỏi–đáp, bổ sung hay phản biện ở giữa mạch phải đi thẳng vào nội dung, không đóng dấu `Thưa ngài` lặp máy móc từng câu, còn lượt nhận lệnh xen đa dạng `Rõ.`, `Hiểu rồi.` hoặc *Action Beat* gật/chụm gót (**trần cả chương: `thưa ngài <= 3`**, tôn xưng cao `<= 2`, khóa bằng `style.crutchCaps`). Cụm `<Chức danh dài> <Họ>` (không kèm `Thưa`) chỉ giữ cho dẫn chuyện, tự giới thiệu, xướng danh/công văn nghi lễ hoặc lời châm biếm có chủ đích.
8. **Tách bạch đại từ dẫn chuyện ngôi thứ ba với đại từ xưng hô thân mật trong thoại (*Narrator Pronoun Discipline*).** Khóa riêng đại từ dẫn chuyện cho từng nhân vật chính/phụ trong `story-bible.md` khớp đúng tuổi và tông bộ truyện (vd `hắn / cô bé / con bé / cô / lão` cho Dark Fantasy–Cổ trang; `anh / cô` nếu bộ Đô thị Việt chốt ngay từ đầu). **Tuyệt đối không để đại từ ngôi dưới/thân mật trong thoại (`em`, `cháu`, `con`…) rò ra ngoài ngoặc kép làm chủ ngữ/tân ngữ dẫn chuyện** (chỉ dùng danh từ quan hệ có định ngữ như `em gái`, `anh trai` khi cần nhấn quan hệ), và **không trộn hai đại từ dẫn chuyện cho cùng một người trong cùng một đoạn** (vd câu trước `của anh`, câu sau `tay trái hắn`; nếu giữ `anh` trong câu có người em/người thân làm chủ ngữ ở cảnh ấm áp thì tránh đặt `hắn` chung đoạn và dùng `hắn`/tên riêng ở cảnh lạnh hoặc đối đầu). Nhân vật lớn lên qua nhiều năm có thể chuyển bậc đại từ dẫn chuyện (`cô bé / con bé` → `cô`) ở đúng mốc tuổi để người đọc cảm nhận thời gian trôi.

### 2.2. Ba hệ mẫu

**Hệ A — Phương Tây cận đại / Gothic / Dark fantasy** (preset `dark-fantasy-quy-bi`)

| Quan hệ | Xưng hô |
| :--- | :--- |
| Ruột thịt, vợ chồng, người thân nhất | `anh – em` |
| Đời thường, xã giao, người lớn quen biết | `tôi – ông / bà / cậu / cô / anh` + họ hoặc tên kiểu Tây |
| Trẻ nhỏ gọi người già | có thể `cháu – ông / bà` |
| Đối đầu lạnh, quan chức, điều tra viên | `tôi – ông / anh / cậu`, gọi thẳng họ |
| Lưu manh, cò mồi, chửi thề tầng đáy | `tao – mày` |
| Tôn giáo (nếu có) | dưới gọi `Cha`, `Ngài`, `Thưa Đức …`; giáo sĩ giảng đạo `ta – con / các con` |
| Phi nhân, thần tính, tồn tại cổ xưa | **chỉ tầng này** mới `ta – ngươi` |

**Hệ B — Cổ trang / Tiên hiệp / Đông phương** (preset `co-trang-tien-hiep`)

| Quan hệ | Xưng hô |
| :--- | :--- |
| Ngang hàng xa lạ | `tại hạ – các hạ`, `ta – ngươi` (khi đối đầu) |
| Sư môn | `đệ tử – sư phụ`, `sư huynh / sư tỷ – sư đệ / sư muội` |
| Quan trường | `hạ quan – đại nhân`, `bổn quan` |
| Hoàng thất | `trẫm`, `bổn cung`, `nô tài / thần` |
| Thân mật | `huynh – muội`, `ta – nàng / chàng` |

Vùng cấm: từ hiện đại và Tây hóa (*ok, logic, phần trăm, nhún vai*), từ convert máy.

**Hệ C — Đô thị / Đời thường Việt Nam** (preset `do-thi-viet-nam`)

Dùng hệ họ hàng tự nhiên của tiếng Việt (`anh – em`, `cô – cháu`, `bác – cháu`, `mày – tao` bạn thân), lược chủ ngữ trong khẩu ngữ, phân vùng miền nếu cần. Vùng cấm: thoại dịch phim Mỹ (*"Chết tiệt, anh bạn"*, *"Ôi Chúa ơi"* khi nhân vật không theo đạo).

---

## 3. Danh sách đen khử mùi AI & văn dịch

Bản đầy đủ có ví dụ: [Skill §IV](../skills/sang-tac-va-bien-tap-tieu-thuyet.md). Ở đây là bản tra nhanh.

### 3.1. Vũ khí phải giữ (đừng xóa nhầm)

- Quy ước thoại đã chọn (Mục 1): dùng **cú pháp thoại thuần Việt** (dấu chấm/hỏi/than kết câu trong ngoặc kép + *Action Beat* tách câu kiểu `“...” Minh đặt ly xuống.`); **cấm** cú pháp thoại dịch sát tiếng Anh đặt dấu phẩy trong ngoặc rồi gắn động từ nói (`“...,” Minh nói khẽ`, `“...,” hắn đáp gọn`).
- Câu ngắn tách dòng ở điểm rơi cao trào, câu cụt, câu bỏ lửng, phép điệp có chủ ý — nhưng **không xé vụn** văn kể thường thành chuỗi 1 câu/đoạn liên tiếp và không liệt kê đánh số kiểu báo cáo (`Một: / Hai: / Ba:`) trong thân văn kể.
- **Chống phẳng nhịp & bão hòa motif cảm giác (*Anti-Rhythm-Flattening & Motif Saturation*):** Luôn giữ biên độ biến thiên độ dài câu rõ rệt giữa cảnh thở và cao trào (trả câu ngắn dứt khoát cho điểm rơi sinh tử; đặc biệt cảnh giác khi chạy công cụ biên tập ngoài dễ ghép phẳng mọi câu về cùng độ dài). Đồng thời khóa trần các từ/motif giác quan dễ bị lạm dụng theo thể loại (*lạnh, mùi, khựng, khẽ, gọn, cổ tay…*) vào `style.crutchCaps` của từng bộ (lưu ý nếu tool so chuỗi con thì đặt khoảng trắng dẫn đầu như `" gọn"` để không đụng *"ngọn"*, và tránh đụng tên nhân vật).

### 3.2. Bảy nhóm phải cắt

| # | Nhóm | Dấu hiệu | Sửa thành |
| :-: | :--- | :--- | :--- |
| 1 | **Đoạn kết răn dạy, tiên tri** | "Đêm buông xuống mang theo bao bí mật…", "Mọi thứ chỉ mới bắt đầu…", "Và khoảnh khắc ấy, cô hiểu rằng…" | Xóa. Dừng ở câu hành động hoặc câu thoại ngay trước đó. |
| 2 | **Đối lập làm dáng & gạch ngang chú thích AI (`—`)** | "Không chỉ là X, mà còn là Y", "Đó không phải X — đó là Y", kẹp vế giải thích bằng `—` dày đặc giữa thân câu, ba tính từ đối xứng ở mọi đoạn tả | Nói thẳng một ý; tách câu bằng dấu phẩy/chấm/hai chấm hoặc `…` khi ngắt lời; tả bằng một chi tiết đắt. |
| 3 | **Sáo ngữ cơ thể văn Âu–Mỹ** | thở ra hơi mình không biết đang nín; đốt ngón tay trắng bệch; ớn lạnh dọc sống lưng; không khí đặc quánh cắt được bằng dao; tim muốn nhảy khỏi lồng ngực | Một cử chỉ cụ thể, riêng của nhân vật này. |
| 4 | **Sáo ngữ convert Trung** | hít một ngụm khí lạnh; lạnh hừ một tiếng; khóe miệng nhếch đường cong tà mị; ánh mắt lóe tinh mang; đồng tử co rút | Như trên. |
| 5 | **Bệnh văn dịch tiếng Việt** | danh hóa "việc…", "sự…"; trạng ngữ "một cách…"; bị động gượng "được nhìn thấy bởi"; lặp "anh ấy / cô ấy" | Câu chủ động, động từ mạnh, lược đại từ khi đã rõ. |
| 6 | **Gồng triết lý** | uống ngụm nước cũng suy tư nhân sinh | Tả gọn đúng hành động. Để ý nghĩa đến từ tích lũy, không từ câu cảm thán. |
| 7 | **Mùi nhật ký ngày–giờ** | mở cảnh bằng "Tám giờ sáu phút tối ngày hai mươi ba…"; nhân vật nói "tối mười bảy ấy" | Xem 3.3. |

### 3.3. Ba tầng thời gian (luật bắt buộc)

Các ngưỡng dưới đây nằm trong khóa `style` của config (preset `dark-fantasy-quy-bi` bật sẵn; preset khác để `-1` là tắt — nên tự bật lại).

| Tầng | Được ghi gì | Giới hạn cơ học |
| :--- | :--- | :--- |
| **Hậu trường** (`Continuity Delta`, Sổ Cái) | Ngày–giờ chính xác tuyệt đối | Không giới hạn |
| **Lời thoại** | Thời gian tương đối và tên biến cố: "đêm nay", "hai hôm nữa", "trận dưới cống", "đêm bão sập cổng". Chỉ miễn trừ khi đọc công văn, biên bản hoặc gọi tên đại lễ. | `maxDialogueCalendarDates = 0` |
| **Văn kể & mở cảnh** | Ánh sáng, thời tiết, tiếng chuông, nhịp sinh hoạt, mức cạn lương thực | `maxTimestampOpeners ≤ 1`, `maxExactMinuteClocks ≤ 1`, `maxBodyCalendarDates ≤ 1` |

### 3.4. Chống "Mùi AI Cấu Trúc" — 4 Nguyên Tắc Dương Tính (V3)

Chỉ cấm từ khóa bề mặt (`một cách`, `—`, `không chỉ… mà còn…`) không đủ xóa mùi AI; ngược lại, nhồi quá nhiều luật cấm vào prompt (*Rule Bloat*) còn làm AI co về giọng báo cáo khô cứng. Bốn nguyên tắc dương tính sau đánh trực tiếp vào cấu trúc câu và tư duy viết:

1. **Quy tắc Danh Từ Trần (*70% Bare Nouns*):** Không trang điểm mọi đồ vật bằng chuỗi 4 lớp *chất liệu + màu sắc + trạng thái + vế lý lịch* (vd *"chiếc hộp thiếc sơn đen lót vải nỉ xám"*, *"cuốn sổ bìa da nâu sẫm sờn gáy"*). Gọi thẳng `cái hộp thiếc`, `quyển sổ`, `cái bàn`, `khẩu súng` ở phần lớn câu; chỉ phóng cận cảnh **1 chi tiết thật sự mang cảm xúc hoặc ký ức** trong mỗi đoạn.
2. **Cấm mở đầu kiểu "Flycam AI" (*Anti-Drone-Opener*):** Không mở cảnh bằng đường lia máy quay từ *trời mưa/mây → mái nhà → bậu cửa sổ → lia vào trong phòng thấy nhân vật ngồi dưới đèn*. Mở thẳng từ đôi tay, mùi vị, ma sát, thoại hoặc dòng suy nghĩ bên trong POV.
3. **Diệt bệnh giải phẫu GPS & Cấm né từ thông dụng gượng gạo:** Trong hành động/sinh hoạt, bỏ 70% định hướng `trái/phải`, mô tả vụn từng đốt ngón tay và la bàn 4–8 hướng thừa (chỉ giữ khi liên quan sống còn hoặc đặc điểm bất biến canon). Ngược lại, **không né gượng các từ tiếng Việt tự nhiên** (`nước lạnh`, `bánh khô`, `dặn khẽ`) bằng từ đồng nghĩa sượng chỉ để ép bảng đếm về `0`.
4. **Sống bên trong khẩu khí tiếng Việt của POV & Tôn trọng trí thông minh độc giả:** Viết bằng nhịp thở tiếng Việt thật (giữ biên độ dài–ngắn rộng, không băm toàn chương thành câu ngắn 12 chữ cụt hơi; tránh lặp kiểu mở đầu câu bằng vế trạng ngữ *"Chưa kịp…", "Đúng nhịp đó…"*). Cấm viết nguyên đoạn thuyết minh phân tích âm mưu hay câu định nghĩa kiểu từ điển (*"X là…, loại… dùng để…"*); cấm thoại kiểu diễn văn luật sư hay châm ngôn ngầu lòi đồng phục giữa các tầng lớp.

---

## 4. Kỹ thuật văn — bản đồ tra nhanh

Nguồn chuẩn: [Skill §I–III](../skills/sang-tac-va-bien-tap-tieu-thuyet.md).

| Kỹ thuật | Một câu nhớ | Lỗi điển hình nó chữa |
| :--- | :--- | :--- |
| **Bung cảnh (*Scene Expansion*)** | Một beat dàn ý = một cảnh sống có không gian, ma sát, thoại, hậu quả. | Chương đọc như tóm tắt kịch bản. |
| **Cách ly POV + cắt cảnh song song** | Nhân vật chỉ biết những gì POV của họ đã thấy; cắt cảnh phụ (300–600 chữ, tách bằng dòng trống + câu neo thời gian/không gian) cho độc giả biết trước nhưng nhân vật thì không. | Main "tình cờ nghe lỏm"; nhân vật biết điều chưa ai nói. |
| **Zero Idiot-Ball** | Mọi đối thủ hành động tối ưu trong giới hạn thông tin, nỗi sợ, lòng tham, cái tôi của họ. | Phản diện ngu để Main thắng. |
| **Cliffhanger có kiểm soát** | Dừng đúng beat cuối dàn ý; móc câu bằng hành động hoặc thông tin, không bằng lời tiên tri. | Chương lố sang beat của chương sau; câu kết răn dạy. |
| **Dừng hỏi theo ngưỡng** | Chỉ hỏi tác giả khi gãy khung sườn; chi tiết vặt thì tự quyết theo canon rồi đồng bộ ngược dàn khung. | Hỏi lặt vặt; hoặc tự lấp liếm lỗ cấu trúc. |
| **Khoảng cách tâm thức / lời nửa trực tiếp** | Kéo xa khi nén thời gian, zoom sát nhịp thở khi sinh tử; nhuộm lời kể bằng từ vựng của nhân vật POV. | "Hắn nghĩ rằng…" lặp liên tục. |
| **Giác quan có chọn lọc** | Không gian lọc qua mắt nghề nghiệp của POV (thợ săn để ý hướng gió, thương nhân để ý chất vải). | Tả cảnh kiểu bách khoa; gán nhãn cảm xúc. |
| **Thoại hai tầng + action beat** | Người thật nói lảng, hỏi ngược, im lặng. Thay "nói lạnh lùng" bằng một hành động đi kèm. Che tên người nói vẫn nhận ra ai. | Thoại toạc 100%; mọi nhân vật cùng một giọng. |
| **Phân tầng trí tuệ** | 3 tầng: số đông bản năng · khôn vặt có nghề · Main/phản diện lớn ứng biến khi vỡ kịch bản. | "Cả thế giới 200 IQ" hoặc "cả thế giới ngu". |
| **Bộ chuyển hệ thể loại** | Khóa từ vựng và nhịp câu theo hệ (cổ trang · gothic · đô thị Việt · trinh thám · sci-fi) trước khi viết. | Lẫn "đan điền" vào thế giới Tây; "ok" vào cổ trang. |
| **Mở cảnh ăn ngay & Căng thẳng vi mô** | Xoay vòng 4 kiểu mở cảnh (nghịch lý lạnh · giữa hành động · thoại xung đột · bối cảnh có mồi lệch); cảnh tĩnh vẫn giữ 1 ma sát ngầm (*Micro-Tension*). | Chương nào cũng mở thời tiết chậm nóng; cảnh đối thoại/nghỉ bị phẳng, "chết". |
| **Giọng kể có thái độ (*Opinionated Voice*)** | Nhuộm lời kể cận POV bằng góc nhìn nghề nghiệp và châm biếm khô đúng tông (*4 Style Dials* ở Skill §II.7). | Văn sạch lỗi nhưng vô cảm như ống kính camera. |
| **Hứa hẹn → Tiến độ → Trả thưởng & Nhịp Căng–Xả** | Mỗi chương nhích rõ tiến độ 1 mồi câu đang treo; tận dụng chênh lệch thông tin không hạ trí; xen khoảng thở/mỏ neo nhân tính ngắn. | Chương dậm chân tại chỗ; kéo u ám liên tục làm độc giả chai sạn. |
| **Chủ động bẻ bàn cờ & Khách qua đường có hồn** | Main chủ động tạo thế với nguyên tắc sắc nét; NPC ngắn vai có 1 nét riêng + 1 lựa chọn bộc lộ khí chất trước khi rời cảnh. | Main chỉ bị động đỡ đòn; nhân vật phụ mờ nhạt như công cụ. |

---

## 5. Đưa tri thức thế giới lên trang

Kiến trúc tri thức (phân tầng, kênh xuất xứ, tháp bí mật) ở [03](./03-kien-truc-truong-thien.md) Mục 4. Đây là luật **viết**.

1. **Tách hai loại kiến thức.**
   - *Loại 1 — thường thức công khai:* lịch sử chính thống, thiết chế, tiền tệ, nghề nghiệp mà dân thường đều biết. Được lồng **2–3 câu dẫn truyện** ngay lần đầu câu chuyện chạm tới, theo đúng phiên bản đại chúng (kể cả khi phiên bản đó sai — giữ "lớp sương" để cú lật sau mạnh hơn).
   - *Loại 2 — tri thức ẩn theo mạch truyện:* chân tướng lịch sử, cơ chế sức mạnh sâu, bí mật thế lực. Không bao giờ vào dẫn truyện thường thức; chỉ lộ qua kênh xuất xứ hợp lệ và đúng tầng hiểu biết của nhân vật POV. Khóa bằng `loreLeaksByVolume` trong config.
2. **Neo thứ bậc khi chạm lần đầu.** Chức danh, phẩm trật, tổ chức công khai lần đầu đóng vai trò trong cảnh → 1–3 câu (dẫn truyện hoặc va chạm quyền lực) cho người đọc biết nó **đứng trên ai, dưới ai, nắm thực quyền gì**. Theo dõi trong *Reader-Facing Lore Tracker* (Bảng 5 Sổ Cái).
3. **Neo hình 3 mức — Chống lặp thẻ ngoại hình (*Anti-Stat-Block Repetition*):**
   - *Cấm tuyệt đối (Stat-Block):* Sau lần lên hình đầu tiên (1–2 câu neo vóc dáng, tuổi ước lượng, nét mặt/sẹo, trang phục, mùi/tật), **cấm** đọc lại tuổi tác, liệt kê cụm 2–3 đặc điểm tĩnh liên tiếp khi diện mạo không đổi, hoặc nhắc chi tiết ẩn ngoài tầm nhìn POV.
   - *Giữ có tiết chế (Active Leitmotif):* Chỉ nhắc **tối đa 1 chi tiết** khi nó gắn vào **động từ hành động, tín hiệu đảo chiều tâm lý hoặc nhận diện điện ảnh** (vd: ngừng búng đồng xu khi hoảng, đẩy kính soi vật chứng, mùi đặc trưng báo nguy trong bóng tối) — không dùng làm tính từ trang trí.
   - *Mỏ neo tái xuất:* Chỉ khi nhân vật **vắng mặt dài (>= 15 chương)** hoặc **có thay đổi thật sự về ngoại hình/diện mạo** (bị thương, gầy đi, đổi áo, già đi sau time-skip) mới chấm phá lại 1 nét ngắn để kéo hình ảnh về cho độc giả dài kỳ.
   - *Chống lặp biệt danh dài & mâu thuẫn cảm giác nội câu (*Anti-Nickname-Collision & Sensory Consistency*):* Với nhân vật có **biệt danh gắn nghề nghiệp/bối cảnh** (*Lò Rèn, Mắt Cú, Thợ Khóa…*), chỉ giới thiệu đủ biệt danh **1 lần khi ra mắt** (hoặc khi nhân vật khác gọi châm biếm trong thoại); toàn bộ văn kể về sau gọi gọn bằng tên/danh xưng ngắn — **cấm** lặp nguyên cụm biệt danh dài làm tên cứng gây đụng chữ với chính từ bối cảnh trong cùng vế câu (vd: *xưởng nhà Bác Lò Rèn nóng hầm hập hơi lò rèn*; khóa cảnh báo tại cổng `G8 · Lặp tên/từ sát vế`). Đồng thời chống **quán tính tính từ phản xạ** đá ngược vật lý của cảnh (vd: xưởng rèn nóng hầm hập nhưng lại tả đe sắt *lạnh buốt*); luôn tự đọc rà 1 lượt bằng tai người đọc sau khi script báo sạch lỗi.
4. **Giấu tên trước nguồn.** Tên chuyên biệt của một khái niệm Loại 2 chỉ được dùng **sau khi** nó đến qua một kênh hợp lệ. Trước đó, cả nhân vật lẫn lời kể cận POV chỉ mô tả bằng hình dạng hoặc cảm giác ("mảnh kim loại nóng dưới xương ức", "thứ thuốc không rõ gốc").
5. **Giải thích một lần & Chống sổ kế toán chế đồ (*One-Time Exposition · One-Time Craft & Off-Screen Maintenance*):**
   - *Khái niệm / Lore:* Đã định nghĩa rõ một lần thì lần sau chỉ gọi tên và cho thấy hệ quả. Không kẹp `—` định nghĩa lại; chỉ bổ sung khi có tầng thông tin mới.
   - *Quy trình chế tác, luyện dược, bảo trì & kiểm kho (*Rõ Nhân–Quả Trực Quan · Anti-Accounting*):* Tách rạch ròi **hậu trường kế toán** (`Continuity Delta` & Sổ Cái khóa đủ số học cộng–trừ *No-Asspull*) với **thân chương văn chương**. Cấm viết kiểu sổ tay liệt kê ốc vít, tỉ lệ hay bảng giá lẻ khiến độc giả đọc lướt — **NHƯNG cũng tuyệt đối cấm cắt gọt quá đà thành kiểu nhảy cóc "bỏ đồ vào nồi tự tan / gạt khóa tự mở" làm người đọc không hình dung nổi**. Với **lần đầu tiên** thực hiện một quy trình cốt lõi (pha thuốc đột phá, tẩy tạp, phá bẫy lớn, kích cơ chế mới), bắt buộc đi đủ **3 nhịp trực quan đọc 1 lần thấy ngay**: *(1) làm gì / đặt đồ ra sao → (2) các thành phần hoặc đạo cụ tương tác, chọi nhau thế nào → (3) sai một nhịp thì hỏng hoặc trả giá ở đâu* (với dị chất rắn hóa lỏng, neo gọn 1 câu bản chất để người đọc thấy tự nhiên). Từ lần thứ hai trở đi (đúc lại đạn, tái khắc, lọc thuốc định kỳ, xếp túi đồ), **đẩy thao tác sang hậu trường (*off-screen*) và nén gọn 1–2 câu** chốt kết quả cùng cái giá.
6. **Không infodump & quy tắc 2 nhóm đạo cụ/năng lực.** Lịch sử, địa lý, kinh tế, luật sức mạnh chỉ hé ra khi va chạm với hành động. Với đạo cụ/năng lực, **luôn khóa công dụng, giới hạn và điểm mù trong World Bible TRƯỚC khi viết cảnh đối đầu** (cấm để Main thoát nạn rồi vài chương sau mới bịa luật vá lỗi):
   - *Chống "mù map" không cần infodump (Macro-Frame & Hình khối 3D):* Cấm viết Chương 0 giảng lịch sử hay đổ full bản đồ đại lục sớm, nhưng trong 1–2 chương mở màn của thế giới dị luật/đa tầng **bắt buộc neo gọn bằng hình ảnh POV**: (a) 1–2 câu thường thức Loại 1 chốt quy luật nền (vì sao các vùng/lực lượng trái luật lại ở cạnh nhau) để độc giả có "vỏ hộp" gắn các tiểu tiết, và (b) 1 hình khối địa hình–kiến trúc cụ thể + 1 cú "lia máy" khi nhân vật di chuyển giữa các khu/tầng thay vì nén danh sách phương hướng rời rạc vào một câu.
   - *Khí cụ chính quy / luật đấu trí công khai:* cho lộ tự nhiên qua hành động & kết quả ngay lần đầu dùng (hoặc 1–2 câu độc thoại nghề nghiệp) — không dựng "thuộc hạ ngốc" hỏi mồi để sếp giảng bài.
   - *Di vật bị nguyền / dị tượng / bài tẩy phản diện:* cấm giải thích thẳng bằng thoại; chỉ tả hiện tượng và cái giá/tác dụng phụ để nhân vật và độc giả tự ghép mảnh sau va chạm thực chiến.
   - *Giải nút đấu trí nghịch trực giác (*Clarifying Friction — 1 lần, 1–3 câu*):* Khi nhân vật chọn nước đi ngược lẽ thường dễ khiến độc giả tưởng là lỗ hổng (như cố ý không tấn công ngay, nhượng bộ có tính toán hay bỏ qua món lời lớn), bắt buộc làm sáng tỏ đúng **ràng buộc / cái giá** (*"không làm X vì vướng Y"*) gọn trong **1–3 câu**, **đúng 1 lần** (*One-Time Exposition*) qua 1 trong 3 kênh tự nhiên: *(a)* phản biện chuyên môn có lý của cấp dưới/đồng minh bị bác ngắn bằng rủi ro thật (cấm hạ trí thuộc hạ hỏi mồi); *(b)* cọ xát lợi ích khi đối chất/mặc cả; hoặc *(c)* 1–2 câu suy luận cận POV gắn vật chứng (cấm liệt kê *"một là/hai là"*). **Phân biệt rõ thời điểm:** ràng buộc nền / lý do "không hành động" chốt ngay lúc ra quyết định; còn **bài tẩy / bẫy úp sọt đang giấu** cấm giải trước trận — chỉ thả 1 chi tiết mồi rồi chốt 1–2 câu ở khoảnh khắc lật bài hoặc ngay sau trận để giữ trọn cú giật.
7. **Ngân sách thuật ngữ, tránh chồng nghĩa, chuẩn viết hoa tiếng Việt & mở ống kính đầu truyện (*Chống bội thực thế giới lạ & Anti-Game-Title-Case*):**
   - Mỗi quyển chỉ giới thiệu thêm khoảng 3–4 thuật ngữ mới trọng tâm; ưu tiên dùng từ phổ thông (*trưởng xưởng*, *đội trưởng*, *cơn giật mạch*) thay vì nặn danh từ viết hoa hay chuỗi từ ghép trùng gốc cho mọi chi tiết.
   - **Chuẩn viết hoa tiếng Việt (*Anti-Game-Title-Case*):** Chỉ viết hoa **tên người, địa danh riêng, tên tổ chức/giới/cảnh giới lớn và tên dự án chính thức** đã khóa. **Cấm** bê nguyên kiểu viết hoa từng chữ (Title Case) từ dàn ý/`Continuity Delta` thả vào văn kể cho khái niệm phổ thông, cơ chế kỹ thuật, vũ khí chế tay hay loại từ đứng trước (`cây nỏ…`, `bom khói…`, `mũi tên tẩm độc…`, `gã…`, `lời nguyền`, `quy tắc`, `phong ấn`, `trận pháp`…) và cấm viết hoa–thường bất nhất cho cùng một cụm trong một quyển (khóa cảnh báo tại `style.overCapitalizedPatterns`, bật từ chương `style.overCapitalizedFromChapter`).
   - **Kiềm chế dấu chấm than:** Chốt ngưỡng theo tông truyện (vd với giọng trầm lạnh: `! <= 30`, `!! <= 3`, `lập tức <= 5`/chương) để cao trào không biến thành la hét; khóa cảnh báo tại `style.maxExclamations`, `style.maxDoubleExclamations` (bật từ chương `style.exclamationCheckFromChapter`) và `style.crutchCaps` (mỗi cụm nhận số trần hoặc `{"max": N, "fromChapter": M}`).
   - **Ước lượng tự nhiên, chống đọc khung số từ dàn ý/hồ sơ (*Anti-Outline-Precision*):** Khi POV nhìn người lạ lần đầu chỉ tả khoảng tuổi tự nhiên (*trạc ngoài năm mươi*, *trạc đôi mươi*), cấm đọc tuổi lẻ tới hàng đơn vị từ hồ sơ nhân vật (*trạc năm mươi sáu tuổi*, *bốn mươi hai tuổi*); tương tự, **cấm để nhân vật đọc trơn khung số/hạn mức chính xác lấy từ dàn ý** (*"kéo thêm mười đến mười hai tháng"*, *"mất đúng ba tuần"*) cho thứ họ **chưa chế tạo hay kiểm chứng thực địa** — phải chuyển thành phỏng đoán có độ mở theo góc nhìn nghề nghiệp (*"nhẩm chừng"*, *"họa may cầm cự thêm được độ nửa năm tới gần một năm"*), chỉ chốt số chặt sau khi đã đo hoặc thử thật.
   - **Tách rạch ròi trục Thời gian vs trục Không gian:** Cấm dùng một từ vốn mang nghĩa thời gian (như *Kỷ*, *Thời đại*) để gọi địa danh/vùng không gian trên bản đồ gây ma sát nhận thức cho độc giả mới.
   - **Mở ống kính 1 chương = 1 trục nhận thức (Ch. 1–4 với thế giới *high-concept*):** Ch. 1 ưu tiên 3–4 câu thường thức Loại 1 khóa khung tổng thể + cho nhân vật **di chuyển thật qua địa hình** để vẽ bản đồ 3D (thay vì ngồi phòng kín liệt kê tên nơi chốn), kết bằng cú móc biến cố; tránh nhồi đồng thời trận chiến lớn + đồng hồ sinh tử + 4–5 phục bút quyển sau vào cùng một đêm mở màn không có nhịp thở ban ngày.
8. **Chống báo cáo kỹ thuật & chống điểm danh tồn kho trong thân truyện (*Tảng Băng Trôi & Đồ dùng mới nhắc*):**
   - **Nguyên tắc Tảng Băng Trôi (80/20):** Hậu trường vẫn tính toán chặt chẽ 100% logic, nhưng viết lên trang **chỉ giữ 20% hình ảnh sờ thấy, nghe thấy, cảm thấy được**, bỏ 80% giải thích cơ học/giải phẫu/điện học kiểu sách giáo khoa. Cấm chẻ thời gian thành phép cộng phần mười giây (`0,4s đầu + 0,4s giữa + 0,3s cuối`) hay dùng thuật ngữ hàn lâm nặng nề (*không trở kháng, trục đảo pha, đốt sống ngực thứ 3–4, lõi ferit...*) khi có cách tả đời thường 1 giây hiểu ngay (*một nhịp tim hụt, mẩu dây đồng uốn cong, kẽ xương sau lưng, cục pin cũ*).
   - **Khóa "1 câu tối đa 1 thuật ngữ riêng" & Quy Tắc Số 3 (*Mental-Movie Clarity · Rule of 3*):** Không chất đống 3–4 khái niệm chuyên biệt của truyện vào cùng một câu kể hoặc câu thoại; cảnh chế tạo chỉ nêu **2–3 mảnh cốt lõi tạo ra công dụng**, tuyệt đối không đọc hóa đơn từng con ốc, từng ly sáp hay giá từng món lặt vặt. Để cả độc giả đọc mắt lẫn nghe audio không bị quá tải trí nhớ ngắn hạn: *(a)* trong **1 cảnh đối chất / điều tra / giao dịch**, chỉ xoay quanh tối đa **2–3 vật chứng hoặc giấy tờ cốt lõi** — mọi chuỗi cộng trừ hơn 2 phép tính chỉ nêu **số tròn kết quả** trong thân văn/thoại (bảng tính chi li cất hết vào `Continuity Delta`); *(b)* trong **1 cảnh di chuyển / rình rập / phục kích**, chỉ neo **2–3 mốc không gian nhìn thấy bằng mắt** nối theo góc quay POV, cấm rải la bàn 6–7 hướng đông–tây–nam–bắc; *(c)* **1 đoạn văn kể 1 khoảnh khắc liền mạch**, cấm dồn 4–6 mốc thời gian–địa điểm (*đêm qua → sáng nay → chiều nay → tối nay*) vào một khối chữ dày đặc.
   - **Khóa "Đồ nào dùng mới nhắc" (*No Inline Inventory Audit*):** Số dư tồn kho, sẹo/thương tích cũ và vật phẩm ẩn không tham gia trực tiếp vào hành động của cảnh đó chỉ kiểm toán trong `Continuity Delta` cuối chương — **cấm** lôi ra nhắc lặp trong thân truyện để "chứng minh nhớ bài".
   - **Neo cảnh 1 lần (*One-Time Scene Anchor*), Chống lặp thước đo bước chân (*Anti-Step-Counter*), Đối thoại đúng nhịp cảnh (*Context-Aware Dialogue · Zero Marvel Banter*) & Độ dài linh hoạt:** Khi mở cảnh mới chỉ neo ánh sáng–mùi–không gian **đúng 1 lần gọn (2–3 câu)**, cấm lặp đi lặp lại mô tả thời tiết/sương/đèn khí ở đầu các đoạn kế tiếp trong cùng cảnh (tối ưu cho người nghe audio/TTS). Chỉ nêu cự ly `cách X bước` khi thật sự quyết định tầm bắn/nguy hiểm sinh tử (khóa `style.maxStepDistanceMentions <= 6`/chương); còn lại tả bằng vị trí tự nhiên (*ngay ngưỡng cửa, sát vai, bên góc tường*). **Phân loại mật độ thoại theo đúng nhịp cảnh & tính cách:** cảnh điều tra, đối chất giằng co (chưa nổ súng), thương lượng, đời thường và khoảng lặng sau trận cần đối thoại sống động hai tầng *subtext* (`~25–40%`, không tóm tắt tường thuật chay); ngược lại, trong cảnh **phục kích bất ngờ, giao tranh sinh tử tốc độ cao, lẩn trốn hoặc khi nhân vật đang đóng vai sợ sệt/giữ vỏ bọc**, **TUYỆT ĐỐI CẤM vừa né đòn vừa cà khịa/đối đáp dài kiểu phim hành động Mỹ hay anime (*Zero Marvel Banter*)** — những cảnh này được quyền ít thoại (`~5–15%`) để tập trung vào áp lực giác quan gọn sắc và hành động vật lý, chỉ giữ vài câu cực ngắn lúc chạm mặt/khẩu lệnh hoặc đẩy đối thoại sang khoảng lặng ngay sau trận (cổng `style.minDialogueRatioPct: 10` chỉ cảnh báo chương câm kéo chữ bất thường, miễn trừ hoàn toàn chương solo/phục kích/đấu tốc độ cao). **Cấm thoại sáo rỗng & thoại thuyết minh (*Zero Filler Dialogue · Zero Announcer Exposition*):** mọi câu thoại phải làm ít nhất 1 việc thật (đẩy thông tin/kèo, tạo ma sát xung đột, đánh tâm lý, bộc lộ tính cách/quan hệ hoặc gieo manh mối) — tuyệt đối không vẽ thêm thoại xã giao/bình thời tiết vô nghĩa chỉ để kéo chữ hay chạy theo tỉ lệ `%` thoại, **cấm để nhân vật đọc to bảng chỉ số/tên đồ/bậc sức mạnh của đối thủ hộ độc giả giữa lúc giao tranh** (*"Đồng đạo bậc dưới, lại còn dùng phù X!"*), và **cấm kẻ cáo già hô to chê bai trong khói/bóng tối làm tự lộ vị trí** (và phải khớp đúng tầm nhìn POV nhân vật đang nói). Tuyệt đối không bôi chữ chỉ để ép đủ độ dài.
   - **Tín Hiệu Chữ Ký & Co Giãn Mô Tả Kỹ Năng 3 Tầng (*Audio-First Skill Shorthand*):** Để độc giả — đặc biệt người nghe audio/TTS — nhớ sắc bộ năng lực mà không bị lặp lê thê về sau, mỗi kỹ năng cốt lõi (của cả nhân vật chính lẫn đối thủ) gắn cố định **1 tên gọn sạch trùng âm + 1 động tác chữ ký + 1 hình/âm siêu thực không thể nhầm với kỹ năng phàm nhân**, tách câu ngắn `10–18` chữ theo nhịp `Động tác → Hình/Âm → Tác động` khi ra đòn, và co giãn theo **3 tầng**: *(1) Tầng 1 — Đóng dấu ký ức* (lần đầu dùng + `1–2` lần củng cố: tả đủ động tác, hình/âm siêu thực và cái giá); *(2) Tầng 2 — Rút gọn 1 nhịp neo* (từ lần thứ `3–4` trong cùng bậc: **bỏ sạch giải thích cơ chế**, chỉ giữ đúng tên/động tác + `1` nét hình/âm gọn `8–15` chữ để não người nghe tự bật lại hình ảnh cũ); *(3) Tầng 3 — Bản năng tự động* (khi đã lên bậc cao hơn: gọi trần hành động/tên trong `3–6` chữ; chỉ bung tả lại khi ghép **combo mới**, gặp **khắc chế bất ngờ** hoặc sau khi kỹ năng vắng mặt `>= 30–40` chương cần chấm 1 nét hâm nóng trí nhớ).
9. **Chống "Ông Thầy Vạn Năng" & Hồi Tưởng Dạy Nghề Lặp Khuôn (*Anti-Omniscient-Mentor & Present-Tense Competence*):**
   - **Khóa chuyên môn hẹp cho sư phụ/tiền bối:** Mỗi nhân vật thầy chỉ nắm **1–2 lĩnh vực chuyên môn cố định**; tuyệt đối không biến thầy thành "bách khoa vạn năng" cái gì từ luyện thuốc, đúc kim loại, đóng sách, phá khóa tới hợp đồng hay đồng hồ cũng từng dạy Main.
   - **Cấm dùng hồi tưởng dạy nghề giải thích kỹ năng vặt:** Cấm lặp công thức *"Năm mười bảy/mười tám tuổi dưới xưởng thầy, hắn từng làm hỏng… bị thầy phạt/gõ thước"* mỗi khi Main xử lý tình huống. Bản lĩnh của Main phải hiện ngay ở **thì hiện tại** qua quan sát sắc, suy luận thực địa, thử–sai trong cảnh hoặc kinh nghiệm **chính Main đã tự trải qua ở các chương trước** / học từ nhân vật mới; đồng thời giữ điểm mù thật ở mảng ngoài nghề.
   - **Ký ức về sư phụ chỉ dành cho cốt truyện & cảm xúc chính:** Chỉ mở lại ký ức về thầy khi đụng bí mật cốt truyện, di vật hoặc dây cảm xúc nhân vật — không dùng như máy biện minh kỹ thuật.

---

## 6. Giai cấp, đời sống & khẩu ngữ trên trang

1. **Show giai cấp bằng giác quan, không giảng xã hội học.** Địa vị hiện qua: màu và độ sáng ánh đèn, mùi không khí, khẩu phần ăn, chất lượng thuốc men, màu quần áo, chất liệu đồ dùng, ngôn ngữ và tật hành vi. Một tầng lớp có ít nhất 3 dấu hiệu giác quan riêng ghi trong `story-bible.md`.
2. **Khẩu ngữ bản địa thay câu dịch phim.** Mỗi thế giới cần một kho nhỏ: 2 câu chào tạm biệt theo tầng lớp, 2–3 câu chửi thề hoặc cảm thán, 2–3 thành ngữ sinh ra từ chính điều kiện sống của thế giới đó. Câu chửi phải "mọc" từ đời sống nhân vật (người làm lò chửi bằng tro và than, dân chài chửi bằng gió và nước).
3. **Đời sống real có chủ đích & tâm lý "đứng núi này trông núi nọ" (dùng thưa).** Cảnh ăn uống, mua bán, tiền trọ, tăng ca, mặc cả hay chuyện vặt gia đình không phải để lấp chữ: mỗi lát cắt đời thường phải làm ít nhất một việc — dựng quan hệ, gieo manh mối, cho thấy áp lực kinh tế, hoặc làm nền tương phản cho biến cố sắp tới. Khi thế giới chia nhiều tầng lớp/vùng đất/phe phái, có thể lồng thật tiết chế lời cảm thán kiểu **"đứng núi này trông núi nọ"** của dân thường qua hội thoại thoáng qua ngoài phố/quán ăn — **khóa tần suất tối đa 1 lát cắt ngắn (~80–130 chữ) mỗi 3–5 chương**, chỉ ở nhịp nghỉ/chuyển cảnh đời thường, để `0` ở chương hành động/điều tra kín/cao trào và cấm lặp lại cùng một cặp so sánh hay biến thành giảng đạo.
4. **Tia lửa ấm.** Truyện u ám vẫn cần những chi tiết nhỏ cho thấy con người còn giữ phẩm giá (một tục chia sẻ không hỏi tên, một chậu cây giữ được qua mùa rét, một câu châm ngôn lì lợm của tầng dưới). Đây là thuốc chống "mỏi u ám" — xem [01](./01-thiet-luat-cot-loi.md) Thiết Luật 8.
5. **Khóa Khẩu Khí chống giọng đồng phục (*Anti-Uniform Voice*):** Với bộ đa POV hoặc tuyển tập nhiều nhân chứng khác tuổi/nghề/vùng/thời đại, bắt buộc gắn **1 dòng Neo Khẩu Khí** ngay từ dàn khung (nhịp câu, vốn từ nghề nghiệp, khẩu ngữ vùng/thời đại vừa độ). Tuyệt đối cấm để nhân chứng bình dân hay lời ghi âm miệng tuôn văn viết học thuật bóng bẩy đồng phục cùng giọng người kể khung.

---

## 7. Viết kinh dị và cảnh rợn (dùng cho mọi thể loại có yếu tố sợ)

1. **Cấm tính từ rỗng phóng đại.** Không "nỗi kinh hoàng không thể diễn tả", "sự điên loạn tột cùng".
2. **Tả bằng sai lệch lạnh của vật lý và ký ức.** Cầu thang quen bảy bậc nay thành chín bậc; nhân vật bỗng quên cách viết chữ đầu tên người thân; tiếng bước chân vang trước khi gót chạm đất.
3. **Tĩnh trước, rợn sau.** Mở bằng thứ bình thường (tách trà nguội, tiếng đồng hồ, ánh đèn vàng) rồi thả **một** chi tiết sai quy luật.
4. **Điên có lý lẽ riêng.** Kẻ mất trí không gào thét vô nghĩa; hành vi kỳ quái của họ phản chiếu một quy luật có thật của thế giới — và có thể là manh mối.
5. **Nhận thức không đáng tin (dùng tiết chế).** Một cảnh hội thoại tự nhiên, rồi một chi tiết lệch (bóng đổ ngược, nhắc chuyện chưa từng xảy ra) khiến người đọc lạnh gáy nhận ra nãy giờ có gì đó sai.
6. **Tài nguyên đếm ngược.** Nỗi sợ thật đến từ việc đếm được: số đạn, số liều thuốc, số giờ đèn dầu, số người còn lại.
7. **Vũ trụ thờ ơ mạnh hơn ác nhân căm ghét.** Thảm họa lớn nhất thường không nhắm vào ai — chỉ là thứ gì đó cựa mình.
8. **Khoảng trống kinh dị (*Negative Space* — chừa chỗ cho não người đọc tự sợ).** Thứ không tả hết đáng sợ hơn thứ giải thích đủ 100%. Neo cảnh bằng **1 chi tiết đời thường cực cụ thể nhưng lệch đúng 1 milimét** (cửa vốn khóa nay hé một đốt tay, giọng người quen đều quá mức) rồi **cắt im lặng** — cấm tả cặn kẽ diện mạo quái vật hay thuyết minh hết cơ chế dị tượng.
9. **Đưa bất thường lên sớm, xé nhỏ tiền truyện (*Early Hook, Fragmented Backstory*):** Cấm đổ 60–70% chương mở đầu thành khối hồi ức/tiền truyện liên tục rồi cuối chương mới thả yếu tố kinh dị. Đưa tín hiệu bất thường lên ngay **1/3 đầu chương**, rồi xé nhỏ tiền truyện đan xen qua va chạm hiện tại.
10. **Đồng nhất đạo cụ – tiêu đề – lời dẫn (*Chekhov Folklore Rule*):** Mọi đạo cụ, vật chứng hay vế câu vè/đồng dao đã đưa lên tiêu đề chương, bút phê mở đầu hoặc lời trích bắt buộc khớp nguyên văn và có vai trò thật trong diễn biến hoặc cách thoát thân — cấm đặt lên tiêu đề rồi để làm phông nền trang trí.
11. **Kỹ thuật Bẻ Khóa Dân Gian (*Folklore Subversion* — áp dụng khi dùng đồng dao, cổ tích, tục ngữ, nghi lễ) & Phép Thử Thay Thế (*Replacement Test*):** Cấm viết truyện ma tuyến tính bình thường rồi gắn bài đồng dao/cổ tích nguyên bản vào làm "nhạc nền" hay "khẩu lệnh kích hoạt" (*Prop-Based Ghost Story*). Trước khi lên dàn ý, bắt buộc vượt qua **Phép Thử Thay Thế**: *"Nếu xóa sạch bài đồng dao/tích gốc này, thay bằng một con ma vô danh hay trò tung đồng xu, cốt truyện có còn đứng nguyên không?"* — nếu **CÓ** thì chưa đạt chất dị bản, phải thiết kế lại theo 5 đòn khóa sau (và **cấm bê nguyên câu chế đã viral trên mạng xã hội làm punchline chính cho tác phẩm nguyên sang — *Anti-Viral-Copy***):
    - **Bóc nghĩa đen có sẵn:** Tìm chỗ vốn đã mập mờ/rợn trong chính lời gốc (*lạy ai, xin về đâu, ai dắt đi*) — cấm giữ nguyên luật trò chơi gốc 100% rồi chỉ dán thêm ma/ảo thuật lên trên.
    - **Cướp vần – giữ nhịp hoặc Cướp khung nghi lễ (*Acoustic / Ritual Cadence Hijacking*):** Khi chế dị bản thơ/vè/đồng dao/tục ngữ có vần, bắt buộc giữ đúng vần, thanh điệu và nhịp chữ gốc (vd vần đóng `-ập`, `-ơi`, `-ây`); tuyệt đối không phá vần hay viết câu hiền làm tụt lực giật. Với cổ tích văn xuôi hoặc nghi lễ không vần, giữ nguyên trình tự quen thuộc nhưng bẻ đúng 1 mắt xích khóa khiến toàn bộ nghi lễ đảo chiều.
    - **Lật ngược toàn bài (*Retroactive Re-framing*):** Chỉ sửa hoặc đổi điểm nhìn ở 1–2 chỗ khóa nhưng phải làm đổi nghĩa toàn bộ các câu/tình tiết phía trên khi đọc ngược lại — khiến độc giả đọc xong mỗi lần nghe lại bản gốc đều tự thấy lạnh gáy chứ không chỉ là sự cố cá biệt của một nhân vật quá khứ.
    - **Neo nỗi sợ vật lý/tuổi thơ & Chọn lọc 1–3 mỏ neo (*Selective Anchoring* — chống *Over-fitting*):** Neo vào hành động sinh tồn bản năng (*đóng cửa, tắt đèn, cúi rạp, đếm thiếu, bị bỏ lại*) thay vì khái niệm trừu tượng; chỉ chọn **1–3 chi tiết/vế khóa đắt nhất** trong bản gốc để biến thành luật thật hoặc dấu vết vật lý qua trải nghiệm nhân chứng (**cấm giảng giải kiểu bài "giải mã mạng"** và **cấm cố ép giải thích bằng sạch 100% các từ gieo vần vô nghĩa** gây mùi gượng ép cơ học; phần còn lại để làm nhịp âm thanh và *Negative Space*).
    - **Van chống lặp công thức & Phá khuôn 3 hồi (*Anti-Formula Valve & Anti-Goosebumps*):** Xoay vòng giữa hai lối — *(a) giữ nguyên lời gốc nhưng bẻ ngữ cảnh/nghĩa đen* và *(b) đổi đúng 1–2 chữ giữ vần để lật bài* — tránh hồ sơ nào cũng lặp một kiểu đổi câu kết; đồng thời tránh lặp khuôn *gặp ma → một kẻ ngông/tham nhảy vào chết mẫu → nhân vật chính sực nhớ 1 mẹo phá nhịp thoát chết*.

---

## 8. Đoạn văn mẫu khóa giọng (*Voice Sample*)

Mỗi bộ có **một** đoạn 150–300 chữ trong `story-bible.md` Mục 2, viết trước chương 1. Khi Skill gặp đoạn mẫu, nhịp câu và thói quen dùng từ trong đó được ưu tiên cao nhất.

Một đoạn mẫu tốt chứa đủ:

- [ ] **Không khí vật chất** của thế giới qua 2–3 giác quan (mùi, chất liệu, ánh sáng).
- [ ] **Một hành động nghề nghiệp** của Main cho thấy họ là ai mà không cần giới thiệu.
- [ ] **Một dấu hiệu thế giới quan** (thiết chế, tín ngưỡng, nỗi sợ chung) lồng tự nhiên.
- [ ] **Một câu ngắn tách dòng** cho thấy nhịp nhấn của giọng văn.
- [ ] **Một bí mật hoặc áp lực** cài nhẹ — đủ để người đọc muốn đọc câu tiếp.
- [ ] **Cách Main phản ứng với áp lực** bằng hành động tiết chế, không bằng cảm thán.
- [ ] Không có câu nào trong danh sách đen Mục 3.

Khung gợi ý *(chỉ là 1 trong 4 kiểu mở — khi viết chương thật cần xoay vòng mở bằng nghịch lý lạnh, giữa hành động hoặc thoại xung đột theo Skill §II.7 để tránh chậm nóng; đồng thời khóa 4 Núm Chỉnh Gu Giọng Văn *Style Dials* ngay dưới Voice Sample)*:

> [Câu mở — chọn 1 trong 4: (a) một nghịch lý lạnh định nghĩa ngay cá tính POV; (b) mở thẳng giữa hành động nghề nghiệp/rắc rối; (c) một câu thoại đâm thẳng xung đột; hoặc (d) thời tiết/ánh sáng + mùi đặc trưng nhưng ngay câu 2 có một chi tiết lệch quy luật.]
>
> [Tên Main] [hành động nghề nghiệp bằng tay, có dụng cụ cụ thể]. [Một câu dẫn cận POV có "thái độ" — nhận xét lạnh hoặc châm biếm khô về thiết chế/xung quanh.] [Âm thanh của thiết chế/tín ngưỡng hoặc ma sát vi mô với người đối diện.]
>
> [Câu ngắn tách dòng: thứ không ai để ý nhưng người đọc cần thấy (*Punchline / Uncanny 1mm*).]
>
> [Main kiểm tra một bí mật cá nhân hoặc mồi câu đang đếm ngược; dấu hiệu nó vừa dịch chuyển.]
>
> [Main không phản ứng bằng cảm thán rỗng. Họ làm một nước đi chủ động, chính xác, rồi đẩy nhịp sang bước kế tiếp.]
