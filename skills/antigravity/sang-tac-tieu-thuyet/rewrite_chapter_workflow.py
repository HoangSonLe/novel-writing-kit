"""V3 Blind Fresh Rewrite Pipeline — Viết lại chương cũ "mù bản cũ" (Standalone Novel Writing Kit).

Giải quyết tận gốc bệnh "chuốt lại bản AI cũ vẫn dính xương AI":
  - Pha A [Extractor · flash]    : Đọc chương N gốc + 5 đoạn đầu chương N+1 + khóa config
                                   → rút ra Blind Fact & Beat Sheet đầy đủ 100% canon & neo khớp Ch. N+1.
  - Pha B [Novelist · inherit]   : MÙ BẢN CŨ 100% (không đọc file chương N gốc!), viết mới từ Fact Sheet
                                   theo 4 nguyên tắc V3 (Danh từ trần, Cấm Flycam AI, Khẩu khí POV, giữ trọn đất diễn).
  - Pha C [Canon Diff · inherit] : Đối chiếu bản mới với `Continuity Delta` gốc + 5 đoạn đầu Ch. N+1
                                   để vá mọi tiểu tiết tự bịa lệch canon + chuốt nhẹ lặp từ.
  - Pha D [Python 0tk + Fixer]   : Ghép lại `Continuity Delta` gốc, chạy 14 cổng `audit-novel-chapter.py`,
                                   vá cơ học/G4 nếu cần, và tùy chọn sync khi `dry_run=False`.

Args:
  - project         : tên thư mục bộ truyện trong `novels/` hoặc đường dẫn (bỏ trống = tự chọn nếu chỉ có 1 bộ)
  - chapter_num     : int đơn lẻ (vd: 2)
  - chapters        : list[int] tùy chọn (vd: [2, 3, 4, 5])
  - dry_run         : bool (mặc định True — xuất vào `chuong/_thu-nghiem/test-qX-cNN-v3.md`)
  - extra_notes     : ghi chú bổ sung (tùy chọn)
  - extractor_model : "flash" (mặc định)
  - writer_model    : "inherit" (mặc định)
  - fixer_model     : "flash" (mặc định)
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_args = args if "args" in globals() and isinstance(args, dict) else {}
WS_ROOT = Path(WORKSPACES[0]) if ("WORKSPACES" in globals() and WORKSPACES) else Path.cwd()
TOOLS_DIR = WS_ROOT / "tools"
AUDIT_PY = TOOLS_DIR / "audit-novel-chapter.py"
SYNC_PY = TOOLS_DIR / "sync-novel-chapter.py"
CORE_RULES_PATH = WS_ROOT / "skills" / "ban-loi-nong-o1.md"
NOVELS_ROOT = WS_ROOT / "novels"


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
    raise ValueError("Hãy truyền rõ tham số `project` khi có 0 hoặc >= 2 bộ truyện trong `novels/`.")


PROJ_DIR = _resolve_project(str(_args.get("project") or ""))

raw_chapters = _args.get("chapters")
if isinstance(raw_chapters, list) and raw_chapters:
    CHAPTER_LIST = [int(x) for x in raw_chapters]
elif _args.get("chapter_num") is not None:
    CHAPTER_LIST = [int(_args["chapter_num"])]
else:
    raise RuntimeError("Cần truyền `chapter_num` hoặc `chapters`.")

DRY_RUN = bool(_args.get("dry_run", True))
EXTRA_NOTES = str(_args.get("extra_notes") or "").strip()
EXTRACTOR_MODEL = str(_args.get("extractor_model") or "flash")
WRITER_MODEL = str(_args.get("writer_model") or "inherit")
FIXER_MODEL = str(_args.get("fixer_model") or "flash")
MAX_FIX_ROUNDS = int(_args.get("max_fix_rounds", 2))


def _load_audit_mod():
    spec = importlib.util.spec_from_file_location("audit_mod_v3_pub", str(AUDIT_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_py(script: Path, cli_args: list[str]) -> tuple[int, str, str]:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, str(script), *cli_args],
        cwd=str(WS_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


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


def _extract_pronoun_locks(proj_dir: Path, raw_chapter: str) -> str:
    """Trích bảng khóa đại từ kể & xưng hô từ story-bible.md cho đúng các nhân vật có mặt trong chương."""
    sb = proj_dir / "story-bible.md"
    if not sb.exists():
        return ""
    lines = sb.read_text(encoding="utf-8").splitlines()
    in_sec = False
    matched: list[str] = []
    for ln in lines:
        if re.match(r"^##\s+5\.\s+Bảng\s+Khóa\s+Nhân\s+Vật", ln, flags=re.I):
            in_sec = True
            continue
        if in_sec and re.match(r"^##\s+6\.|^---\s*$", ln):
            break
        if not in_sec or not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 2 or all(re.match(r"^:?-{1,}:?$", c) for c in cells) or "nhân vật" in cells[0].lower():
            continue
        name_clean = re.sub(r"[*`]", "", cells[0]).split("(")[0].strip()
        toks = [t for t in re.split(r"[\s/·()]+", name_clean) if len(t) >= 3]
        if any(re.search(rf"(?i)\b{re.escape(t)}\b", raw_chapter) for t in toks):
            matched.append(ln)
    if not matched:
        return ""
    return "| Nhân vật | Vai trò / Đặc điểm | Khóa xưng hô & đại từ |\n| :--- | :--- | :--- |\n" + "\n".join(matched)


def _stylometric_snapshot(raw: str) -> dict[str, float | int]:
    body, _ = _split_body_delta(raw)
    body = re.sub(r"(?m)^#.*$", "", body).strip()
    words = len(body.split())
    sents = [s.strip() for s in re.split(r"[.!?…]+", body) if len(s.strip().split()) >= 2]
    slens = [len(s.split()) for s in sents]
    avg_s = round(sum(slens) / max(1, len(slens)), 1)
    std_s = round((sum((x - avg_s) ** 2 for x in slens) / max(1, len(slens))) ** 0.5, 1)
    return {
        "words": words,
        "avgSent": avg_s,
        "stdSent": std_s,
        "emDash": len(re.findall(r"—", body)),
        "nhip": len(re.findall(r"\bnhịp\b", body, re.I)),
        "lanhKho": len(re.findall(r"\b(?:lạnh|khô|sắc|phẳng)\b", body, re.I)),
        "kheGon": len(re.findall(r"\b(?:khẽ|gọn)\b", body, re.I)),
        "traiPhai": len(re.findall(r"\b(?:trái|phải)\b", body, re.I)),
        "laBan": len(re.findall(r"\b(?:đông bắc|tây bắc|đông nam|tây nam)\b", body, re.I)),
    }


audit_mod = _load_audit_mod()
loaded_cfg = audit_mod.load_config(PROJ_DIR)
cfg = loaded_cfg[0] if isinstance(loaded_cfg, tuple) else loaded_cfg
core_rules_body = ""
if CORE_RULES_PATH.exists():
    _raw_cr = CORE_RULES_PATH.read_text(encoding="utf-8")
    core_rules_body = re.split(r"(?m)^##\s+4\.\s+", _raw_cr)[0].strip()
ch_dir = PROJ_DIR / cfg["paths"].get("chaptersDir", "chuong")
glob_pat = cfg["paths"].get("chapterGlob", "q*-c*.md")
all_disk = sorted(ch_dir.glob(glob_pat), key=lambda p: audit_mod.chapter_sort_key(p, cfg))
ch_by_num = {audit_mod.detect_chapter_num(p.name, cfg): p for p in all_disk}

test_dir = ch_dir / "_thu-nghiem"
if DRY_RUN:
    test_dir.mkdir(parents=True, exist_ok=True)


def _audit_with_real_name(candidate_path: Path, real_filename: str, vol: int) -> dict:
    with tempfile.TemporaryDirectory() as td:
        tmp_f = Path(td) / real_filename
        shutil.copyfile(candidate_path, tmp_f)
        return audit_mod.audit_chapter(tmp_f, cfg, volume=vol, allow_high_tier=False, check_length=True)


results_all: list[dict] = []

for ch_num in CHAPTER_LIST:
    if ch_num not in ch_by_num:
        raise RuntimeError(f"Không tìm thấy chương {ch_num} trong {ch_dir}")
    src_path = ch_by_num[ch_num]
    vol = audit_mod.detect_volume(src_path.name, cfg)
    raw_old = src_path.read_text(encoding="utf-8")
    old_body, old_delta = _split_body_delta(raw_old)
    old_title_line = next((ln.strip() for ln in old_body.splitlines() if ln.strip().startswith("# ")), f"# Chương {ch_num}")
    old_stats = _stylometric_snapshot(raw_old)

    prev_path = ch_by_num.get(ch_num - 1)
    prev_ending = _last_n_paragraphs(prev_path.read_text(encoding="utf-8"), n=5) if prev_path else ""
    next_path = ch_by_num.get(ch_num + 1)
    next_opening = _first_n_paragraphs(next_path.read_text(encoding="utf-8"), n=5) if next_path else ""
    pronoun_locks = _extract_pronoun_locks(PROJ_DIR, raw_old)

    dest_path = (test_dir / f"test-{src_path.stem}-v3.md") if DRY_RUN else src_path
    lore_vol = cfg.get("loreLeaksByVolume", {}).get(str(vol), [])
    lore_terms = [(x["term"] if isinstance(x, dict) else str(x)) for x in lore_vol]
    traits_summary = [
        f"{t.get('character')}: {t.get('reason')}"
        for t in cfg.get("immutableTraits", [])
        if re.search(t.get("characterRegex", "^$"), raw_old)
    ]

    is_exempt = src_path.name in (cfg.get("length", {}).get("exemptFiles") or [])
    min_w = int(cfg.get("length", {}).get("minWords", 2200))
    soft_max_w = int(cfg.get("length", {}).get("softMaxWords") or cfg.get("length", {}).get("maxWords", 3500))
    if is_exempt:
        target_range = f"{max(3300, old_stats['words'] - 600)}–{min(4400, old_stats['words'])} chữ"
    else:
        lo = max(min_w, min(old_stats["words"] - 500, 2600))
        hi = min(soft_max_w, max(lo + 500, old_stats["words"]))
        target_range = f"{lo}–{hi} chữ"

    phase(f"Ch.{ch_num} · Pha A — Trích Blind Fact Sheet ({EXTRACTOR_MODEL})")
    extractor_prompt = f"""Bạn là Thư Ký Trích Xuất Dữ Kiện Canon cho bộ 《{cfg['novelTitle']}》.

Đọc duy nhất `{src_path}` và trả về một **Blind Fact & Beat Sheet** đầy đủ 100% để nhà văn MÙ BẢN CŨ viết mới chương này mà không mất bất kỳ sự kiện, con số, cảnh hay hay mối nối nào.
CẤM chép nguyên văn câu mô tả bản gốc (chỉ giữ nguyên các câu kinh/thư/thoại cốt lõi cực đắt nếu cần).
Chia 6 mục: (1) Tiêu đề `{old_title_line}`, POV, mốc thời gian; (2) Diễn biến từng cảnh theo thứ tự kèm mọi con số/vật phẩm/thương tích/cảnh tâm lý đắt VÀ **khóa rõ thứ tự ai nói/báo tin trước – ai chưa biết gì** trong từng cuộc thoại; (3) Danh sách thực thể Loại 1 xuất hiện; (4A) Neo đầu vào từ cuối Chương {ch_num - 1} (việc gì ĐÃ XẢY RA/KẾT THÚC để cấm diễn lặp lại); (4B) Neo đầu ra khớp nối Chương {ch_num + 1} (tư thế, vật cầm, điều chưa được suy đoán trước); (5) Danh sách thông số cứng cấm bịa thêm & khóa đại từ kể theo tuổi.

ĐẶC ĐIỂM BẤT BIẾN:
{json.dumps(traits_summary, ensure_ascii=False, indent=2)}

ĐOẠN KẾT CHƯƠNG {ch_num - 1} (NEO ĐẦU VÀO — BẮT TIẾP NGAY SAU ĐÂY, CẤM DIỄN LẠI):
{prev_ending or '(đây là Chương 1)'}

MỞ ĐẦU CHƯƠNG {ch_num + 1}:
{next_opening or '(chương cuối hiện có)'}
"""
    fact_sheet = str(await agent(extractor_prompt, schema={"type": "string"}, role=f"Extractor Ch.{ch_num}", model=EXTRACTOR_MODEL))

    phase(f"Ch.{ch_num} · Pha B — Viết mới mù bản cũ ({WRITER_MODEL})")
    extra_blk = f"\n## GHI CHÚ BỔ SUNG\n{EXTRA_NOTES}\n" if EXTRA_NOTES else ""
    novelist_prompt = f"""Bạn là Tiểu Thuyết Gia Việt Nam đang **VIẾT MỚI HOÀN TOÀN TỪ ĐẦU** `{old_title_line}` của bộ 《{cfg['novelTitle']}》.

- **MÙ BẢN CŨ 100%:** TUYỆT ĐỐI KHÔNG đọc `{src_path}`, Sổ Cái hay cẩm nang. Chỉ viết từ Bản Lõi Nóng & Fact Sheet bên dưới vào `{dest_path}` (`write_file`, `Overwrite=True`; KHÔNG cần viết `## Continuity Delta`).
- **Độ dài mục tiêu (giữ trọn đất diễn, không cắt cụt):** `{target_range}` · **Tiêu đề:** `{old_title_line}`
- **Khóa đại từ kể & xưng hô (giữ đúng tuổi, trẻ nhỏ dùng `con bé/cô bé`, CẤM gọi `Cô`):**
{pronoun_locks or '(giữ đúng đại từ theo tuổi trong Fact Sheet)'}
- **Neo đầu vào từ cuối Chương {ch_num - 1} (bắt tiếp ngay sau khoảnh khắc này, CẤM diễn lặp lại):**
{prev_ending or '(đây là Chương 1)'}
- **Cấm rò rỉ Lore Loại 2 Quyển {vol}:** {", ".join(f"`{t}`" for t in lore_terms[:35]) if lore_terms else "(không)"}.
{extra_blk}
---
{core_rules_body}
---
{fact_sheet}
"""
    await agent(novelist_prompt, schema={"type": "string"}, role=f"Blind Novelist Ch.{ch_num}", model=WRITER_MODEL)

    phase(f"Ch.{ch_num} · Pha C — Canon Diff Gate ({WRITER_MODEL})")
    diff_prompt = f"""Bạn là Biên Tập Viên Canon Diff Gate. CHỈ đọc và dùng `edit_file` sửa trực tiếp trên `{dest_path}` (KHÔNG đọc `{src_path}`):
1. Đối chiếu 3 đoạn đầu với **5 đoạn cuối Chương {ch_num - 1}** (cắt mọi đoạn diễn lặp lại cảnh đã xong hoặc bịa âm thanh đã kết thúc); đối chiếu mọi con số, vũ khí, tồn kho, cửa/chốt, đặc điểm bất biến và **tư thế/hành động kết chương** với `Continuity Delta` gốc & **5 đoạn đầu Chương {ch_num + 1}**.
2. Soát kỹ 4 lỗi văn phong & logic tiếng Việt: (a) **câu trần thuật thiếu chủ ngữ** (vd *"Chỉ là canh xem…"* → thêm chủ ngữ rõ); (b) **hành động vô lý vật lý** kiểu AI vẽ vời; (c) **lệch đại từ kể theo tuổi** (trẻ nhỏ không gọi `Cô`) và **lật vai thoại phá POV** (nhân vật đoán trúng trước khi nghe báo tin); (d) gỡ `—`, `*`, `...` → `…`, *"không chỉ… mà còn…"* mà KHÔNG làm cụt nhịp văn.

ĐẶC ĐIỂM BẤT BIẾN: {json.dumps(traits_summary, ensure_ascii=False)}
KHÓA ĐẠI TỪ & XƯNG HÔ:
{pronoun_locks or '(giữ đúng tuổi trong Fact Sheet)'}
5 ĐOẠN CUỐI CHƯƠNG {ch_num - 1}:
{prev_ending or '(đây là Chương 1)'}
CONTINUITY DELTA GỐC:
{old_delta or '(không có)'}
5 ĐOẠN ĐẦU CHƯƠNG {ch_num + 1}:
{next_opening or '(chương cuối)'}
"""
    diff_note = str(await agent(diff_prompt, schema={"type": "string"}, role=f"Canon Diff Ch.{ch_num}", model=WRITER_MODEL))

    phase(f"Ch.{ch_num} · Pha D — Ghép Delta & 14 cổng")
    cur_txt = dest_path.read_text(encoding="utf-8")
    cur_body, cur_delta = _split_body_delta(cur_txt)
    if old_delta and not cur_delta:
        dest_path.write_text(cur_body.rstrip() + "\n\n" + old_delta.strip() + "\n", encoding="utf-8")

    fix_rounds = 0
    audit_res = {}
    for r_idx in range(MAX_FIX_ROUNDS + 1):
        audit_res = _audit_with_real_name(dest_path, src_path.name, vol)
        errs = audit_res.get("errors", [])
        act_warns = [w for w in audit_res.get("warnings", []) if "[g4" in w.lower()]
        if (not errs and not act_warns) or r_idx == MAX_FIX_ROUNDS:
            break
        fix_rounds += 1
        r_model = WRITER_MODEL if (r_idx > 0 or act_warns) else FIXER_MODEL
        await agent(
            f"Sửa phẫu thuật sạch lỗi sau trên `{dest_path}` bằng `edit_file`:\nErrors: {json.dumps(errs, ensure_ascii=False)}\nG4: {json.dumps(act_warns, ensure_ascii=False)}",
            schema={"type": "string"},
            role=f"Fixer Ch.{ch_num} R{fix_rounds}",
            model=r_model,
        )

    new_stats = _stylometric_snapshot(dest_path.read_text(encoding="utf-8"))
    sync_out = None
    if not DRY_RUN and len(audit_res.get("errors", [])) == 0:
        s_rc, s_out, s_err = _run_py(SYNC_PY, ["--project", str(PROJ_DIR), "--chapter", src_path.name, "--audit-gate", "--no-outline", "--json"])
        sync_out = json.loads(s_out) if s_out else {"exitCode": s_rc, "error": s_err}

    results_all.append({
        "chapter": ch_num,
        "outputFile": str(dest_path.relative_to(PROJ_DIR)),
        "oldStats": old_stats,
        "newStats": new_stats,
        "canonDiffNote": diff_note[:240],
        "audit": {"wordsWithH1": audit_res.get("wordsWithH1", 0), "errors": audit_res.get("errors", []), "warnings": audit_res.get("warnings", [])},
        "sync": sync_out,
    })

print(json.dumps({"status": "completed", "dryRun": DRY_RUN, "results": results_all}, ensure_ascii=False, indent=2))
