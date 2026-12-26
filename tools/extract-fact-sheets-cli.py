#!/usr/bin/env python3
r"""Batch Blind Fact Sheet Extractor (Pha A V3.3) chạy song song qua Claude Code CLI (`claude -p`).

Trích xuất hàng loạt Blind Fact Sheet (<= 1.500 chữ, 6 mục chuẩn V3.3, Mục 6 = CHI TIẾT ĐẮT)
cho nhiều chương và lưu vào `<bo>/chuong/_thu-nghiem/_fact-sheets/fs-qX-cNN.md`.
Khi chạy `rewrite_chapter_workflow.py` sau đó, workflow tự đọc cache (`use_cached_fact_sheet=True`)
và bỏ qua hoàn toàn Pha A (`0` token).

Tính năng an toàn:
  - 0 tràn context: mỗi chương chạy 1 tiến trình `claude -p` tươi mới trong thư mục tạm trống,
    khóa sạch mọi tool (`--disallowedTools ... --permission-mode dontAsk --no-session-persistence`),
    bơm toàn văn chương gốc + 5 đoạn N-1/N+1 qua `stdin` (né giới hạn độ dài lệnh Windows).
  - Tự động Skip & Resume: chương đã có `fs-*.md` hợp lệ (`>= 900` bytes) sẽ tự bỏ qua.
  - Ghi nguyên tử (`.tmp` → replace), giữ nguyên kiểu xuống dòng (CRLF/LF) của file cũ.
  - Nhiều tài khoản Claude Code (`--config-dirs` / `--profiles`): acc hiện tại đụng giới hạn
    5 giờ / rate-limit thì tự xoay sang acc tiếp theo; hết sạch acc thì dừng gọn để resume sau.
  - `--add-details`: chỉ bổ sung Mục 6 CHI TIẾT ĐẮT vào fact sheet cũ (5 mục) đã có sẵn,
    giữ nguyên Mục 1–5.

Ví dụ:
  py -3 tools/extract-fact-sheets-cli.py --project novels/01-ten-bo --start 1 --end 50 --status
  py -3 tools/extract-fact-sheets-cli.py --project novels/01-ten-bo --start 1 --end 50 --workers 4 --model opus --effort xhigh
  py -3 tools/extract-fact-sheets-cli.py --project novels/01-ten-bo --start 1 --end 50 --effort xhigh --config-dirs "$env:USERPROFILE\.claude-acc2,$env:USERPROFILE\.claude"
  py -3 tools/extract-fact-sheets-cli.py --project novels/01-ten-bo --start 1 --end 50 --workers 4 --add-details
  py -3 tools/extract-fact-sheets-cli.py --project novels/01-ten-bo --start 1 --end 50 --workers 4 --claude-bin claude2
"""
from __future__ import annotations

import argparse
import concurrent.futures
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
WS_ROOT = SCRIPT_DIR.parent
AUDIT_PY = SCRIPT_DIR / "audit-novel-chapter.py"
NOVELS_ROOT = WS_ROOT / "novels"

_RATE_LIMIT_PAT = re.compile(
    r"rate[\s_-]?limit|usage[\s_-]?limit|limit[\s_-]?reached|hit your limit|too many requests|\b429\b|overloaded|quota",
    re.I,
)

# Mục 6: chất liệu làm chương giống người viết. Mục 1–5 chỉ giữ khung cốt truyện và canon nên các chi tiết này hay bị rơi.
DETAILS_HEADING = "6. **CHI TIẾT ĐẮT (chất liệu của người viết: giữ trong đúng cảnh, kể bằng giọng của bạn, câu thoại có thể giữ nguyên lời):**"
DETAILS_SPEC = f"""Chi tiết đắt là chỗ làm chương này giống người thật viết:
- câu thoại hoặc câu chửi có khẩu khí riêng của nhân vật (đúng nghề, tuổi, tầng lớp);
- cử chỉ, thói quen hoặc phản xạ "bụi đời" làm lộ tính cách mà không cần giải thích;
- hình ảnh cụ thể, lạ, chỉ truyện này mới có.
KHÔNG chọn: trang phục, vị trí đồ vật, mô tả không khí chung chung, ẩn dụ văn hoa, câu triết lý, chi tiết chỉ để trang trí, dữ kiện canon đã ghi ở Mục 1–5.
Định dạng: dòng đầu đúng là `{DETAILS_HEADING}`, rồi TỐI ĐA 5 gạch đầu dòng, mỗi dòng: `- [<cảnh>] <ai> · <ghi chú ≤ 25 chữ>` và nếu là thoại thì thêm `· Thoại gốc: “<nguyên văn ≤ 25 chữ>”`.
- Thoại: trích nguyên văn. Cử chỉ và hình ảnh: ghi chú ngắn bằng lời của bạn, KHÔNG chép câu tường thuật của bản gốc.
- Chương không có chi tiết nào đạt chuẩn thì chỉ ghi `- (không có)`. Không cố chọn cho đủ số."""


def _resolve_project(proj_arg: str) -> Path:
    if proj_arg.strip():
        cand = Path(proj_arg)
        if cand.is_absolute() and cand.is_dir():
            return cand.resolve()
        if (WS_ROOT / proj_arg).is_dir():
            return (WS_ROOT / proj_arg).resolve()
        if (NOVELS_ROOT / proj_arg).is_dir():
            return (NOVELS_ROOT / proj_arg).resolve()
        raise FileNotFoundError(f"Không tìm thấy thư mục bộ truyện '{proj_arg}'.")
    found = [
        p.resolve()
        for p in sorted(NOVELS_ROOT.iterdir())
        if p.is_dir() and not p.name.startswith(".") and ((p / "novel-audit.config.json").exists() or (p / "chuong").is_dir())
    ] if NOVELS_ROOT.is_dir() else []
    if len(found) == 1:
        return found[0]
    raise ValueError("Hãy truyền rõ `--project` khi có 0 hoặc >= 2 bộ truyện trong `novels/`.")


def _load_audit_mod():
    spec = importlib.util.spec_from_file_location("audit_mod_fs_cli_pub", str(AUDIT_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _resolve_cli_bin(name: str) -> str | None:
    if Path(name).is_file():
        return str(Path(name).resolve())
    found = shutil.which(name)
    if found:
        return found
    home = Path.home()
    appdata = Path(os.environ.get("APPDATA", ""))
    localapp = Path(os.environ.get("LOCALAPPDATA", ""))
    for cand in (
        appdata / "npm" / f"{name}.cmd",
        appdata / "npm" / name,
        home / ".local" / "bin" / f"{name}.exe",
        home / ".local" / "bin" / name,
        home / f".{name}" / "local" / f"{name}.exe",
        localapp / "Microsoft" / "WinGet" / "Links" / f"{name}.exe",
    ):
        if cand and cand.is_file():
            return str(cand)
    return None


def _split_body_delta(raw: str) -> tuple[str, str]:
    m = re.search(r"(?m)^---\s*\r?\n+(?=##\s*Continuity\s+Delta)", raw)
    if not m:
        return raw.rstrip(), ""
    return raw[: m.start()].rstrip(), raw[m.start() :].strip()


def _first_n_paragraphs(raw: str, n: int = 5) -> str:
    body, _ = _split_body_delta(raw)
    body = re.sub(r"(?m)^#.*$", "", body).strip()
    paras = [p.strip() for p in re.split(r"\r?\n\s*\r?\n", body) if p.strip()]
    return "\n\n".join(paras[:n])


def _last_n_paragraphs(raw: str, n: int = 5) -> str:
    body, _ = _split_body_delta(raw)
    body = re.sub(r"(?m)^#.*$", "", body).strip()
    paras = [p.strip() for p in re.split(r"\r?\n\s*\r?\n", body) if p.strip()]
    return "\n\n".join(paras[-n:])


def _strip_code_fences(text: str) -> str:
    s = text.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\r?\n(.*?)\r?\n```\s*$", s, flags=re.S)
    return m.group(1).strip() if m else s


def _is_valid_fact_sheet(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        txt = path.read_text(encoding="utf-8")
    except Exception:
        return False
    if len(txt.encode("utf-8")) < 900:
        return False
    sec_hits = len(re.findall(r"(?m)^(?:#{1,4}\s*)?(?:\*\*)?[1-5]\.", txt))
    return sec_hits >= 3


def _details_block_pos(txt: str) -> int:
    m = re.search(r"(?m)^(?:#{1,4}\s*)?(?:\*\*)?6\.\s*(?:\*\*)?\s*CHI TIẾT ĐẮT", txt)
    return m.start() if m else -1


def _build_details_prompt(*, novel_title: str, ch_num: int, fact_sheet: str, raw_old: str) -> str:
    return f"""Bạn là biên tập viên của bộ 《{novel_title}》. Fact sheet bên dưới đã ghi đủ sườn cốt truyện và dữ kiện canon của Chương {ch_num}. Một tác giả khác sẽ viết lại chương này chỉ dựa trên fact sheet, nên những chi tiết làm bản gốc giống người thật viết đang có nguy cơ bị rơi.

Việc của bạn: đọc toàn văn bản gốc và chọn các CHI TIẾT ĐẮT mà fact sheet chưa ghi hoặc chỉ ghi chung chung.

{DETAILS_SPEC}

Chỉ trả về đúng khối Mục 6, không lời dẫn, không lời kết.

## FACT SHEET HIỆN CÓ (Mục 1–5)
{fact_sheet}

---
## TOÀN VĂN CHƯƠNG {ch_num} GỐC
{raw_old}
"""


def _build_extractor_prompt(
    *,
    novel_title: str,
    ch_num: int,
    old_title_line: str,
    traits_summary: list[str],
    prev_ending: str,
    next_opening: str,
    raw_old: str,
) -> str:
    return f"""Bạn là Thư Ký Trích Xuất Dữ Kiện Canon cho bộ 《{novel_title}》.

Trả về duy nhất một **Blind Fact Sheet SIÊU CÔ ĐỌNG (`800–1.500` chữ, TỐI ĐA `<= 8 KB`)** bằng gạch đầu dòng sắc gọn (TUYỆT ĐỐI KHÔNG viết bài phân tích dài dòng, KHÔNG lặp ý giữa các mục, KHÔNG chép lại 5 đoạn đầu/cuối của Ch. {ch_num - 1}/{ch_num + 1} vì Pha B đã được cấp riêng!).

CẤM chép câu mô tả của bản gốc (chỉ trích nguyên văn nếu là bài kinh, mật thư, hoặc 1–2 câu thoại/câu chửi đặc trưng làm nên linh hồn nhân vật).

Chia gọn đúng **6 mục**:
1. **Tiêu đề, POV, Mốc thời gian:** `{old_title_line}`, POV chính, cảnh cắt (nếu có).
2. **Sườn diễn biến từng cảnh (để Pha B tự do diễn xuất thoại & hành động tự nhiên):** Mỗi cảnh 3–6 gạch đầu dòng ngắn gọn gồm hành động, phát hiện, con số (tiền/đạn/thuốc/thời gian/thương tích) và **khóa thứ tự ai báo tin trước – ai chưa biết gì**.
3. **KHO CHI TIẾT LỚN BẮT BUỘC GIỮ (`MUST-KEEP BIG DETAILS`):** Chỉ liệt kê các điểm đắt tuyệt đối không được rơi: hồi tưởng lớn (tuổi, địa điểm, lời dạy/câu chửi — né motif cấm như `gõ thước`), mặt nạ/khẩu khí đặc trưng nhân vật, ẩn dụ tâm lý đắt giá, tên tháng dân gian kèm ngoặc số tháng, chủng loại vũ khí/vật liệu/đồ dùng chính xác, đúng phép cộng số người trong đội, danh sách thực thể Loại 1 xuất hiện.
4. **Cầu nối Đầu Vào (Ch. {ch_num - 1}) & Đầu Ra (Ch. {ch_num + 1}) — tối đa 8 dòng:** Ghi ngắn gọn điều gì ĐÃ XONG ở cuối Ch. {ch_num - 1} (cấm lặp), tư thế/đồ cầm/vị trí/giao kèo/điều CHƯA được suy đoán ở cuối Ch. {ch_num}, VÀ **liệt kê MỌI TÊN RIÊNG nhân vật xuất hiện trong 5 đoạn đầu Ch. {ch_num + 1}** vốn đã có mặt trong Ch. {ch_num} (bắt buộc phải nhắc đúng tên trong Ch. {ch_num} để đầu Ch. {ch_num + 1} không gọi tên từ trên trời rơi xuống!).
5. **KHÓA CẤM BỊA & RANH GIỚI TRI THỨC POV:** Ghi đậm **AI KHÔNG BIẾT TÊN THẬT / THÂN PHẬN / BÍ MẬT CỦA AI** (đặc biệt: nhân vật đang ẩn náu/bị giam KHÔNG được nghe tin đồn ngoài phố hay biết bí mật chỉ Main thấy!), cửa/chốt (`cửa phụ` vs `cửa chính`, `chốt sắt` vs `chốt gỗ`), tổng số đạn/tiền xu (phân biệt rõ tổng số vs dự phòng), vết sẹo trái–phải, khóa đại từ theo tuổi (trẻ 12–14t gọi `con bé/cô bé`, cấm `Cô`), và đánh dấu **các từ hiện đại lạc thời cần tẩy sạch** nếu bản gốc còn sót (vd `oxy hóa` → `gỉ xám`).
6. **CHI TIẾT ĐẮT:**
{DETAILS_SPEC}

ĐẶC ĐIỂM BẤT BIẾN:
{json.dumps(traits_summary, ensure_ascii=False)}

5 ĐOẠN CUỐI CHƯƠNG {ch_num - 1} (đọc tham chiếu để chốt Mục 4, KHÔNG chép lại):
{prev_ending or '(đây là Chương 1)'}

5 ĐOẠN ĐẦU CHƯƠNG {ch_num + 1} (đọc tham chiếu để chốt Mục 4, KHÔNG chép lại):
{next_opening or '(chương cuối hiện có)'}

---
## TOÀN VĂN CHƯƠNG {ch_num} GỐC ĐỂ TRÍCH XUẤT (CHỈ TRẢ VỀ ĐÚNG 6 MỤC FACT SHEET, KHÔNG LỜI MỞ ĐẦU/KẾT THÚC):
{raw_old}
"""


def _parse_chapter_selection(args_ns, all_nums: list[int]) -> list[int]:
    if args_ns.chapters:
        wanted: list[int] = []
        for tok in re.split(r"[,\s]+", args_ns.chapters.strip()):
            if not tok:
                continue
            if "-" in tok:
                a, b = tok.split("-", 1)
                wanted.extend(range(int(a), int(b) + 1))
            else:
                wanted.append(int(tok))
        seen = set()
        return [n for n in wanted if n in all_nums and not (n in seen or seen.add(n))]
    lo = args_ns.start if args_ns.start is not None else min(all_nums)
    hi = args_ns.end if args_ns.end is not None else max(all_nums)
    return [n for n in all_nums if lo <= n <= hi]


def _parse_config_dirs(raw_dirs: str, raw_profiles: str) -> list[str | None]:
    out: list[str | None] = []
    if raw_dirs:
        for d in [x.strip() for x in raw_dirs.split(",") if x.strip()]:
            out.append(os.path.expandvars(os.path.expanduser(d)))
    if raw_profiles:
        home = Path.home()
        for p in [x.strip() for x in raw_profiles.split(",") if x.strip()]:
            if p.lower() == "default":
                out.append(None)
            elif Path(p).is_absolute():
                out.append(p)
            else:
                out.append(str(home / f".claude-{p}"))
    return out if out else [None]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Batch Blind Fact Sheet Extractor (Pha A V3.3) via Claude Code CLI.")
    ap.add_argument("--project", default="", help="Tên thư mục bộ truyện trong novels/ hoặc đường dẫn")
    ap.add_argument("--start", type=int, default=None, help="Chương bắt đầu")
    ap.add_argument("--end", type=int, default=None, help="Chương kết thúc")
    ap.add_argument("--chapters", default="", help="Danh sách tường minh, vd: '14,15,16' hoặc '14-22,30-35'")
    ap.add_argument("--workers", type=int, default=4, help="Số tiến trình claude -p chạy song song (mặc định: 4)")
    ap.add_argument("--model", default="opus", help="Model truyền vào `claude -p --model` (mặc định: opus; rỗng = mặc định CLI)")
    ap.add_argument("--effort", default="xhigh", help="Mức suy luận truyền vào `claude -p --effort` (mặc định: xhigh; hỗ trợ low/medium/high/xhigh/max; rỗng = bỏ cờ)")
    ap.add_argument("--claude-bin", default="claude", help="Tên lệnh hoặc đường dẫn CLI Claude (vd: claude, claude2)")
    ap.add_argument("--config-dirs", default="", help="Danh sách thư mục CLAUDE_CONFIG_DIR cách nhau bởi dấu phẩy để xoay vòng acc")
    ap.add_argument("--profiles", default="", help="Tên rút gọn acc (vd: 'acc2,acc1' -> ~/.claude-acc2, ~/.claude-acc1)")
    ap.add_argument("--timeout", type=int, default=600, help="Timeout mỗi chương (giây, mặc định: 600)")
    ap.add_argument("--force", action="store_true", help="Ghi đè lại cả chương đã có file fs-*.md hợp lệ")
    ap.add_argument("--status", action="store_true", help="Chỉ thống kê số chương đã xong / còn lại (0 token)")
    ap.add_argument("--no-dry-run-prev", action="store_true", help="Luôn lấy 5 đoạn cuối Ch. N-1 từ bản gốc thay vì test-*-v3.md")
    ap.add_argument("--add-details", action="store_true", help="Chỉ bổ sung Mục 6 CHI TIẾT ĐẮT vào fact sheet đã có (bỏ qua chương đã có Mục 6, trừ khi --force thì trích lại Mục 6)")
    args_ns = ap.parse_args()

    proj_dir = _resolve_project(args_ns.project)
    audit_mod = _load_audit_mod()
    loaded_cfg = audit_mod.load_config(proj_dir)
    cfg = loaded_cfg[0] if isinstance(loaded_cfg, tuple) else loaded_cfg
    ch_dir = proj_dir / cfg["paths"].get("chaptersDir", "chuong")
    glob_pat = cfg["paths"].get("chapterGlob", "q*-c*.md")
    all_disk = sorted(ch_dir.glob(glob_pat), key=lambda p: audit_mod.chapter_sort_key(p, cfg))
    ch_by_num = {audit_mod.detect_chapter_num(p.name, cfg): p for p in all_disk}
    all_nums = sorted(ch_by_num.keys())

    target_nums = _parse_chapter_selection(args_ns, all_nums)
    test_dir = ch_dir / "_thu-nghiem"
    fs_dir = test_dir / "_fact-sheets"
    fs_dir.mkdir(parents=True, exist_ok=True)

    def _fs_path(n: int) -> Path:
        return fs_dir / f"fs-{ch_by_num[n].stem}.md"

    def _has_details(n: int) -> bool:
        return _details_block_pos(_fs_path(n).read_text(encoding="utf-8")) >= 0

    done_nums = [n for n in target_nums if _is_valid_fact_sheet(_fs_path(n))]
    missing_fs: list[int] = []
    if args_ns.add_details:
        missing_fs = [n for n in target_nums if n not in set(done_nums)]
        target_nums = done_nums
        done_nums = [n for n in target_nums if _has_details(n)]
    todo_nums = target_nums if args_ns.force else [n for n in target_nums if n not in set(done_nums)]

    print(f"=== Batch Fact Sheet Extractor (Pha A V3.3) · 《{cfg['novelTitle']}》 ===")
    if args_ns.add_details:
        print(f"Che do       : chi bo sung Muc 6 CHI TIET DAT (bo qua {len(missing_fs)} chuong chua co fact sheet: {missing_fs[:10]})")
    print(f"Thu muc dich : {fs_dir}")
    print(f"Pham vi      : {len(target_nums)} chuong ({target_nums[0] if target_nums else '-'}..{target_nums[-1] if target_nums else '-'}) | Da xong: {len(done_nums)} | Can chay: {len(todo_nums)}")

    if args_ns.status or not todo_nums:
        if not todo_nums:
            print("[HOAN TAT] Tat ca chuong trong pham vi da co Fact Sheet hop le.")
        return 0

    bin_path = _resolve_cli_bin(args_ns.claude_bin)
    if not bin_path:
        print(f"[LOI] Khong tim thay CLI `{args_ns.claude_bin}` tren PATH.", file=sys.stderr)
        print("Goi y: chay tren user da cai Claude Code, hoac truyen --claude-bin <duong-dan> / --profiles acc2,acc1", file=sys.stderr)
        return 2

    config_dirs = _parse_config_dirs(args_ns.config_dirs, args_ns.profiles)
    print(f"CLI          : {bin_path} | model={args_ns.model or '(cli-default)'} | effort={args_ns.effort or '(cli-default)'} | workers={args_ns.workers}")
    print(f"Accounts     : {[d or '(default ~/.claude)' for d in config_dirs]}")
    print("")

    state_lock = threading.Lock()
    active_acc_idx = 0
    stop_event = threading.Event()
    consec_errors = 0
    ok_count = 0
    fail_count = 0
    t_all = time.monotonic()

    def _run_one(ch_num: int) -> tuple[int, bool, str]:
        nonlocal active_acc_idx, consec_errors, ok_count, fail_count
        if stop_event.is_set():
            return ch_num, False, "skipped (stopped)"

        src_path = ch_by_num[ch_num]
        out_path = fs_dir / f"fs-{src_path.stem}.md"
        raw_old = src_path.read_text(encoding="utf-8")
        old_body, _ = _split_body_delta(raw_old)
        old_title_line = next((ln.strip() for ln in old_body.splitlines() if ln.strip().startswith("# ")), f"# Chương {ch_num}")

        prev_path = ch_by_num.get(ch_num - 1)
        if prev_path and not args_ns.no_dry_run_prev:
            dry_prev = test_dir / f"test-{prev_path.stem}-v3.md"
            if dry_prev.exists():
                prev_path = dry_prev
        prev_ending = _last_n_paragraphs(prev_path.read_text(encoding="utf-8"), n=5) if prev_path else ""
        next_path = ch_by_num.get(ch_num + 1)
        next_opening = _first_n_paragraphs(next_path.read_text(encoding="utf-8"), n=5) if next_path else ""

        traits_summary = [
            f"{t.get('character')}: {t.get('reason')}"
            for t in cfg.get("immutableTraits", [])
            if re.search(t.get("characterRegex", "^$"), raw_old)
        ]
        fs_base = ""
        if args_ns.add_details:
            fs_txt = out_path.read_text(encoding="utf-8")
            pos = _details_block_pos(fs_txt)
            fs_base = (fs_txt[:pos] if pos >= 0 else fs_txt).rstrip()
            prompt = _build_details_prompt(novel_title=cfg["novelTitle"], ch_num=ch_num, fact_sheet=fs_base, raw_old=raw_old)
        else:
            prompt = _build_extractor_prompt(
                novel_title=cfg["novelTitle"],
                ch_num=ch_num,
                old_title_line=old_title_line,
                traits_summary=traits_summary,
                prev_ending=prev_ending,
                next_opening=next_opening,
                raw_old=raw_old,
            )

        while not stop_event.is_set():
            with state_lock:
                if active_acc_idx >= len(config_dirs):
                    stop_event.set()
                    return ch_num, False, "all accounts exhausted"
                my_idx = active_acc_idx
                my_cfg_dir = config_dirs[my_idx]

            t0 = time.monotonic()
            env = dict(os.environ)
            env["PYTHONUTF8"] = "1"
            if my_cfg_dir:
                env["CLAUDE_CONFIG_DIR"] = my_cfg_dir

            cmd = [
                bin_path,
                "-p",
                "--disallowedTools",
                "Read,Write,Edit,MultiEdit,Bash,Glob,Grep,WebFetch,WebSearch,NotebookEdit,Agent,Task",
                "--permission-mode",
                "dontAsk",
                "--no-session-persistence",
                "--output-format",
                "text",
            ]
            if args_ns.model:
                cmd += ["--model", args_ns.model]
            if args_ns.effort:
                cmd += ["--effort", args_ns.effort]

            try:
                with tempfile.TemporaryDirectory(prefix="fs-extract-") as td:
                    proc = subprocess.run(
                        cmd,
                        input=prompt,
                        cwd=td,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=args_ns.timeout,
                        env=env,
                    )
            except subprocess.TimeoutExpired:
                with state_lock:
                    consec_errors += 1
                    fail_count += 1
                return ch_num, False, f"timeout ({args_ns.timeout}s)"

            combined_err = f"{proc.stderr}\n{proc.stdout}"
            if proc.returncode != 0:
                if _RATE_LIMIT_PAT.search(combined_err):
                    with state_lock:
                        if active_acc_idx == my_idx:
                            active_acc_idx += 1
                            if active_acc_idx < len(config_dirs):
                                print(f"  [ROTATE] Acc #{my_idx + 1} cham gioi han -> chuyen sang {config_dirs[active_acc_idx]}")
                            else:
                                print("  [STOP] Tat ca acc da cham gioi han 5h/rate-limit -> dung sach de resume sau.")
                                stop_event.set()
                    continue
                with state_lock:
                    consec_errors += 1
                    fail_count += 1
                    if consec_errors >= 5:
                        print("  [STOP] 5 loi lien tiep -> dung som de kiem tra CLI/login.")
                        stop_event.set()
                return ch_num, False, f"exit={proc.returncode}: {(proc.stderr or proc.stdout)[:160].replace(chr(10), ' ')}"

            cleaned = _strip_code_fences(proc.stdout)
            if args_ns.add_details:
                d_pos = _details_block_pos(cleaned)
                if d_pos < 0:
                    with state_lock:
                        consec_errors += 1
                        fail_count += 1
                    return ch_num, False, f"output thieu dong Muc 6 CHI TIET DAT ({len(cleaned)} chars)"
                cleaned = fs_base + "\n\n" + cleaned[d_pos:].strip()
            elif len(cleaned.encode("utf-8")) < 900:
                with state_lock:
                    consec_errors += 1
                    fail_count += 1
                return ch_num, False, f"output qua ngan ({len(cleaned)} chars)"

            nl = ("\r\n" if b"\r\n" in out_path.read_bytes() else "\n") if out_path.is_file() else None
            tmp_out = out_path.with_suffix(".md.tmp")
            tmp_out.write_text(cleaned.rstrip() + "\n", encoding="utf-8", newline=nl)
            os.replace(tmp_out, out_path)
            elapsed = round(time.monotonic() - t0, 1)
            size_b = out_path.stat().st_size
            with state_lock:
                consec_errors = 0
                ok_count += 1
                acc_tag = Path(my_cfg_dir).name if my_cfg_dir else "default"
                print(f"  [OK] Ch.{ch_num:03d} -> {out_path.name} ({size_b:,}B · {elapsed}s · {acc_tag}) [{len(done_nums) + ok_count}/{len(target_nums)}]")
            return ch_num, True, f"{size_b}B in {elapsed}s"

        return ch_num, False, "stopped"

    workers = max(1, min(args_ns.workers, len(todo_nums)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_run_one, n) for n in todo_nums]
        for fut in concurrent.futures.as_completed(futs):
            ch_n, ok, msg = fut.result()
            if not ok and msg not in ("skipped (stopped)", "stopped", "all accounts exhausted"):
                print(f"  [ERR] Ch.{ch_n:03d}: {msg}", file=sys.stderr)

    total_s = round(time.monotonic() - t_all, 1)
    if args_ns.add_details:
        now_done = sum(1 for n in target_nums if _has_details(n))
    else:
        now_done = sum(1 for n in target_nums if _is_valid_fact_sheet(_fs_path(n)))
    print(f"\n=== TONG KET: moi={ok_count} | loi={fail_count} | tong da xong={now_done}/{len(target_nums)} | {total_s}s ===")
    if now_done < len(target_nums):
        print("Chay lai dung lenh cu de tu dong tiep tuc (skip tat ca chuong da xong).")
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
