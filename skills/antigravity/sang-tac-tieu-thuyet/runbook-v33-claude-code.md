# Runbook — Hybrid V3.4 trên Claude Code (Gemini Neon XHigh viết mù & vá · Pha B.2 Opus chuốt riêng thoại `“...”` + Gemini High Diff-Guard · Opus High chỉ soát Pha C)

> Dùng khi người dùng nói ngắn kiểu: **"V3.3 chương 14-16"**, **"V3.4 chương 14-16"**, **"chạy V3.3 cho chương 17, 18"** *(tự chọn nếu `novels/` chỉ có 1 bộ, hoặc kèm tên bộ / `--project <ten-bo>`)*.
> Đây là bản chuyển thể của `rewrite_chapter_workflow.py` (preset `combo1` + PA1 Dialogue Polish) để chạy trong Claude Code không có `run_workflow`. Mặc định **dry_run**: chỉ sinh bản nháp trong `chuong/_thu-nghiem/`.
> **Phân tách Văn Kể vs Lời Thoại:**
> - **Văn kể (narration):** Opus KHÔNG sửa file văn kể, chỉ đọc ở Pha C1 và trả danh sách lỗi; Gemini vá bằng giọng văn của chính nó ở Pha C2 để không trộn giọng kể.
> - **Lời thoại (`“...”` — Pha B.2):** chạy `tools/polish-dialogue-hybrid.py` ngay sau Pha B và trước B.5/C1. Script khóa cứng span bên trong ngoặc `“...”` (0% đụng 1 ký tự văn kể nào): **Claude Opus** (`--model opus --effort high`, 0 tool) chuốt khẩu ngữ thoại → **Gemini Neon High Diff-Guard** chỉ đọc bảng diff `old → claude` (`KEEP_CLAUDE | MERGE | KEEP_OLD` theo 3 lỗi cứng: mất dữ kiện/giác quan, lệch tính cách, sai xưng hô/POV) → Python áp ngược theo offset. *(Nếu người dùng dặn "tắt chuốt thoại" thì bỏ qua Pha B.2.)*
> **Mục tiêu viết lại:** bản cũ thường bị chê mùi AI vì áp quá nhiều luật. Vì vậy Gemini viết thoải mái, chỉ giữ cốt truyện và vài chi tiết đắt của bản gốc. Pha C chỉ bắt lỗi làm gãy truyện, cộng tối đa 3 chi tiết đắt bị rơi và mọi câu răn đời (bắt hết, gồm cả câu nói đúc dùng làm lý lẽ và câu người kể tóm hộ ý nghĩa cảnh; luật "Gồng triết lý" đã có ở [`cam-nang/02-ky-thuat-van-chuong.md`](../../../cam-nang/02-ky-thuat-van-chuong.md)). Pha C không chuốt câu chữ theo luật. Cảnh, chi tiết Gemini tự thêm ngoài gốc thì **đúng là giữ**, chỉ vá khi sai (xem [`cam-nang/04-quy-trinh-va-checklist.md`](../../../cam-nang/04-quy-trinh-va-checklist.md), Chế độ 2).
> **Opus và Gemini trao đổi trước khi vá:** Opus bắt lỗi thì Gemini được phản bác, nhưng phải kèm bằng chứng. Mục đã thống nhất thì Gemini vá ngay. Tranh luận tối đa 2 vòng; hết 2 vòng mà còn bất đồng thì KHÔNG vá, báo người dùng chốt (mục 4, C2).

**Tham số:** `CH` = danh sách chương liên tiếp tăng dần (khuyến nghị ≤ 3 chương/cụm). `PROJ` = `novels/<ten-bo>` *(tự phát hiện nếu `novels/` chỉ có 1 bộ)*. Nếu người dùng không nói rõ chương thì hỏi lại, không đoán.

## Đường dẫn (tính từ gốc repo)

- `WF` = `skills/antigravity/sang-tac-tieu-thuyet/rewrite_chapter_workflow.py`
- `AUDIT` = `tools/audit-novel-chapter.py`
- `POLISH` = `tools/polish-dialogue-hybrid.py`
- `CORE` = `skills/ban-loi-nong-o1.md`
- `TEST` = `PROJ/chuong/_thu-nghiem`
- `SCR` = thư mục scratchpad của phiên. Mọi script, prompt, log và state tạm đều ở đây, KHÔNG ghi vào thư mục bộ truyện.
- `AGY` = `~/.gemini/bin/agy.exe` (Windows: `%USERPROFILE%\.gemini\bin\agy.exe`; macOS/Linux: `~/.gemini/bin/agy`; trong Python: `Path.home() / ".gemini" / "bin" / "agy.exe"`). Thường không có trong PATH.
- Chạy Python bằng `py -3` (Windows) hoặc `python3` (macOS/Linux) và luôn đặt biến môi trường `PYTHONUTF8=1`.
- Mỗi chương ứng với file `chuong/qV-cNN.md`. Lấy ánh xạ số chương → file theo `ch_by_num`, lấy quyển `V` theo `audit_mod.detect_volume`, đúng như WF.

## Ràng buộc cứng

- Chỉ ghi vào `TEST/` và `SCR`. TUYỆT ĐỐI KHÔNG ghi hay sửa `PROJ/chuong/q*-c*.md`.
- KHÔNG sync. KHÔNG sửa `so-cai-nhat-quan.md`, `tien-do.json`.
- KHÔNG đọc toàn bộ `tien-do.json`, `so-cai-nhat-quan.md` hay `dan-khung-*.md`.
- Mù bản cũ ở Pha B:
  - Chương gốc chỉ được đọc trong script Python 0-token, không in toàn văn ra context.
  - Prompt gửi Gemini chỉ chứa đúng các trường mà mẫu `novelist_cli_prompt` cho phép.
- Mọi prompt (novelist / diff / fix) phải dựng NGUYÊN VĂN từ mẫu trong WF. Không diễn giải lại.
- Model: Pha B, Pha C2 và Fixer dùng `gemini-4-neon-xhigh`. Pha B.2 (PA1 chuốt thoại) dùng Opus `effort high` (qua `POLISH`, 0 tool) + `gemini-4-neon-high` Diff-Guard. Pha C1 (soát) dùng Opus **effort high** (không dùng xhigh), chỉ có quyền Read.
- Opus không bao giờ có quyền Edit/Write trong runbook này. Văn kể do Gemini viết 100%; ở Pha B.2, `POLISH` chỉ thay đúng nội dung trong ngoặc `“...”` sau khi qua Python TTS Guard và Gemini High Diff-Guard.

## 0) Preflight (0 token)

a) Chạy `AGY models` một lần. Xác nhận có cả `gemini-4-neon-xhigh` lẫn `gemini-4-neon-high`; thiếu thì DỪNG và báo.

b) Chạy `claude --version` và xác nhận có các cờ `--effort`, `--tools`, `--allowedTools`.

c) Với mỗi chương N trong CH: nếu đã có `TEST/test-qV-cNN-v3.md` thì ĐỔI TÊN (không copy) sang `TEST/_bak/test-qV-cNN-v3.<YYYYMMDD-HHMM>.md`.

d) Ghi SHA256 của các chương gốc từ `min(CH)-1` đến `max(CH)+1` vào `SCR/sha-before.json`.

## 1) Nạp đúng logic V3.3

- Không đọc trọn `WF`. Dùng `Grep` tìm theo tên hàm hoặc tên mẫu rồi chỉ đọc đúng các đoạn đó.
- Tạo `SCR/v33_lib.py`, chép NGUYÊN VĂN:
  - Các hàm: `_strip_code_fences`, `_extract_chapter_markdown`, `_load_audit_mod`, `_split_body_delta`, `_first_n_paragraphs`, `_last_n_paragraphs`, `_extract_pronoun_locks`, `_stylometric_snapshot`, `_audit_with_real_name`.
  - Cách dựng `ch_by_num` và cách cắt `core_rules_body` (Mục 1–3 của CORE).
  - Các mẫu `novelist_common`, `novelist_cli_prompt`, `audit_pre_block`, `diff_prompt`, `fix_prompt`.
- Không import thẳng `WF`, vì file đó chạy top-level trong `run_workflow`.
- Trạng thái từng chương lưu ở `SCR/state-cNN.json`.

## 2) Pha A (0 token)

- Dùng cache `TEST/_fact-sheets/fs-qV-cNN.md`.
- Mỗi file phải ≥ 900 byte. Thiếu hoặc nhỏ hơn thì DỪNG và báo, KHÔNG tự trích lại.
- Người dùng tự trích lại bằng `tools/extract-fact-sheets-cli.py` (6 mục, Mục 6 là CHI TIẾT ĐẮT).
- Fact sheet phải có Mục 6 "CHI TIẾT ĐẮT". Thiếu thì được tự bổ sung (không đụng Mục 1–5): `py -3 "tools/extract-fact-sheets-cli.py" --chapters <CH> --add-details --model opus --effort high`. Trước khi chạy, chép các file fs sang `SCR/fs-bak/`.

## 3) Pha B + B.5 — chạy TUẦN TỰ theo thứ tự CH

Với mỗi N, script Python tính đúng như `_process_one_chapter`:

- Từ chương gốc:
  - `old_title_line`.
  - `old_delta` (dùng `_split_body_delta`).
  - `old_stats` (dùng `_stylometric_snapshot`).
  - `target_range` theo `length` trong `novel-audit.config.json`, công thức ở khối `exemptFiles` / `lo` / `hi` của WF.
- In ra tiêu đề và `target_range` của từng chương để người dùng soát.
- `prev_ending`:
  - Dùng `_last_n_paragraphs(…, 5)` trên `TEST/test-qV-c(N-1)-v3.md`. Với chương sau trong cụm, đây là bản V3 vừa sinh ở vòng trước.
  - Không có file đó thì lùi về chương gốc.
  - Lưu `prev_source` và `prev_ending` vào state để Pha C dùng đúng bản này.
- Các khóa còn lại:
  - `pronoun_locks`: mục 5 của `story-bible.md`.
  - `lore_terms`: `loreLeaksByVolume[str(V)][:35]`.
  - `traits_summary`: các `immutableTraits` có `characterRegex` khớp với chương gốc.
  - `core_rules_body` và nội dung fact sheet.

Dựng `novelist_cli_prompt` NGUYÊN VĂN (giữ `{src_path}` như code), với `EXTRA_NOTES`:

```
- Siết `khẽ / gọn` <= 5 lần/chương (chặt hơn mức <= 6 nêu ở trên; không có mức tối thiểu, không cố chèn).
- `lập tức` <= 3 lần/chương.
- Cắt các chỉ định `trái/phải` giải phẫu thừa (giữ lại khi mang thông tin canon hoặc phương hướng).
- KHÔNG gọi bất kỳ công cụ nào (không đọc, ghi hay liệt kê file, không chạy lệnh). Chỉ dùng dữ liệu trong prompt này.
```

**Gemini tự ghi file:** khi agy in chương ra màn hình, bản viết dài hơn gốc 50–80%; để Gemini tự ghi file thì độ dài sát gốc. Vì vậy sửa prompt trên thêm 3 chỗ:

1. Thay dòng cuối của `EXTRA_NOTES` ("KHÔNG gọi bất kỳ công cụ nào…") bằng:
```
- Chỉ dùng DUY NHẤT công cụ ghi file để lưu chương. KHÔNG đọc, KHÔNG liệt kê file nào, KHÔNG chạy lệnh. Chỉ dùng dữ liệu trong prompt này.
```
2. Nối ngay sau `EXTRA_NOTES` 3 dòng giữ chương gọn (thay `{target_range}`):
```
- Độ dài bám sát `{target_range}`. Viết dài hơn khoảng này là lỗi, không phải điểm cộng.
- Chi tiết chọn lọc: đồ vật và thao tác thường (lục túi, băng bó, đi lại, dọn dẹp) gộp gọn trong 1–2 câu, KHÔNG kể lần lượt từng món, từng bước. Chỉ tả kỹ những chi tiết nằm ở Mục 3 và Mục 6 của Fact Sheet.
- Không chèn thứ ngoài lề: người, chuyện, kiến thức hay hình ảnh không phục vụ cảnh đang diễn thì bỏ. Được thêm thoại mới, miễn câu thoại đẩy cảnh đi tiếp hoặc lộ tính cách; thoại chỉ để nói cho có thì bỏ.
```
3. Cắt bỏ từ dòng `YÊU CẦU ĐẦU RA (BẮT BUỘC)` tới hết prompt, thay bằng (`{DEST}` = đường dẫn tuyệt đối `chuong-NN.md` trong thư mục tạm trống của lần gọi):
```
Lưu toàn văn (KHÔNG cần viết `---` + `## Continuity Delta` — hệ thống tự ghép ngay sau) vào:
`{DEST}` (`write_file`, `Overwrite=True`).
```

Ghi prompt ra `SCR/prompt-B-cNN.txt` và kiểm `len(prompt) < 30000`.

Gọi Gemini bằng Python `subprocess.run`, truyền danh sách đối số. KHÔNG qua shell, KHÔNG qua stdin (agy không đọc stdin):

```
[AGY, "--model", "gemini-4-neon-xhigh", "--disable-slash-commands", "--print-timeout", "900s",
 "--output-format", "stream-json", "-p", prompt]
```

- `cwd` là một `tempfile.TemporaryDirectory()` trống.
- `encoding="utf-8"`, `errors="replace"`, `timeout=960`.
- Lưu stdout thô vào `SCR/agy-cNN.jsonl`.

Kiểm tra đầu ra (parse từng dòng JSON):

- LOẠI nếu có event `step_update` mà `tool_name` không khớp `write|create|save` (không phân biệt hoa thường). Print mode của agy bật đủ công cụ, nên gọi công cụ đọc hay chạy lệnh là mất mù.
- LOẠI nếu không thấy file `{DEST}` sau khi agy chạy xong.
- Đọc file `{DEST}` rồi gọi `_extract_chapter_markdown(nội dung, old_title_line)`, chuẩn hóa `\r\n` về `\n`.
- Bắt buộc ≥ `max(1000, int(minWords*0.55))` chữ.
- Nếu dòng 1 khác `old_title_line` thì thay bằng `old_title_line` và ghi chú lại.
- Độ lệch `dev = chữ bản mới / chữ gốc − 1`. `|dev| ≤ 20%` thì nhận luôn. Lệch hơn thì viết lại 1 lần, rồi giữ bản có `|dev|` nhỏ hơn.
- Hỏng (bị loại hoặc quá ngắn) thì thử lại; hỏng 2 lần thì DỪNG, không chạy các chương sau, và báo lỗi.
- Đạt thì lưu thành `TEST/test-qV-cNN-v3.md`.

**Pha B.2 — PA1 Chuốt Thoại (Claude Opus + Gemini High Diff-Guard)**

Chạy ngay sau khi lưu `TEST/test-qV-cNN-v3.md` (trước khi ghép Delta/Pre-Audit và trước Pha C1 để Opus C1 tự đỡ luôn rủi ro chi tiết đắt/canon; bỏ qua chỉ khi người dùng yêu cầu rõ "tắt chuốt thoại"):

```
py -3 "tools/polish-dialogue-hybrid.py" --project "<PROJ>" --chapter "<TEST/test-qV-cNN-v3.md>" --claude-model opus --claude-effort high --gemini-model gemini-4-neon-high --backup-dir "<TEST/_bak>" --report-json "<SCR/thoai-cNN.json>"
```

- Lỗi (rc ≠ 0, rate-limit hoặc timeout): ghi vào `fallbackEvents` và giữ nguyên bản Pha B đi tiếp sang B.5, KHÔNG làm gãy cụm.
- Lưu thống kê `totalDialogues / opusEdited / applied / keptClaude / merged / keptOld` từ `SCR/thoai-cNN.json` vào state để báo cáo.

**Pha B.5 (0 token)**

- Nối nguyên văn `"\n\n" + old_delta + "\n"` vào cuối file.
- Chạy `_audit_with_real_name(dest, "qV-cNN.md", V)`.
- `pre_errs` = errors.
- `pre_act_warns` = các warning chứa `[g4` hoặc `[g8` (không phân biệt hoa thường), BỎ các cảnh báo G8 báo nhầm từ láy: warning `[G8` có đoạn trích khớp `'(\S+) \1'` (vd `'rành rành'`, `'rè rè'`). Dùng cùng bộ lọc này ở Pha D.
- Lưu cả hai vào state. Không in toàn văn chương ra context.

## 4) Pha C — Opus soát (C1), Opus và Gemini trao đổi rồi Gemini vá (C2)

Chạy gối đầu với Pha B: C1 của chương `N` bắt đầu ngay khi đã có bản V3 của `N+1` (chương cuối cụm: ngay sau B.5 của nó), tối đa 3 tiến trình Opus cùng lúc. C2 chỉ chạy sau khi người điều phối đã đọc xong `issues-cNN.txt` của các chương đó.

Trước khi chạy: chép `TEST/test-qV-cNN-v3.md` sang `TEST/_bak/test-qV-cNN-v3.truoc-C.<YYYYMMDD-HHMM>.md` để làm mốc diff.

### C1 — Opus chỉ soát (không sửa file)

Dựng `audit_pre_block` và `diff_prompt` NGUYÊN VĂN cho từng chương:

- `dest` = bản V3; `src` = chương gốc.
- `prev_ending` lấy từ state.
- `next_opening` = 5 đoạn đầu của chương GỐC `N+1`, đúng như code.
- Kèm `traits_summary`, `pronoun_locks`, `old_delta`.
- KHÔNG đưa fact sheet vào.

**Nạp cẩm nang trước khi soát:** các luật cách ly tri thức, ranh giới POV và khóa xưng hô nằm trong cẩm nang (truyện nhiều POV càng cần), nên phải đặt nguyên văn các file sau lên ĐẦU prompt C1, mỗi file mở bằng dòng `===== FILE: <đường dẫn> =====`:
- `cam-nang/README.md` và `cam-nang/01`–`04`. Bỏ `05` vì đó là kho tham chiếu ý tưởng, không phải luật.
- `skills/sang-tac-va-bien-tap-tieu-thuyet.md`, `CORE`, `SKILL.md` cùng thư mục runbook này.
- `PROJ/thiet-lap-co-ban.md` (cùng file vũ trụ quan dùng chung, nếu nhiều bộ chung một thế giới).
- `PROJ/story-bible.md`, chỉ phần trước `## 6.`. Mục 6–7 là bản đồ tài liệu và nhật ký liên thông, không phải luật.

Ngay sau phần cẩm nang là khối dưới (thay `{N}`; `{prev}` = đường dẫn tuyệt đối các chương `1…N-1`, cách nhau bằng dấu phẩy: chương thuộc cụm đang chạy (từ `min(CH)` trở đi) mà đã có bản V3 thì dùng `TEST/test-qV-cKK-v3.md`, còn lại dùng chương chính). Prompt có thể lên tới vài trăm nghìn ký tự, nên lệnh C1 dùng `--model "opus[1m]"`:

```
CÁCH DÙNG CẨM NANG KHI SOÁT CHƯƠNG {N} (ưu tiên đọc trước CHẾ ĐỘ CHỈ SOÁT bên dưới):
- Dùng cẩm nang để soát kỹ các luật không thuộc câu chữ: ranh giới tri thức POV của MỌI nhân vật (Main lẫn phụ), cách ly tri thức (nhân vật không biết điều người đọc vừa xem ở cảnh cắt sang nơi khác nếu chưa tự nhặt được dấu vết), 5 kênh xuất xứ tri thức kèm cái giá, tri thức Loại 2 bị lộ sớm, phân tầng tri thức theo vai trò, khóa xưng hô và đại từ, canon thế giới, cấm hạ trí và các thiết luật cốt lõi khác về cốt truyện, nhân vật.
- Luật câu chữ, văn phong, nhịp câu, mùi AI trong cẩm nang (danh từ trần, khẽ/gọn, trái/phải, flycam, độ dài câu…) CHỈ để tham khảo, KHÔNG báo lỗi. Bản mới được viết thoải mái; ngoại lệ duy nhất về câu chữ vẫn là câu răn đời theo CHẾ ĐỘ CHỈ SOÁT.
- Xét tri thức tại đúng thời điểm Chương {N}: nhân vật chỉ biết những gì đã xảy ra trước đó. Bạn được Read các chương trước (bản hiện tại) để kiểm một nhân vật đã biết điều gì chưa: {prev}. Gặp chi tiết nhân vật nói ra hay nghĩ tới mà không rõ nguồn, hãy tra các chương này trước khi kết luận.
- Vi phạm thiết luật cốt lõi không thuộc câu chữ thì ghi nhãn [thiết luật] trong CẦN VÁ, nói rõ luật nào, file nào.
```

Rồi nối thêm vào cuối `diff_prompt` khối sau (giữ nguyên chữ, thay `{dest_path}`):

```
---
CHẾ ĐỘ CHỈ SOÁT (ưu tiên hơn mọi chỉ dẫn "sửa / vá / Sửa xong báo" và hơn tiêu chí 1, 3, 4 ở trên):
- KHÔNG sửa bất kỳ file nào. Bạn chỉ có quyền đọc. Tác giả bản mới sẽ tự vá bằng giọng văn của họ theo danh sách của bạn.
- Bản mới được viết thoải mái, chỉ cần giữ cốt truyện. Khác bản gốc về câu chữ, nhịp câu, thứ tự miêu tả, hay thêm bớt vài chi tiết nhỏ là CHỦ Ý, không phải lỗi. Câu cụt, câu thiếu chủ ngữ, từ lặp, chọn từ: KHÔNG báo, trừ khi người đọc không biết ai đang làm gì.
- Bản mới được thả tự do nên có thể tự thêm cảnh, chi tiết, thoại hay mẩu quá khứ không có trong gốc. Phần tự thêm KHÔNG phải lỗi nếu đúng. Chỉ báo khi nó sai: mâu thuẫn canon hoặc chương trước, chương sau; nhân vật thấy hay biết điều không thể biết; lộ tri thức bị khóa; sai vật lý; sai mốc thời gian. Phần tự thêm đúng mà có hệ quả cho chương sau (người, vật, nợ, cái chết, quan hệ, địa danh) thì ghi vào THÔNG TIN để các chương sau giữ khớp.
- CHỈ đưa vào CẦN VÁ ba loại:
  (a) Lỗi làm gãy truyện theo tiêu chí 2 ở trên: canon, số đếm và vật phẩm, ranh giới tri thức POV, đại từ sai tuổi, phần tự thêm sai (như trên), vật lý và trình tự hành động, mốc thời gian, nối chương, chi tiết gốc cài sẵn cho chương sau (phục bút) bị rơi, từ khoa học hiện đại lạc thời.
  (b) CHI TIẾT ĐẮT của bản gốc bị rơi, TỐI ĐA 3 mục/chương: câu thoại hay câu chửi có khẩu khí riêng; cử chỉ hoặc thói quen "bụi đời" làm lộ tính cách; hình ảnh cụ thể, lạ, chỉ truyện này mới có. Chỉ báo khi cảnh tương ứng trong bản mới không có chi tiết nào cùng sức nặng. KHÔNG tính: trang phục, vị trí đồ vật, mô tả thường, chi tiết chỉ để trang trí.
  (c) CÂU RĂN ĐỜI trong bản mới, báo HẾT, không giới hạn số mục. Là câu kể (không nằm trong thoại) thuộc một trong hai dạng:
    1. Câu nói đúc: cả câu phát biểu một quy luật chung, giọng châm ngôn hoặc ví von thành lẽ đời (chủ ngữ chung chung như ở chốn này, người ta, kẻ nào, đời; hoặc dạng điều kiện kiểu "đã … thì không … nào …"), tách khỏi cảnh vẫn đứng được như một câu nói đúc. Báo CẢ KHI câu đó là ý nghĩ của nhân vật hay được dùng làm lý lẽ cho bước tiếp theo.
    2. Câu tóm hộ ý nghĩa: người kể nói thẳng ra ý nghĩa của điều cảnh vừa diễn, thay vì để người đọc tự thấy, dù câu gắn với nhân vật cụ thể.
    Ví dụ phải báo: “Có những món nợ, trả bằng bạc không bao giờ đủ.” (dạng 1); “Bữa cơm ấy là lời xin lỗi mà cả nhà không ai chịu nói ra.” (dạng 2).
    KHÔNG báo: câu thoại; câu có vế khái quát nhưng ngay trong câu đã neo vào một người có tên hoặc việc nhân vật POV đang làm lúc ấy (kiểu “Với cái tính hay quên của thằng Bảy, đưa chìa khóa cho nó giữ thì thà ném xuống giếng.”); kiến thức kỹ thuật hay luật lệ của thế giới truyện nêu như thông tin trần (cách nấu, giá cả, quy tắc), không ví von, không giọng răn; câu kể sự việc, câu tả, câu hành động. Nghi ngờ thì ghi vào THÔNG TIN, không đưa vào CẦN VÁ.
- Lỗi 14 cổng (khối audit ở trên nếu có) để Pha D xử lý, KHÔNG đưa vào CẦN VÁ.
- Trả về đúng khung sau, không thêm gì khác:
CẦN VÁ
1. [canon | POV | thiết luật | tự thêm sai | vật lý/trình tự | mốc thời gian | nối chương | phục bút | lạc thời | chi tiết đắt] Vị trí: “<trích NGUYÊN VĂN ≤ 15 chữ trong bản mới>”. Lỗi: <sai gì>. Đúng theo gốc: <sự kiện / chi tiết đúng>.
2. [răn đời] Vị trí: “<trích NGUYÊN VĂN cả câu đó>”.
3. …
THÔNG TIN (không vá)
- Bản mới tự thêm: <nhân vật, vật, sự việc chưa có trong gốc; ghi "không có" nếu không có>
- <điểm khác gốc nhưng hợp lý, chi tiết nhỏ bị rơi nhưng không đắt, điểm cần tác giả để mắt>
- KHÔNG viết sẵn câu văn thay thế. Ngoại lệ: mục [chi tiết đắt] là câu thoại thì trích nguyên câu thoại của bản gốc.
```

Nếu chương `N+1` cũng nằm trong cụm, nối thêm khối dưới (lấy `_first_n_paragraphs(…, 5)` trên `TEST/test-qV-c(N+1)-v3.md`). Không có khối này thì Opus sẽ khớp cuối chương theo đầu chương gốc, làm lệch nhịp với bản V3 của chương sau:

```
5 ĐOẠN ĐẦU CHƯƠNG {N+1} BẢN MỚI (bản sẽ đứng liền sau chương này):
{next_opening_v3}
Khi xét mối nối sang Ch. {N+1}, khớp theo 5 đoạn bản mới này; 5 đoạn đầu bản gốc ở trên chỉ dùng để đối chiếu sự kiện và tên riêng. Cấm để cuối chương này diễn trước hành động mà đầu Ch. {N+1} bản mới đã diễn.
```

Lệnh (chỉ quyền Read):

```
claude -p --tools Read --allowedTools Read --permission-mode dontAsk
       --no-session-persistence --output-format text --model "opus[1m]" --effort high
```

- `cwd=PROJ`, prompt qua stdin, `timeout=1800`.
- Mỗi chương một tiến trình, chạy bằng `ThreadPoolExecutor` (tối đa 3 tiến trình).
- Guard: sao lưu bytes của `dest` và `src` trước khi gọi. Sau khi gọi, file nào bị đổi thì ghi trả bản sao lưu và log `[GUARD]`.
- Lưu stdout vào `SCR/issues-cNN.txt`. Thiếu dòng `CẦN VÁ`, hoặc rc ≠ 0, thì gọi lại 1 lần. Vẫn hỏng thì giữ bản Pha B, ghi vào `fallbackEvents`, rồi đi tiếp Pha D.
- Mục `CẦN VÁ` rỗng thì bỏ qua C2.
- Người điều phối (phiên Claude Code) đọc `issues-cNN.txt` trước khi chạy C2. Mục nào sai do Opus xét mối nối theo bản gốc thì thêm dòng `GHI CHÚ ĐIỀU PHỐI` ghi rõ bỏ hoặc sửa mục đó. Không tự viết câu văn thay.

### C2 — Opus và Gemini trao đổi, thống nhất thì Gemini vá (tối đa 2 vòng)

Chỉ chạy cho chương có mục `CẦN VÁ` (sau khi đã nối `GHI CHÚ ĐIỀU PHỐI`). Xét riêng từng mục; mục đã thống nhất thì vá ngay, không chờ các mục còn tranh luận.

**Vòng 1**

1. Gọi Gemini bằng mẫu C2 bên dưới, chèn khối `QUYỀN PHẢN BÁC` ngay trước dòng `ĐỊNH DẠNG ĐẦU RA (BẮT BUỘC)` và đổi dòng JSON mẫu thành:
   `{"patches":[{"loi":"<số mục>","old":"…","new":"…"}],"phan_bac":[{"muc":"<số mục>","ly_do":"<vì sao không vá>","bang_chung":"<trích NGUYÊN VĂN từ bản nháp, hoặc chương và sự kiện cụ thể làm căn cứ>"}]}`
2. Áp `patches` như mục "Áp patch" bên dưới. Mục không nằm trong `patches` lẫn `phan_bac`, hoặc phản bác có `bang_chung` rỗng, thì coi là đồng ý: gom vào lượt vá bổ sung (mẫu C2 gốc, chỉ gửi các mục đó kèm thân bài hiện tại).
3. Còn mục phản bác hợp lệ thì Opus xét bằng mẫu `XÉT PHẢN BÁC`: dùng đúng lệnh và guard của C1, prompt = phần cẩm nang + khối `CÁCH DÙNG CẨM NANG` y như C1 (giữ nguyên phần đầu để dùng lại cache) + mẫu `XÉT PHẢN BÁC`. Lưu stdout vào `SCR/xet-cNN-v1.txt`. Mục RÚT thì bỏ, không vá. Mục GIỮ thì sang vòng 2.
3b. **KIỂM BẢN VÁ** (bắt buộc khi vòng 1 có patch được áp, kể cả lượt vá bổ sung; chạy song song với bước 3 được): Gemini nhận vá chưa chắc đã vá trúng, và bản vá có thể tự gây lỗi. Opus kiểm bằng mẫu `KIỂM BẢN VÁ` bên dưới, cùng lệnh, guard và phần đầu prompt như bước 3. `{items}` = các mục CẦN VÁ Gemini đã vá; `{patches}` = các patch đã áp, mỗi patch ghi `[Mục <số>]`, `old`, `new`. Lưu stdout vào `SCR/kiem-cNN.txt`; thiếu dòng `KIỂM BẢN VÁ` thì gọi lại 1 lần, vẫn hỏng thì ghi `fallbackEvents` và coi như ĐẠT. Mục ĐẠT thì xong. Mục CHƯA ĐẠT và mỗi lỗi ở `LỖI MỚI DO BẢN VÁ` (đánh số M1, M2…) sang vòng 2.

**Vòng 2** (các mục Opus GIỮ ở bước 3, CHƯA ĐẠT hoặc lỗi mới M# ở bước 3b)

4. Gọi Gemini lần nữa, cùng mẫu như bước 1, `{body}` = thân bài hiện tại (đã áp các bản vá vòng 1). `{issues}` = dòng mở đầu dưới đây, rồi với mỗi mục: lỗi gốc Opus báo, kèm phản bác vòng 1 của Gemini và lý do Opus giữ (mục GIỮ), hoặc dòng `Kiểm lại sau lượt vá: CHƯA ĐẠT. <lý do Opus>` (mục CHƯA ĐẠT), hoặc `[lỗi mới do bản vá] <vị trí, lỗi, cách vá>` (mục M#).
   `VÒNG 2 — biên tập viên đã xem phản bác của bạn và vẫn giữ các mục dưới đây. Vá, hoặc phản bác lần cuối với bằng chứng MỚI, không lặp lại lý lẽ cũ.`
5. Còn phản bác thì Opus xét lần cuối (`SCR/xet-cNN-v2.txt`). RÚT thì bỏ. GIỮ thì mục đó **CÒN BẤT ĐỒNG**: KHÔNG vá, ghi vào `SCR/bat-dong-cNN.json` (số mục, lời Opus, lời Gemini qua 2 vòng) để báo người dùng chốt.

Lưu ý:

- Lượt Opus xét hỏng (rc ≠ 0 hoặc thiếu dòng `XÉT PHẢN BÁC`) thì gọi lại 1 lần. Vẫn hỏng thì chuyển các mục đang tranh luận sang CÒN BẤT ĐỒNG, không vá.
- Người điều phối không phân xử thay Opus hay Gemini. Chỉ được thêm `GHI CHÚ ĐIỀU PHỐI` trước vòng 1, như C1.
- Fixer ở Pha D, vá mối nối và lượt vá bổ sung dùng mẫu C2 gốc, không có bước trao đổi.

```
QUYỀN PHẢN BÁC (mỗi mục trong DANH SÁCH LỖI chỉ chọn MỘT: vá, hoặc phản bác):
- Bạn được phản bác mục bạn cho là biên tập viên sai: bản nháp không sai canon, không sai chương trước hay chương sau, hoặc chi tiết đó đã có ở chỗ khác. Phản bác phải kèm bằng chứng: trích NGUYÊN VĂN câu trong bản nháp, hoặc nêu đúng chương và sự kiện làm căn cứ. Không có bằng chứng thì vá.
- Bạn không xem được bản gốc, nên không cãi về nội dung bản gốc. Với mục [chi tiết đắt], [phục bút] hay phần "Đúng theo gốc", chỉ được phản bác khi chi tiết đó đã có trong bản nháp (trích câu đó) hoặc chèn vào sẽ mâu thuẫn với một đoạn khác của bản nháp (trích đoạn đó).
- Không phản bác chỉ vì thích câu văn của mình hơn. Đây là vòng bắt lỗi gãy truyện, không phải bàn văn phong.
- Trường `loi` của mỗi patch ghi đúng số mục đang vá (vd "3").
```

Mẫu Opus xét (thay `{N}`, `{k}` = 1 hoặc 2, `{dest_path}`, `{src_path}`; `{disputes}` = mỗi mục gồm lỗi Opus đã báo, phản bác và bằng chứng của Gemini, ở vòng 2 thêm lý do Opus giữ lần trước và phản bác lần cuối):

```
XÉT PHẢN BÁC — CHƯƠNG {N} (vòng {k}/2)
Bạn đã soát bản mới `{dest_path}` (đối chiếu bản gốc `{src_path}`) và gửi danh sách CẦN VÁ. Tác giả bản mới đã vá các mục khác và phản bác các mục dưới đây. File bản mới đã được cập nhật theo các bản vá đó.
- Đọc lại bản mới và các chương, file cần thiết để kiểm bằng chứng của tác giả. Bạn chỉ có quyền đọc, KHÔNG sửa file.
- Với mỗi mục, chọn MỘT:
  RÚT: tác giả đúng, hoặc lỗi không đủ nặng để làm gãy truyện.
  GIỮ: lỗi vẫn còn. Nêu căn cứ cụ thể (file, chương, trích nguyên văn ≤ 30 chữ) mà tác giả chưa trả lời được. Một phần phản bác đúng thì được thu hẹp yêu cầu.
- Giữ đúng tiêu chí đã dùng khi soát: chỉ lỗi làm gãy truyện, chi tiết đắt bị rơi và câu răn đời. Không giữ mục chỉ vì bản mới khác bản gốc về câu chữ.
- Trả về đúng khung sau, không thêm gì khác:
XÉT PHẢN BÁC
1. Mục <số>: RÚT | GIỮ. Lý do: <…>

CÁC MỤC PHẢN BÁC:
{disputes}
```

Mẫu `KIỂM BẢN VÁ` (thay `{N}`, `{dest_path}`, `{src_path}`, `{items}`, `{patches}`):

```
KIỂM BẢN VÁ — CHƯƠNG {N}
Bạn đã soát bản mới `{dest_path}` (đối chiếu bản gốc `{src_path}`) và gửi danh sách CẦN VÁ. Tác giả bản mới đã vá các mục dưới đây. File bản mới đã được cập nhật theo các bản vá (old → new) liệt kê ở cuối.
- Đọc lại bản mới, và các chương, file cần thiết, để kiểm từng mục đã vá TRÚNG chưa. Bạn chỉ có quyền đọc, KHÔNG sửa file.
- Với mỗi mục, chọn MỘT:
  ĐẠT: lỗi đã hết (chi tiết đắt, phục bút đã có mặt đúng cảnh; câu răn đời đã bỏ hoặc thay đúng yêu cầu).
  CHƯA ĐẠT: lỗi vẫn còn, vá lệch chỗ, hoặc vá nửa chừng. Nêu căn cứ cụ thể (trích nguyên văn ≤ 30 chữ trong bản mới) và nói rõ còn thiếu gì.
- Chỉ báo LỖI MỚI khi chính một bản vá gây gãy truyện: sai canon, sai chương trước hay chương sau, mâu thuẫn với đoạn khác trong chương, nhầm POV, hoặc là câu răn đời mới. Không xét lại văn phong, không báo lỗi nằm ngoài các đoạn đã vá.
- Giữ đúng tiêu chí đã dùng khi soát: chỉ lỗi làm gãy truyện, chi tiết đắt bị rơi và câu răn đời. Không giữ mục chỉ vì bản vá khác câu chữ bản gốc.
- Trả về đúng khung sau, không thêm gì khác:
KIỂM BẢN VÁ
1. Mục <số>: ĐẠT | CHƯA ĐẠT. Lý do: <…>
LỖI MỚI DO BẢN VÁ
1. Vị trí: “<trích nguyên văn>”. Lỗi: <…>. Cách vá: <…>
(ghi "Không có" nếu không có lỗi mới)

DANH SÁCH CẦN VÁ ĐÃ GỬI:
{items}

CÁC BẢN VÁ ĐÃ ÁP:
{patches}
```

**Mẫu C2 (Gemini vá).** Dựng prompt từ mẫu dưới (`{title}` = `old_title_line`, `{novel}` = `cfg["novelTitle"]`, `{issues}` = nội dung `issues-cNN.txt`, `{body}` = thân bản V3 đã bỏ Delta). Kiểm `len(prompt) < 30000`. Gọi đúng lệnh agy ở mục 3 (thư mục tạm trống; loại nếu có `tool_name` hoặc status khác `SUCCESS`; hỏng thì thử lại 1 lần).

```
Bạn là tác giả đã viết bản nháp chương `{title}` của bộ 《{novel}》 (toàn văn ở cuối prompt). Một biên tập viên đã đối chiếu bản nháp với bản chương gốc và gửi danh sách lỗi bên dưới. Bạn không cần và không được tìm đọc bản gốc.

NHIỆM VỤ: Vá phẫu thuật đúng các lỗi trong DANH SÁCH LỖI bằng chính giọng văn, nhịp câu và cách thoại của bản nháp.

LUẬT:
- Chỉ sửa đúng chỗ cần cho từng lỗi. KHÔNG viết lại đoạn không liên quan, KHÔNG đổi tiêu đề, KHÔNG thêm cảnh mới ngoài phạm vi lỗi.
- Mục nào biên tập viên ghi là "đã soát, không cần sửa" hoặc "cần để mắt" chỉ là thông tin: KHÔNG sửa.
- Biên tập viên mô tả cách vá bằng lời của họ. Bạn diễn đạt lại bằng giọng văn của bản nháp, không chép nguyên câu mô tả.
- Mục [chi tiết đắt]: đưa chi tiết vào đúng cảnh, kể bằng giọng của bản nháp. Câu thoại nào biên tập viên trích nguyên văn thì giữ nguyên lời thoại đó.
- Mục [răn đời]: bỏ hẳn câu đó, hoặc thay bằng một ý nghĩ cụ thể của nhân vật POV về người, vật, việc trước mắt, hay bằng một hành động. Câu mới không dài hơn câu cũ và không được là một câu đúc kết khác. Câu đó là lý lẽ dẫn tới bước tiếp theo thì thay bằng ý nghĩ gọi đích danh người, vật đang nói tới, đừng bỏ trống làm gãy mạch.
- Giữ vệ sinh văn bản: không dùng `—`, `*`, `>`, `...` (dùng `…`); `khẽ / gọn` cả chương <= 5 lần; `lập tức` <= 3 lần; không từ khoa học hiện đại lạc thời; không thêm `trái/phải` thừa.
- KHÔNG gọi bất kỳ công cụ nào (không đọc, ghi hay liệt kê file, không chạy lệnh). Chỉ dùng dữ liệu trong prompt này.

ĐỊNH DẠNG ĐẦU RA (BẮT BUỘC): chỉ trả về MỘT khối JSON, không lời dẫn, không bọc code fence:
{"patches":[{"loi":"<mục lỗi>","old":"<trích NGUYÊN VĂN từ bản nháp>","new":"<đoạn thay thế>"}]}
- `old` phải chép y hệt từng ký tự từ bản nháp (kể cả dấu câu, ngoặc kép “ ”), liền mạch, đủ dài để chỉ xuất hiện 1 lần (thường 1–3 câu), không vượt qua dòng trống giữa hai đoạn văn.
- Muốn chèn chi tiết mới: lấy một câu sẵn có làm `old`, viết `new` = câu đó + phần chèn.
- Các `old` không được chồng lấn nhau. Tối đa 25 patch.

DANH SÁCH LỖI TỪ BIÊN TẬP VIÊN:
{issues}

TOÀN VĂN BẢN NHÁP:
{body}
```

Áp patch bằng script (0 token):

- Bỏ code fence nếu có, cắt từ `{` đầu tới `}` cuối rồi `json.loads`. Lượt có quyền phản bác thì đọc thêm `phan_bac`; lưu cả hai vào `SCR/patches-cNN-vK.json` (K = vòng).
- Áp lần lượt trên thân bài. Chỉ áp khi `old` xuất hiện đúng 1 lần và `old != new`. Patch không khớp thì bỏ, ghi lý do vào `SCR/patches-cNN.json`.
- Guard: dòng tiêu đề `old_title_line` phải nằm trong 300 ký tự đầu, số chữ ≥ `max(800, 50% trước khi vá)`. Hỏng thì khôi phục `dest`.
- Ghi lại `thân + "\n\n" + old_delta + "\n"`.
- Xuống dòng: đọc thân bài bằng `read_text` (Python tự chuẩn hóa về `\n`), ghi bằng `write_text(..., newline=...)` theo đúng kiểu của file trước khi vá (CRLF thì `"\r\n"`). Cấm decode bytes rồi `write_text`: trên Windows mọi dòng sẽ thành `\r\r\n`. Sau khi ghi, kiểm `b"\r\r"` không có trong file.
- Có patch bị bỏ mà ứng với một mục `CẦN VÁ` thì gọi Gemini thêm 1 lượt, chỉ gửi các mục đó kèm thân bài hiện tại.

## 5) Pha D (0 token, trừ khi cần Fixer)

a) Kiểm khối Delta: tách bằng `_split_body_delta`. Thiếu, hoặc `.strip()` khác `old_delta`, thì thay bằng `old_delta` nguyên văn và ghi chú.

b) Chạy đúng vòng lặp của code:

- Audit trên tên thật.
- Còn lỗi đỏ hoặc G4/G8 thì chạy 1 vòng Fixer do **Gemini** vá: dùng mẫu C2, `{issues}` = hai dòng `Errors: …` và `G4/G8: …` y như `fix_prompt`. Áp patch cùng cách và cùng guard. Fixer không có bước trao đổi. G8 báo nhầm từ láy đã lọc như ở B.5 thì không tính.
- Audit lại lần cuối. Tối đa 1 Fixer.
- G1 (độ dài) chỉ là cảnh báo, KHÔNG kích hoạt Fixer.

c) Soát các mối nối. Chỉ đọc 5 đoạn cuối và 5 đoạn đầu, không đọc full.

- Các mối: `(min-1)` (bản V3 nếu có) → `min` → … → `max` → `(max+1)` (bản gốc).
- Chỉ vá khi có hành động lặp hoặc mâu thuẫn vật lý/vị trí rõ ràng do Pha C chạy song song. Vá bằng 1 lượt Gemini theo mẫu C2, `{issues}` mô tả đúng chỗ lệch. Không tự Edit.
- Vá xong thì audit lại chương đó.

d) So SHA256 với `sha-before.json`. Phải trùng 100%; lệch thì báo ĐỎ ngay.

e) Không sync (`tools/sync-novel-chapter.py` chỉ chạy sau khi người dùng duyệt bản nháp và tự đưa vào chương chính).

## 6) Báo cáo

Một bảng, mỗi chương một dòng, gồm các cột:

- Chữ gốc → V3, so với `target_range`.
- Lỗi đỏ (B.5 → cuối).
- G4/G8 (B.5 → cuối).
- Cảnh báo khác.
- `khẽ/gọn`, `lập tức` (đếm riêng bằng regex), `trái/phải`, la bàn, em-dash, ghi dạng gốc → V3.
- Backend đã dùng ở B / B.2 / C1 / C2 / D.
- Pha B.2 Chuốt Thoại (PA1): số thoại sửa / tổng thoại (`Giữ Opus` / `Lai MERGE` / `Giữ gốc`).
- Số mục `CẦN VÁ` của Opus, tách (a) gãy truyện / (b) chi tiết đắt / (c) răn đời; số patch Gemini áp được / bị bỏ.
- Trao đổi C2: số mục Gemini phản bác / Opus rút / còn bất đồng, số vòng đã chạy.
- KIỂM BẢN VÁ: số mục ĐẠT / CHƯA ĐẠT, số lỗi mới do bản vá.
- Số vòng Fixer.

**CẦN BẠN CHỐT** (đặt ngay dưới bảng, bỏ qua nếu không có): mỗi mục còn bất đồng sau 2 vòng ghi chương, số mục, đoạn trích liên quan, ý Opus, ý Gemini, kèm 2 lựa chọn "vá theo Opus" / "giữ như Gemini". Các mục này chưa được vá.

Bên dưới đó, với mỗi chương: tóm tắt các lỗi Opus bắt, các mục Opus rút sau phản bác (kèm lý do ngắn), dòng "Bản mới tự thêm" (để tra khi viết các chương sau), mục nào Gemini chưa vá (patch bị bỏ hoặc vá chưa trúng), các ghi chú điều phối, các lần sửa tiêu đề hoặc Delta, các fallback event, và mối nối đã soát.

Cuối cùng liệt kê:

- Các file V3.
- Các file backup trong `TEST/_bak/`.
- Các file `SCR/agy-cNN.jsonl`, `SCR/thoai-cNN.json`, `SCR/issues-cNN.txt`, `SCR/patches-cNN*.json`, `SCR/xet-cNN-v*.txt`, `SCR/kiem-cNN.txt`, `SCR/bat-dong-cNN.json`.
- Kết quả kiểm SHA256.
