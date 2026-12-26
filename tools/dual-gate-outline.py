#!/usr/bin/env python3
r"""Dual-Gate Outline Engine (Claude Fable + Gemini Neon XHigh) với Auto-Next (0 token).

Mục đích:
  - Không cần nhớ đang viết tới chương / Chặng / Hồi nào: lệnh `next` tự quét `chuong/`,
    `dan-khung-*.md`, bảng lộ trình vĩ mô và sổ duyệt Dual-Gate để trả về đúng bước kế tiếp:
      1) `REVIEW_CHANG`  : Chặng chứa chương chưa viết kế tiếp đã có dàn khung nhưng chưa qua Dual-Gate
                           (hoặc đã bị sửa sau khi duyệt -> `STALE`).
      2) `READY_TO_WRITE`: Chặng sắp viết đã qua Dual-Gate APPROVE và chưa thay đổi -> sẵn sàng viết
                           tiếp chương N (truyền `--advance` nếu vẫn muốn rà gối đầu Chặng sau).
      3) `DRAFT_NEW_HOI` : Chương chưa viết kế tiếp chưa có trong bất kỳ `dan-khung-*.md` nào ->
                           tự tra khung Hồi kế tiếp trong `ke-hoach-tai-cau-truc*.md` / `lo-trinh-cac-arc.md`.
  - Đóng gói ngữ cảnh phẫu thuật (`pack`) 0-token cho Claude Fable (tránh đọc full file 150KB).
  - Gọi Gemini Neon XHigh (`critique`) qua `~/.gemini/bin/agy.exe` trong thư mục tạm trống,
    tự cắt lô <= 26.000 ký tự (tránh lỗi độ dài dòng lệnh Windows), khóa chặt 0-tool-call,
    parse `VERDICT: APPROVE | REVISE` rõ ràng.
  - Khóa dấu duyệt (`approve`) theo SHA256 từng chương sau khi qua Cổng 14 `--audit-outline`.

Ví dụ dùng nhanh (từ gốc repo):
  py -3 tools/dual-gate-outline.py next --project novels/01-ten-bo
  py -3 tools/dual-gate-outline.py pack --project novels/01-ten-bo --out "<SCR>/pack.md" --emit-draft "<SCR>/draft.md"
  py -3 tools/dual-gate-outline.py critique --project novels/01-ten-bo --draft "<SCR>/draft.md" --round 1 --out-dir "<SCR>"
  py -3 tools/dual-gate-outline.py approve --project novels/01-ten-bo --rounds 1 --notes "Khớp canon và mở nhịp diễn"
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
WS_ROOT = SCRIPT_DIR.parent
AUDIT_PY = SCRIPT_DIR / "audit-novel-chapter.py"
NOVELS_ROOT = WS_ROOT / "novels"
TEMPLATE_OUTLINE = WS_ROOT / "cam-nang" / "mau" / "dan-khung-hoi.md"

MAX_AGY_PROMPT_CHARS = 26000
DEFAULT_NEON_MODEL = "gemini-4-neon-xhigh"
DEFAULT_BATCH_SIZE = 6

CH_LINE_RE = re.compile(
    r"^\s*(?:(?P<idx>\d+)\.\s+|[-*]\s+|###\s+)\*\*Chương\s+(?P<num1>\d+)\b(?P<rest1>.*)$"
    r"|^###\s+Chương\s+(?P<num2>\d+)\b(?P<rest2>.*)$",
    flags=re.I,
)
OUTLINE_FILE_RE = re.compile(r"dan-khung-q(\d+)-(?:hoi|tap)(\d+)\.md$", flags=re.I)


def _strip_accents(s: str) -> str:
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn").replace("đ", "d").replace("Đ", "D")


def _resolve_project(proj_arg: str) -> Path:
    if not proj_arg.strip():
        cands = [
            p.resolve()
            for p in sorted(NOVELS_ROOT.iterdir())
            if p.is_dir() and not p.name.startswith(".") and ((p / "novel-audit.config.json").exists() or (p / "chuong").is_dir())
        ] if NOVELS_ROOT.is_dir() else []
        if len(cands) == 1:
            return cands[0]
        raise ValueError("Hãy truyền rõ `--project` khi có 0 hoặc >= 2 bộ truyện trong `novels/`.")

    cand = Path(proj_arg)
    if cand.is_absolute() and cand.is_dir():
        return cand.resolve()
    for base in (WS_ROOT, NOVELS_ROOT):
        p = base / proj_arg
        if p.is_dir():
            return p.resolve()

    # Khớp gần đúng không dấu theo tên thư mục trong NOVELS_ROOT
    needle = _strip_accents(proj_arg).lower().strip()
    if NOVELS_ROOT.is_dir():
        matches = [
            p.resolve()
            for p in sorted(NOVELS_ROOT.iterdir())
            if p.is_dir() and not p.name.startswith(".") and needle in _strip_accents(p.name).lower()
        ]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            names = ", ".join(m.name for m in matches)
            raise ValueError(f"Từ khóa `{proj_arg}` khớp nhiều dự án ({names}); hãy ghi rõ tên hơn.")
    raise FileNotFoundError(f"Không tìm thấy thư mục dự án `{proj_arg}`.")


def _load_audit_mod():
    spec = importlib.util.spec_from_file_location("audit_mod_dual_gate", str(AUDIT_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _resolve_agy_bin(custom_bin: str = "") -> Path:
    if custom_bin.strip():
        p = Path(custom_bin)
        if p.is_file():
            return p.resolve()
        found = shutil.which(custom_bin)
        if found:
            return Path(found).resolve()
        raise FileNotFoundError(f"Không tìm thấy binary agy `{custom_bin}`.")
    candidates = [
        Path.home() / ".gemini" / "bin" / "agy.exe",
        Path.home() / ".gemini" / "bin" / "agy",
    ]
    for c in candidates:
        if c.is_file():
            return c.resolve()
    found = shutil.which("agy")
    if found:
        return Path(found).resolve()
    raise FileNotFoundError("Không tìm thấy `~/.gemini/bin/agy.exe` (hoặc `agy` trong PATH).")


def _canonical_chapter_hash(block_text: str) -> str:
    """Hash bền vững cho khối beat của 1 chương: bỏ dấu `ĐÃ VIẾT` và chuẩn hóa khoảng trắng."""
    cleaned = re.sub(r"\s*·\s*\*\*ĐÃ VIẾT\*\*", "", block_text)
    cleaned = re.sub(r"\*\*ĐÃ VIẾT\*\*", "", cleaned)
    cleaned = re.sub(r"\r\n?", "\n", cleaned).strip()
    cleaned = "\n".join(line.rstrip() for line in cleaned.splitlines())
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:16]


def _split_body_delta(raw: str) -> tuple[str, str]:
    m = re.search(r"(?m)^---\s*\r?\n+(?=##\s*Continuity\s+Delta)", raw)
    if not m:
        return raw.rstrip(), ""
    return raw[: m.start()].rstrip(), raw[m.start() :].strip()


def _last_n_paragraphs(raw: str, n: int = 5) -> str:
    body, _ = _split_body_delta(raw)
    body = re.sub(r"(?m)^#.*$", "", body).strip()
    paras = [p.strip() for p in re.split(r"\r?\n\s*\r?\n", body) if p.strip()]
    return "\n\n".join(paras[-n:])


def _state_path(proj_dir: Path) -> Path:
    return proj_dir / "chuong" / "_thu-nghiem" / "_dual-gate" / "state.json"


def _load_state(proj_dir: Path) -> dict[str, Any]:
    sp = _state_path(proj_dir)
    if not sp.is_file():
        return {"version": 1, "chapters": {}, "history": []}
    try:
        data = json.loads(sp.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"version": 1, "chapters": {}, "history": []}
        data.setdefault("version", 1)
        data.setdefault("chapters", {})
        data.setdefault("history", [])
        return data
    except (json.JSONDecodeError, OSError):
        return {"version": 1, "chapters": {}, "history": []}


def _save_state(proj_dir: Path, state: dict[str, Any]) -> Path:
    sp = _state_path(proj_dir)
    sp.parent.mkdir(parents=True, exist_ok=True)
    tmp = sp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(sp)
    return sp


def _scan_written_chapters(proj_dir: Path, cfg: dict[str, Any], audit_mod: Any) -> dict[str, Any]:
    ch_dir = proj_dir / cfg["paths"].get("chaptersDir", "chuong")
    ch_glob = cfg["paths"].get("chapterGlob", "q*-c*.md")
    files = sorted(
        [p for p in ch_dir.glob(ch_glob) if p.is_file()],
        key=lambda p: audit_mod.chapter_sort_key(p, cfg),
    ) if ch_dir.is_dir() else []

    by_num: dict[int, Path] = {}
    for fp in files:
        n = audit_mod.detect_chapter_num(fp.name, cfg)
        if n > 0:
            by_num[n] = fp
    if not by_num:
        return {
            "writtenNums": set(),
            "lastWrittenNum": 0,
            "lastWrittenFile": None,
            "lastWrittenVol": 1,
            "nextUnwrittenNum": 1,
            "byNum": by_num,
        }
    last_num = max(by_num)
    last_path = by_num[last_num]
    last_vol = audit_mod.detect_volume(last_path.name, cfg)
    return {
        "writtenNums": set(by_num.keys()),
        "lastWrittenNum": last_num,
        "lastWrittenFile": last_path,
        "lastWrittenVol": last_vol,
        "nextUnwrittenNum": last_num + 1,
        "byNum": by_num,
    }


def _outline_sort_key(fp: Path) -> tuple[int, int, str]:
    m = OUTLINE_FILE_RE.search(fp.name)
    if m:
        return (int(m.group(1)), int(m.group(2)), fp.name.lower())
    return (999, 999, fp.name.lower())


def _parse_outline_file(fp: Path, batch_size: int = DEFAULT_BATCH_SIZE) -> dict[str, Any]:
    raw = fp.read_text(encoding="utf-8")
    lines = raw.splitlines()
    m_fn = OUTLINE_FILE_RE.search(fp.name)
    vol = int(m_fn.group(1)) if m_fn else 0
    hoi = int(m_fn.group(2)) if m_fn else 0

    # Thu thập vị trí từng dòng chương và heading `## ` / `### ` gần nhất
    ch_entries: list[dict[str, Any]] = []
    cur_h2 = ""
    cur_h3 = ""
    first_section_line = len(lines)

    for i, ln in enumerate(lines):
        if re.match(r"^##\s+", ln):
            cur_h2 = ln.strip()
            cur_h3 = ""
            if first_section_line == len(lines) and re.search(r"chặng|hồ\s*sơ|dàn\s*khung|phần|chương", ln, flags=re.I):
                first_section_line = i
        elif re.match(r"^###\s+", ln) and not CH_LINE_RE.match(ln):
            cur_h3 = ln.strip()
        m_ch = CH_LINE_RE.match(ln)
        if m_ch:
            num = int(m_ch.group("num1") or m_ch.group("num2"))
            if first_section_line == len(lines):
                first_section_line = i
            ch_entries.append({
                "num": num,
                "startIdx": i,
                "h2": cur_h2,
                "h3": cur_h3,
                "heading": cur_h3 or cur_h2 or f"## {fp.stem}",
                "titleLine": ln.strip(),
            })

    # Tính endIdx và text cho từng chương
    for k, ent in enumerate(ch_entries):
        s_idx = ent["startIdx"]
        e_idx = ch_entries[k + 1]["startIdx"] if (k + 1) < len(ch_entries) else len(lines)
        # Dừng sớm nếu gặp heading `## ` hoặc `---` giữa hai chương
        for j in range(s_idx + 1, e_idx):
            if re.match(r"^##\s+|^---\s*$", lines[j]):
                e_idx = j
                break
            if re.match(r"^###\s+", lines[j]) and not CH_LINE_RE.match(lines[j]):
                e_idx = j
                break
        block = "\n".join(lines[s_idx:e_idx]).strip()
        ent["endIdx"] = e_idx
        ent["text"] = block
        ent["hash"] = _canonical_chapter_hash(block)
        ent["markedDone"] = "ĐÃ VIẾT" in ent["titleLine"]

    header_text = "\n".join(lines[:first_section_line]).strip()

    # Gom chương thành các nhóm Chặng / Hồ Sơ; nếu nhóm > 8 chương không có tiêu đề con -> chia lô batch_size
    raw_groups: list[dict[str, Any]] = []
    for ent in ch_entries:
        if not raw_groups or raw_groups[-1]["heading"] != ent["heading"]:
            raw_groups.append({"heading": ent["heading"], "chapters": [ent]})
        else:
            raw_groups[-1]["chapters"].append(ent)

    sections: list[dict[str, Any]] = []
    for grp in raw_groups:
        chs = grp["chapters"]
        if len(chs) <= max(8, batch_size + 2):
            sections.append(grp)
        else:
            for off in range(0, len(chs), batch_size):
                sub = chs[off : off + batch_size]
                lo, hi = sub[0]["num"], sub[-1]["num"]
                sections.append({
                    "heading": f"{grp['heading']} (Lô Ch. {lo}–{hi})",
                    "chapters": sub,
                })

    all_nums = [e["num"] for e in ch_entries]
    return {
        "path": fp,
        "name": fp.name,
        "vol": vol,
        "hoi": hoi,
        "header": header_text,
        "chapters": ch_entries,
        "chapterMap": {e["num"]: e for e in ch_entries},
        "sections": sections,
        "minChapter": min(all_nums) if all_nums else 0,
        "maxChapter": max(all_nums) if all_nums else 0,
    }


def _parse_macro_roadmap(proj_dir: Path) -> list[dict[str, Any]]:
    """Đọc bảng lộ trình Hồi vĩ mô (ưu tiên `ke-hoach-tai-cau-truc*.md`, dự phòng `lo-trinh-cac-arc.md`)."""
    rows: list[dict[str, Any]] = []
    candidates = sorted(proj_dir.glob("ke-hoach-tai-cau-truc*.md")) + [proj_dir / "lo-trinh-cac-arc.md"]
    for fp in candidates:
        if not fp.is_file():
            continue
        txt = fp.read_text(encoding="utf-8")
        for ln in txt.splitlines():
            if not ln.strip().startswith("|"):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 4:
                continue
            m_qh = re.search(r"\bQ(\d+)\s*H(\d+)(?!\s*[–\-])", cells[0], flags=re.I)
            m_rng = re.search(r"(\d+)\s*[–\-]\s*(\d+)", cells[1])
            if not (m_qh and m_rng):
                continue
            vol, hoi = int(m_qh.group(1)), int(m_qh.group(2))
            start_ch, end_ch = int(m_rng.group(1)), int(m_rng.group(2))
            rows.append({
                "vol": vol,
                "hoi": hoi,
                "label": f"Q{vol} H{hoi}",
                "startChapter": start_ch,
                "endChapter": end_ch,
                "timeRange": cells[2] if len(cells) > 2 else "",
                "opponents": cells[3] if len(cells) > 3 else "",
                "corePlot": cells[4] if len(cells) > 4 else "",
                "mandatoryLoss": cells[5] if len(cells) > 5 else "",
                "rawRow": ln.strip(),
                "sourceFile": fp.name,
            })
        if rows:
            break
    rows.sort(key=lambda r: (r["startChapter"], r["vol"], r["hoi"]))
    return rows


def _extract_roadmap_notes_for_hoi(proj_dir: Path, vol: int, hoi: int) -> str:
    """Trích các dòng liên quan tới `Q<vol> H<hoi>` từ `lo-trinh-cac-arc.md` và `ke-hoach-tai-cau-truc*.md`."""
    chunks: list[str] = []
    pat_q = re.compile(rf"(?i)(?:quyển\s*{vol}\b|Q{vol}\b)")
    pat_h = re.compile(rf"(?i)(?:hồi\s*{hoi}\b|Q{vol}\s*H{hoi}\b)")

    for fp in [proj_dir / "lo-trinh-cac-arc.md", *sorted(proj_dir.glob("ke-hoach-tai-cau-truc*.md"))]:
        if not fp.is_file():
            continue
        lines = fp.read_text(encoding="utf-8").splitlines()
        in_vol = False
        grabbed: list[str] = []
        for idx, ln in enumerate(lines):
            if re.match(r"^#{2,4}\s+", ln):
                if pat_q.search(ln):
                    in_vol = True
                elif re.search(r"(?i)quyển\s*\d+", ln) and not pat_q.search(ln):
                    in_vol = False
            if pat_h.search(ln) and (in_vol or f"q{vol}" in ln.lower() or f"quyển {vol}" in ln.lower()):
                lo = max(0, idx - 1)
                hi = min(len(lines), idx + 6)
                snippet = "\n".join(lines[lo:hi]).strip()
                if snippet not in grabbed:
                    grabbed.append(snippet)
            if len("\n".join(grabbed)) > 4500:
                break
        if grabbed:
            chunks.append(f"### Trích dẫn từ `{fp.name}` cho Q{vol} H{hoi}\n" + "\n\n".join(grabbed))
    return "\n\n".join(chunks).strip()[:7000]


def _chapter_approval_status(state: dict[str, Any], outline_name: str, ch_num: int, cur_hash: str) -> str:
    rec = state.get("chapters", {}).get(str(ch_num))
    if not isinstance(rec, dict):
        return "UNAPPROVED"
    if rec.get("outlineFile") != outline_name:
        return "STALE"
    if rec.get("hash") != cur_hash:
        return "STALE"
    return "APPROVED"


def _fmt_ch_span(start: int, end: int | None) -> str:
    if not end:
        return f"Ch. {start}+"
    return f"Ch. {start}" if start == end else f"Ch. {start}–{end}"


def _parse_chapter_range_arg(spec: str) -> list[int]:
    nums: set[int] = set()
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part:
            continue
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                a, b = b, a
            nums.update(range(a, b + 1))
        elif part.isdigit():
            nums.add(int(part))
        else:
            raise ValueError(f"Định dạng `--chapters` không hợp lệ: `{part}` (dùng vd `186-190` hoặc `186,187`).")
    return sorted(nums)


def _compute_next_plan(
    proj_dir: Path,
    cfg: dict[str, Any],
    audit_mod: Any,
    *,
    advance: bool = False,
    scope: str = "chang",
    explicit_chapters: list[int] | None = None,
    force_new_hoi: bool = False,
) -> dict[str, Any]:
    written = _scan_written_chapters(proj_dir, cfg, audit_mod)
    state = _load_state(proj_dir)
    outline_files = sorted(proj_dir.glob("dan-khung-*.md"), key=_outline_sort_key)
    parsed_outlines = [_parse_outline_file(fp) for fp in outline_files]
    macro_rows = _parse_macro_roadmap(proj_dir)

    next_ch = written["nextUnwrittenNum"]
    written_nums = written["writtenNums"]

    # Xây dựng danh sách tất cả các Chặng còn chương chưa viết theo thứ tự tăng dần
    unwritten_units: list[dict[str, Any]] = []
    for ol in parsed_outlines:
        for sec in ol["sections"]:
            rem = [c for c in sec["chapters"] if c["num"] not in written_nums]
            if not rem:
                continue
            statuses = {c["num"]: _chapter_approval_status(state, ol["name"], c["num"], c["hash"]) for c in rem}
            approved_all = all(st == "APPROVED" for st in statuses.values())
            stale_nums = [n for n, st in statuses.items() if st == "STALE"]
            unwritten_units.append({
                "outline": ol,
                "outlineFile": ol["name"],
                "vol": ol["vol"],
                "hoi": ol["hoi"],
                "sectionHeading": sec["heading"],
                "chapters": rem,
                "chapterNums": [c["num"] for c in rem],
                "startChapter": rem[0]["num"],
                "endChapter": rem[-1]["num"],
                "approvedAll": approved_all,
                "staleChapters": stale_nums,
                "statuses": statuses,
            })

    # Xác định Hồi mới kế tiếp sau dàn khung cuối cùng (dùng khi hết dàn khung hoặc --new-hoi)
    max_outlined_ch = max((ol["maxChapter"] for ol in parsed_outlines), default=0)
    next_missing_ch = max(next_ch, max_outlined_ch + 1)

    def _build_new_hoi_target(start_num: int) -> dict[str, Any]:
        matched = None
        for r in macro_rows:
            if r["startChapter"] <= start_num <= r["endChapter"]:
                matched = r
                break
        if matched is None:
            for r in macro_rows:
                if r["startChapter"] >= start_num:
                    matched = r
                    break
        if matched:
            vol, hoi = matched["vol"], matched["hoi"]
            end_num = matched["endChapter"]
        else:
            last_ol = parsed_outlines[-1] if parsed_outlines else None
            vol = last_ol["vol"] if (last_ol and last_ol["vol"] > 0) else written["lastWrittenVol"]
            hoi = (last_ol["hoi"] + 1) if (last_ol and last_ol["hoi"] > 0) else 1
            end_num = None
        fname = f"dan-khung-q{vol}-hoi{hoi}.md"
        return {
            "outlineFile": fname,
            "isNewFile": not (proj_dir / fname).is_file(),
            "vol": vol,
            "hoi": hoi,
            "sectionHeading": f"Quyển {vol} · Hồi {hoi}",
            "startChapter": start_num,
            "endChapter": end_num,
            "chapterNums": list(range(start_num, end_num + 1)) if end_num else [],
            "staleChapters": [],
            "macroRow": matched,
        }

    base_info = {
        "novelTitle": cfg.get("novelTitle", proj_dir.name),
        "projectDir": str(proj_dir),
        "lastWrittenChapter": written["lastWrittenNum"],
        "lastWrittenFile": str(written["lastWrittenFile"].relative_to(proj_dir)).replace("\\", "/")
        if written["lastWrittenFile"]
        else None,
        "nextUnwrittenChapter": next_ch,
        "nextWriteTargetFile": f"chuong/q{written['lastWrittenVol']}-c{next_ch:02d}.md",
    }

    # Trường hợp ép lập Hồi mới (`--new-hoi`)
    if force_new_hoi:
        target = _build_new_hoi_target(next_missing_ch)
        return {
            **base_info,
            "mode": "DRAFT_NEW_HOI",
            "reason": f"Chế độ `--new-hoi`: lập dàn khung mới `{target['outlineFile']}` (bắt đầu từ Ch. {target['startChapter']}).",
            "target": target,
            "peekNext": None,
        }

    # Trường hợp chỉ định rõ `--chapters`
    if explicit_chapters:
        wanted = set(explicit_chapters)
        picked_ol = None
        picked_chs: list[dict[str, Any]] = []
        picked_heading = ""
        for ol in parsed_outlines:
            hits = [c for c in ol["chapters"] if c["num"] in wanted]
            if hits:
                picked_ol = ol
                picked_chs = hits
                picked_heading = hits[0]["heading"]
                break
        if not picked_ol:
            target = _build_new_hoi_target(min(explicit_chapters))
            return {
                **base_info,
                "mode": "DRAFT_NEW_HOI",
                "reason": f"Các chương {min(explicit_chapters)}–{max(explicit_chapters)} chưa có trong `dan-khung-*.md` -> lập Hồi mới `{target['outlineFile']}`.",
                "target": target,
                "peekNext": None,
            }
        stale = [
            c["num"]
            for c in picked_chs
            if _chapter_approval_status(state, picked_ol["name"], c["num"], c["hash"]) == "STALE"
        ]
        return {
            **base_info,
            "mode": "REVIEW_CHANG",
            "reason": f"Rà Dual-Gate theo chỉ định Ch. {picked_chs[0]['num']}–{picked_chs[-1]['num']} trong `{picked_ol['name']}`.",
            "target": {
                "outlineFile": picked_ol["name"],
                "isNewFile": False,
                "vol": picked_ol["vol"],
                "hoi": picked_ol["hoi"],
                "sectionHeading": picked_heading,
                "startChapter": picked_chs[0]["num"],
                "endChapter": picked_chs[-1]["num"],
                "chapterNums": [c["num"] for c in picked_chs],
                "staleChapters": stale,
                "macroRow": next(
                    (r for r in macro_rows if r["vol"] == picked_ol["vol"] and r["hoi"] == picked_ol["hoi"]),
                    None,
                ),
            },
            "peekNext": None,
        }

    # Tự động tìm đơn vị chứa `next_ch`
    first_unit = next((u for u in unwritten_units if next_ch in u["chapterNums"]), None)

    if first_unit is None:
        # `next_ch` chưa có trong bất kỳ `dan-khung-*.md` nào -> lập Hồi mới!
        target = _build_new_hoi_target(next_ch)
        return {
            **base_info,
            "mode": "DRAFT_NEW_HOI",
            "reason": f"Chương chưa viết kế tiếp (Ch. {next_ch}) chưa có trong bất kỳ `dan-khung-*.md` nào -> cần lập mới `{target['outlineFile']}`.",
            "target": target,
            "peekNext": None,
        }

    # Nếu scope == "hoi", gom toàn bộ chương chưa viết của cùng file dàn khung chứa `next_ch`
    if scope == "hoi":
        same_ol_units = [u for u in unwritten_units if u["outlineFile"] == first_unit["outlineFile"]]
        all_rem = [c for u in same_ol_units for c in u["chapters"]]
        all_approved = all(u["approvedAll"] for u in same_ol_units)
        all_stale = [n for u in same_ol_units for n in u["staleChapters"]]
        ol = first_unit["outline"]
        if all_approved and not advance:
            nxt_hoi = _build_new_hoi_target(ol["maxChapter"] + 1)
            return {
                **base_info,
                "mode": "READY_TO_WRITE",
                "reason": (
                    f"Toàn bộ phần chưa viết Ch. {all_rem[0]['num']}–{all_rem[-1]['num']} của `{ol['name']}` "
                    f"ĐÃ ĐẠT Dual-Gate APPROVE. Bước tiếp theo là VIẾT Chương {next_ch}."
                ),
                "approvedReadyRange": [all_rem[0]["num"], all_rem[-1]["num"]],
                "target": {
                    "outlineFile": ol["name"],
                    "isNewFile": False,
                    "vol": ol["vol"],
                    "hoi": ol["hoi"],
                    "sectionHeading": f"Toàn bộ phần còn lại của {ol['name']}",
                    "startChapter": all_rem[0]["num"],
                    "endChapter": all_rem[-1]["num"],
                    "chapterNums": [c["num"] for c in all_rem],
                    "staleChapters": [],
                    "macroRow": next((r for r in macro_rows if r["vol"] == ol["vol"] and r["hoi"] == ol["hoi"]), None),
                },
                "peekNext": {
                    "mode": "DRAFT_NEW_HOI",
                    "outlineFile": nxt_hoi["outlineFile"],
                    "startChapter": nxt_hoi["startChapter"],
                    "endChapter": nxt_hoi["endChapter"],
                },
            }
        if all_approved and advance:
            target = _build_new_hoi_target(ol["maxChapter"] + 1)
            return {
                **base_info,
                "mode": "DRAFT_NEW_HOI",
                "reason": f"Đã duyệt hết `{ol['name']}` và truyền `--advance` -> lập trước `{target['outlineFile']}`.",
                "target": target,
                "peekNext": None,
            }
        return {
            **base_info,
            "mode": "REVIEW_CHANG",
            "reason": f"Rà toàn bộ phần chưa viết Ch. {all_rem[0]['num']}–{all_rem[-1]['num']} của `{ol['name']}`.",
            "target": {
                "outlineFile": ol["name"],
                "isNewFile": False,
                "vol": ol["vol"],
                "hoi": ol["hoi"],
                "sectionHeading": f"Toàn bộ phần còn lại của {ol['name']}",
                "startChapter": all_rem[0]["num"],
                "endChapter": all_rem[-1]["num"],
                "chapterNums": [c["num"] for c in all_rem],
                "staleChapters": all_stale,
                "macroRow": next((r for r in macro_rows if r["vol"] == ol["vol"] and r["hoi"] == ol["hoi"]), None),
            },
            "peekNext": None,
        }

    # Chế độ mặc định `scope == "chang"`
    idx_first = unwritten_units.index(first_unit)
    if first_unit["approvedAll"] and not advance:
        # Chặng ngay trước mặt ĐÃ DUYỆT -> báo sẵn sàng viết tiếp, đồng thời gợi ý Chặng chưa duyệt tiếp theo
        next_unapproved = next((u for u in unwritten_units[idx_first + 1 :] if not u["approvedAll"]), None)
        peek = (
            {
                "mode": "REVIEW_CHANG",
                "outlineFile": next_unapproved["outlineFile"],
                "sectionHeading": next_unapproved["sectionHeading"],
                "startChapter": next_unapproved["startChapter"],
                "endChapter": next_unapproved["endChapter"],
            }
            if next_unapproved
            else {
                "mode": "DRAFT_NEW_HOI",
                "outlineFile": _build_new_hoi_target(next_missing_ch)["outlineFile"],
                "startChapter": next_missing_ch,
            }
        )
        return {
            **base_info,
            "mode": "READY_TO_WRITE",
            "reason": (
                f"Chặng sắp viết Ch. {first_unit['startChapter']}–{first_unit['endChapter']} ({first_unit['outlineFile']}) "
                f"ĐÃ ĐẠT Dual-Gate APPROVE và chưa bị sửa đổi. Bước tiếp theo là VIẾT Chương {next_ch} "
                f"(hoặc chạy kèm `--advance` nếu muốn rà gối đầu Chặng kế)."
            ),
            "approvedReadyRange": [first_unit["startChapter"], first_unit["endChapter"]],
            "target": {
                "outlineFile": first_unit["outlineFile"],
                "isNewFile": False,
                "vol": first_unit["vol"],
                "hoi": first_unit["hoi"],
                "sectionHeading": first_unit["sectionHeading"],
                "startChapter": first_unit["startChapter"],
                "endChapter": first_unit["endChapter"],
                "chapterNums": first_unit["chapterNums"],
                "staleChapters": [],
                "macroRow": next(
                    (r for r in macro_rows if r["vol"] == first_unit["vol"] and r["hoi"] == first_unit["hoi"]),
                    None,
                ),
            },
            "peekNext": peek,
        }

    # Chọn Chặng chưa duyệt đầu tiên (nếu `advance=True` và Chặng đầu đã duyệt thì nhảy sang Chặng chưa duyệt kế tiếp)
    chosen = next((u for u in unwritten_units[idx_first:] if not u["approvedAll"]), None)
    if chosen is None:
        # Mọi Chặng hiện có đều đã duyệt và user truyền `--advance` -> lập Hồi mới!
        target = _build_new_hoi_target(next_missing_ch)
        return {
            **base_info,
            "mode": "DRAFT_NEW_HOI",
            "reason": f"Tất cả các Chặng chưa viết hiện có đã duyệt Dual-Gate (`--advance`) -> lập mới `{target['outlineFile']}`.",
            "target": target,
            "peekNext": None,
        }

    chosen_idx = unwritten_units.index(chosen)
    nxt_after = unwritten_units[chosen_idx + 1] if (chosen_idx + 1) < len(unwritten_units) else None
    peek = (
        {
            "mode": "REVIEW_CHANG",
            "outlineFile": nxt_after["outlineFile"],
            "sectionHeading": nxt_after["sectionHeading"],
            "startChapter": nxt_after["startChapter"],
            "endChapter": nxt_after["endChapter"],
        }
        if nxt_after
        else {
            "mode": "DRAFT_NEW_HOI",
            "outlineFile": _build_new_hoi_target(next_missing_ch)["outlineFile"],
            "startChapter": next_missing_ch,
        }
    )

    stale_note = f" (có chương bị sửa sau lần duyệt trước: {chosen['staleChapters']})" if chosen["staleChapters"] else ""
    return {
        **base_info,
        "mode": "REVIEW_CHANG",
        "reason": (
            f"Đã viết tới Ch. {written['lastWrittenNum']}. Cần Dual-Gate rà Chặng kế tiếp: "
            f"Ch. {chosen['startChapter']}–{chosen['endChapter']} trong `{chosen['outlineFile']}`{stale_note}."
        ),
        "target": {
            "outlineFile": chosen["outlineFile"],
            "isNewFile": False,
            "vol": chosen["vol"],
            "hoi": chosen["hoi"],
            "sectionHeading": chosen["sectionHeading"],
            "startChapter": chosen["startChapter"],
            "endChapter": chosen["endChapter"],
            "chapterNums": chosen["chapterNums"],
            "staleChapters": chosen["staleChapters"],
            "macroRow": next(
                (r for r in macro_rows if r["vol"] == chosen["vol"] and r["hoi"] == chosen["hoi"]),
                None,
            ),
        },
        "peekNext": peek,
    }


def _extract_compact_ledger(proj_dir: Path, cfg: dict[str, Any], audit_mod: Any, max_chars: int = 4500) -> str:
    """Trích gọn trạng thái hiện tại, Trigger OPEN (3B) và Phục bút mở từ `so-cai-nhat-quan.md`."""
    ledger_path = proj_dir / cfg["paths"].get("ledger", "so-cai-nhat-quan.md")
    if not ledger_path.is_file():
        return "(Không tìm thấy `so-cai-nhat-quan.md`)"
    lines = ledger_path.read_text(encoding="utf-8").splitlines()
    parts: list[str] = []

    # 1. Các mục trạng thái chính (Section 1 / 2) — lấy gọn phần đầu và các dòng không CLOSED
    sec1 = audit_mod._extract_md_section(lines, r"^##\s+1\.")
    if sec1:
        kept = [ln for ln in sec1.splitlines() if "CLOSED" not in ln.upper()]
        parts.append("\n".join(kept[:45]))

    # 2. Bảng Trigger Phe Phái (3B) — luôn giữ đủ dòng OPEN
    trig_sec, active_trigs = audit_mod._extract_active_triggers(lines)
    if active_trigs:
        trig_lines = ["### Trigger Phe Phái Đang OPEN (### 3B)"]
        for t in active_trigs:
            trig_lines.append(f"- `{t['code']}` ({t['faction']}): Trigger={t['trigger']} -> Hệ quả={t['consequence']}")
        parts.append("\n".join(trig_lines))
    elif trig_sec:
        parts.append("### Trigger Phe Phái (### 3B)\n- (Không có mã OPEN)")

    # 3. Sổ Phục Bút / Dây nối đang mở (lọc dòng chưa trả)
    for pat in (r"^##\s+.*phục\s*bút", r"^###\s+.*phục\s*bút", r"^##\s+.*thế\s*lực"):
        sec = audit_mod._extract_md_section(lines, pat)
        if sec:
            open_lines = [
                ln for ln in sec.splitlines()
                if not re.search(r"(?i)CLOSED|ĐÃ\s*TRẢ|ĐÃ\s*KHÉP|ĐÃ\s*XONG", ln)
            ]
            if open_lines:
                parts.append("\n".join(open_lines[:35]))

    out = "\n\n".join(p for p in parts if p.strip()).strip()
    if len(out) > max_chars:
        out = out[: max_chars - 60].rstrip() + "\n...(đã nén gọn; Grep `so-cai-nhat-quan.md` nếu cần chi tiết)"
    return out


def _format_config_locks(cfg: dict[str, Any], target_vol: int) -> str:
    lines: list[str] = []
    lore_map = cfg.get("loreLeaksByVolume") or {}
    lore_list = lore_map.get(str(target_vol)) or lore_map.get(target_vol) or []
    if lore_list:
        lines.append(f"- **Từ cấm lộ sớm Quyển {target_vol} (`loreLeaksByVolume`):** " + ", ".join(f"`{x}`" for x in lore_list[:40]))
    guards = cfg.get("knowledgeGuards") or []
    if guards:
        lines.append("- **Rào chắn tri thức POV (`knowledgeGuards`):**")
        for g in guards[:15]:
            if isinstance(g, dict):
                lbl = g.get("label") or g.get("character") or g.get("id") or "Guard"
                reason = g.get("reason") or g.get("description") or g.get("pattern") or ""
                lines.append(f"  - `{lbl}`: {reason}")
    traits = cfg.get("immutableTraits") or []
    if traits:
        lines.append("- **Ngoại hình bất biến (`immutableTraits`):** " + "; ".join(
            f"{t.get('character')}: {t.get('reason')}" for t in traits[:15] if isinstance(t, dict)
        ))
    wr = cfg.get("worldRules") or {}
    if wr:
        lines.append(f"- **Luật thế giới (`worldRules`):** maxDayPerMonth={wr.get('maxDayPerMonth', 31)}, currency={wr.get('currencyHint', '(xem config)')}")
    ln_cfg = cfg.get("length") or {}
    if ln_cfg:
        lines.append(f"- **Độ dài chương:** {ln_cfg.get('minWords', 2000)}–{ln_cfg.get('maxWords', 3500)} chữ")
    return "\n".join(lines).strip()


def _compact_header_for_neon(header_text: str, max_chars: int = 3200) -> str:
    if not header_text.strip():
        return ""
    if len(header_text) <= max_chars:
        return header_text.strip()
    # Giữ tiêu đề + các gạch đầu dòng ngắn/khóa quan trọng, cắt gọn đoạn tóm tắt Chặng dài
    kept: list[str] = []
    total = 0
    for ln in header_text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if len(s) > 380:
            s = s[:360].rstrip() + "…"
        if total + len(s) + 1 > max_chars:
            break
        kept.append(s)
        total += len(s) + 1
    return "\n".join(kept)


def _split_draft_into_chunks(draft_text: str, max_chunk_chars: int) -> list[tuple[str, str]]:
    """Tách văn bản nháp dàn khung thành các lô nhỏ để mỗi prompt gửi `agy.exe` luôn <= 26.000 ký tự."""
    text = draft_text.strip()
    if len(text) <= max_chunk_chars:
        return [("Toàn cụm", text)]

    # Ưu tiên tách theo `## ` (Chặng / Hồ sơ)
    parts = re.split(r"(?m)(?=^##\s+)", text)
    header_prefix = ""
    sec_blocks: list[tuple[str, str]] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        first = p.splitlines()[0].strip()
        if first.startswith("## "):
            sec_blocks.append((first[3:].strip()[:70], p))
        else:
            header_prefix = _compact_header_for_neon(p, max_chars=2400)

    if not sec_blocks:
        sec_blocks = [("Cụm nháp", text)]

    chunks: list[tuple[str, str]] = []
    for label, blk in sec_blocks:
        full_blk = f"{header_prefix}\n\n{blk}".strip() if header_prefix else blk
        if len(full_blk) <= max_chunk_chars:
            chunks.append((label, full_blk))
            continue
        # Nếu 1 Chặng đơn lẻ vẫn vượt ngưỡng -> cắt theo từng chương (nhóm 3-4 chương)
        ch_lines = blk.splitlines()
        sec_head = ch_lines[0] if ch_lines and ch_lines[0].startswith("## ") else ""
        ch_starts = [i for i, l in enumerate(ch_lines) if CH_LINE_RE.match(l)]
        if not ch_starts:
            chunks.append((label, full_blk[:max_chunk_chars]))
            continue
        ch_blocks: list[str] = []
        for idx, s_i in enumerate(ch_starts):
            e_i = ch_starts[idx + 1] if (idx + 1) < len(ch_starts) else len(ch_lines)
            ch_blocks.append("\n".join(ch_lines[s_i:e_i]).strip())
        cur_buf = [header_prefix, sec_head] if header_prefix else [sec_head]
        cur_len = sum(len(x) + 2 for x in cur_buf if x)
        part_idx = 1
        for cb in ch_blocks:
            if cur_len + len(cb) + 2 > max_chunk_chars and len(cur_buf) > 2:
                chunks.append((f"{label} (nhóm {part_idx})", "\n\n".join(x for x in cur_buf if x)))
                part_idx += 1
                cur_buf = [header_prefix, sec_head] if header_prefix else [sec_head]
                cur_len = sum(len(x) + 2 for x in cur_buf if x)
            cur_buf.append(cb)
            cur_len += len(cb) + 2
        if len(cur_buf) > (2 if header_prefix else 1):
            chunks.append((f"{label} (nhóm {part_idx})", "\n\n".join(x for x in cur_buf if x)))
    return chunks


def _build_neon_critique_prompt(
    *,
    novel_title: str,
    round_num: int,
    chunk_label: str,
    draft_chunk: str,
    prev_ending: str,
    prev_delta: str,
    compact_state: str,
    lore_locks: str,
    fable_notes: str = "",
) -> str:
    round_block = ""
    if round_num >= 2 and fable_notes.strip():
        round_block = f"""
## PHẢN HỒI PHÂN XỬ TỪ KIẾN TRÚC SƯ (FABLE — VÒNG {round_num})
(Luật phân xử: những điểm về Canon / Mốc lịch / Tồn kho / Khóa POV mà Fable giữ nguyên có dẫn chứng là ĐÃ CHỐT, không tranh cãi lại. Chỉ đánh giá xem các điểm về độ dày beat, nhịp cảnh, khoảng thở diễn xuất, mạch nối cảm xúc và sạn vật lý/hạ trí đã được giải quyết thỏa đáng chưa.)
{fable_notes.strip()[:4000]}
"""

    return f"""Bạn là **Tác Giả Cầm Bút** sắp trực tiếp viết văn xuôi cho bộ tiểu thuyết 《{novel_title}》.
Kiến trúc sư cốt truyện (Claude Fable) vừa gửi bản dàn khung bên dưới ({chunk_label}) để bạn **phản biện ngược (Vòng {round_num}/2)** TRƯỚC KHI khóa cốt và bắt tay vào viết.

NGUYÊN TẮC CỨNG:
- Cấm khen xã giao, cấm gật đầu cho qua. Tìm lỗi thật để khi viết không bị đứt mạch, quá tải beat hay tái phát mùi AI.
- KHÔNG gọi bất kỳ công cụ nào (không đọc/ghi/liệt kê file, không chạy lệnh). Chỉ dùng dữ liệu trong prompt này.
- KHÔNG viết lại cả dàn khung và KHÔNG viết văn mẫu/thoại mẫu.

SOI ĐÚNG 4 TRỤC SỞ TRƯỜNG CỦA NGƯỜI VIẾT:
1. **Mạch nối & Tâm lý từ chương ngay trước:** Có lệch vị trí, thời gian, chấn thương, cảm xúc hay động cơ nối từ 5 đoạn cuối chương trước không?
2. **Độ dày Beat & Nhịp cảnh (Chống tua nhanh / Mùi AI):** Có chương nào nhồi quá nhiều sự kiện/trận đánh khiến viết 2.000–3.500 chữ chắc chắn bị tua nhanh, hoặc chương nào quá rỗng phải câu chữ không? Đề xuất gọt beat hoặc tách chương cụ thể nếu có.
3. **Độ mở diễn xuất (Chống cứng kiểu kỹ sư):** Dàn khung có gài sẵn thoại mẫu, câu triết lý/răn đời, hay chỉ đạo cử chỉ vi mô làm bó tay lúc viết không?
4. **Tính thực chiến & Nhân vật (Zero Idiot-Ball):** Khi bung thành cảnh thật, có sạn vật lý/không gian, hành động gượng ép, nhân vật tự nhiên hạ trí, hay để nhân vật biết điều vượt ranh giới POV không?
{round_block}
## NGỮ CẢNH NỐI TỪ CHƯƠNG ĐÃ VIẾT GẦN NHẤT
### 5 đoạn cuối chương gần nhất
{prev_ending or '(chưa có chương trước)'}

### Continuity Delta chương gần nhất
{prev_delta or '(không có)'}

### Trạng thái Sổ Cái hiện tại (tóm lược)
{compact_state}

### Ràng buộc Quyển hiện tại
{lore_locks}

---
## BẢN DÀN KHUNG CẦN PHẢN BIỆN ({chunk_label})
{draft_chunk}

---
## ĐỊNH DẠNG TRẢ LỜI BẮT BUỘC
Trình bày ngắn gọn, đi thẳng vào từng chương có vấn đề theo đúng khung sau:

### NHẬN XÉT THEO 4 TRỤC
- (Ghi từng lỗi cụ thể theo mẫu: `- [Ch. N | Mạch nối / Quá tải beat / Bó diễn xuất / Thực chiến-POV] Vấn đề: ... -> Đề xuất sửa: ...`. Nếu một trục sạch hoàn toàn, ghi `- (Đạt)`.)

### KẾT LUẬN
Dòng cuối cùng BẮT BUỘC là đúng 1 trong 2 chuỗi nguyên văn sau (không thêm ký tự trang trí xung quanh):
VERDICT: APPROVE
hoặc
VERDICT: REVISE
"""


def _call_agy_neon(
    *,
    agy_bin: Path,
    model: str,
    prompt: str,
    timeout_sec: int,
    jsonl_out: Path,
) -> tuple[bool, str, str]:
    """Gọi `agy.exe` trong thư mục tạm trống, kiểm tra 0-tool-call và parse response."""
    if len(prompt) > 30000:
        return False, "", f"Prompt dài {len(prompt)} ký tự (> 30.000, vượt ngưỡng an toàn CLI Windows)."

    cmd = [
        str(agy_bin),
        "--model",
        model,
        "--disable-slash-commands",
        "--print-timeout",
        f"{max(60, timeout_sec - 60)}s",
        "--output-format",
        "stream-json",
        "-p",
        prompt,
    ]
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"

    for attempt in (1, 2):
        with tempfile.TemporaryDirectory(prefix="dual_gate_neon_") as tmpdir:
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_sec,
                    env=env,
                )
            except subprocess.TimeoutExpired:
                if attempt == 1:
                    continue
                return False, "", f"Hết thời gian chờ ({timeout_sec}s) khi gọi {model}."

        jsonl_out.write_text(proc.stdout or "", encoding="utf-8", newline="\n")
        used_tools: list[str] = []
        final_status = ""
        final_resp = ""
        for raw_ln in (proc.stdout or "").splitlines():
            s = raw_ln.strip()
            if not s or not s.startswith("{"):
                continue
            try:
                ev = json.loads(s)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "step_update" and ev.get("tool_name"):
                used_tools.append(str(ev.get("tool_name")))
            if ev.get("type") == "result":
                final_status = str(ev.get("status") or "")
                final_resp = str(ev.get("response") or "")

        if used_tools:
            if attempt == 1:
                continue
            return False, "", f"Neon đã gọi công cụ bị cấm ({', '.join(sorted(set(used_tools)))})."
        if final_status == "SUCCESS" and final_resp.strip():
            return True, final_resp.strip(), ""
        err_msg = (proc.stderr or "").strip()[:300] or f"rc={proc.returncode}, status={final_status!r}"
        if attempt == 2:
            return False, "", f"Gọi {model} thất bại sau 2 lượt: {err_msg}"
    return False, "", "Lỗi không xác định khi gọi agy."


def _parse_verdict(resp_text: str) -> str:
    matches = re.findall(r"(?im)^\s*(?:\*\*)?VERDICT\s*:\s*(APPROVE|REVISE)(?:\*\*)?\s*$", resp_text)
    if matches:
        return matches[-1].upper()
    # Dự phòng nếu model bọc inline cuối bài
    tail = resp_text[-400:]
    m = re.search(r"(?i)VERDICT\s*:\s*(APPROVE|REVISE)", tail)
    return m.group(1).upper() if m else "REVISE"


def cmd_next(args: argparse.Namespace) -> int:
    proj_dir = _resolve_project(args.project)
    audit_mod = _load_audit_mod()
    cfg, _ = audit_mod.load_config(proj_dir)
    explicit = _parse_chapter_range_arg(args.chapters) if args.chapters else None
    plan = _compute_next_plan(
        proj_dir,
        cfg,
        audit_mod,
        advance=args.advance,
        scope=args.scope,
        explicit_chapters=explicit,
        force_new_hoi=args.new_hoi,
    )
    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    t = plan["target"]
    ch_span = _fmt_ch_span(t["startChapter"], t.get("endChapter"))
    print(f"=== DUAL-GATE AUTO-NEXT | 《{plan['novelTitle']}》 ===")
    print(f"- Chương đã viết mới nhất : Ch. {plan['lastWrittenChapter']} ({plan['lastWrittenFile'] or 'chưa có'})")
    print(f"- Chương chưa viết kế tiếp: Ch. {plan['nextUnwrittenChapter']} ({plan['nextWriteTargetFile']})")
    print(f"- Bước kế tiếp (MODE)     : {plan['mode']}")
    print(f"- Lý do                   : {plan['reason']}")
    print(f"- Mục tiêu                : {t['outlineFile']} | {t['sectionHeading']} | {ch_span}")
    if t.get("staleChapters"):
        print(f"- Cảnh báo STALE          : Ch. {t['staleChapters']} đã bị sửa sau lần duyệt trước")
    if plan.get("peekNext"):
        p = plan["peekNext"]
        print(f"- Sau đó sẽ tới           : {p.get('mode')} · {p.get('outlineFile')} ({_fmt_ch_span(p.get('startChapter', 0), p.get('endChapter'))})")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    proj_dir = _resolve_project(args.project)
    audit_mod = _load_audit_mod()
    cfg, _ = audit_mod.load_config(proj_dir)
    explicit = _parse_chapter_range_arg(args.chapters) if args.chapters else None
    plan = _compute_next_plan(
        proj_dir,
        cfg,
        audit_mod,
        advance=args.advance,
        scope=args.scope,
        explicit_chapters=explicit,
        force_new_hoi=args.new_hoi,
    )
    t = plan["target"]
    written = _scan_written_chapters(proj_dir, cfg, audit_mod)

    # 5 đoạn cuối & Delta của chương đã viết mới nhất
    prev_ending = ""
    prev_delta = ""
    if written["lastWrittenFile"] and written["lastWrittenFile"].is_file():
        raw_prev = written["lastWrittenFile"].read_text(encoding="utf-8")
        prev_ending = _last_n_paragraphs(raw_prev, 5)
        _, prev_delta = _split_body_delta(raw_prev)

    compact_ledger = _extract_compact_ledger(proj_dir, cfg, audit_mod, max_chars=5000)
    locks_md = _format_config_locks(cfg, t["vol"] or written["lastWrittenVol"])
    g14_errs, g14_warns, g14_cnt = audit_mod.run_outline_audit(proj_dir, cfg)
    g14_lines = [f"- Đã quét {g14_cnt} tệp dàn khung/lộ trình: **{len(g14_errs)} lỗi đỏ · {len(g14_warns)} cảnh báo**."]
    for e in g14_errs[:15]:
        g14_lines.append(f"  - LỖI: {e}")
    for w in g14_warns[:10]:
        g14_lines.append(f"  - WARN: {w}")

    target_body_md = ""
    draft_to_emit = ""

    if plan["mode"] in ("REVIEW_CHANG", "READY_TO_WRITE"):
        ol_path = proj_dir / t["outlineFile"]
        ol = _parse_outline_file(ol_path)
        wanted = set(t["chapterNums"])
        anchor_num = t["startChapter"] - 1
        anchor_blk = ol["chapterMap"].get(anchor_num, {}).get("text", "")
        target_blocks = [c["text"] for c in ol["chapters"] if c["num"] in wanted]
        draft_to_emit = f"{t['sectionHeading']}\n\n" + "\n\n".join(target_blocks)
        target_body_md = (
            f"### Kỷ luật đầu Hồi (`{ol['name']}`)\n{ol['header']}\n\n"
            + (f"### Neo liền trước (Ch. {anchor_num} — ĐÃ VIẾT, chỉ để đối chiếu nối mạch)\n{anchor_blk}\n\n" if anchor_blk else "")
            + f"### Cụm dàn khung mục tiêu ({t['sectionHeading']} · Ch. {t['startChapter']}–{t['endChapter']})\n"
            + "\n\n".join(target_blocks)
        )
    else:
        # DRAFT_NEW_HOI
        tpl = TEMPLATE_OUTLINE.read_text(encoding="utf-8") if TEMPLATE_OUTLINE.is_file() else "(Không tìm thấy mẫu `mau/dan-khung-hoi.md`)"
        macro_row = t.get("macroRow")
        macro_md = macro_row["rawRow"] if macro_row else "(Không có dòng bảng vĩ mô khớp — tra `lo-trinh-cac-arc.md`)"
        roadmap_excerpt = _extract_roadmap_notes_for_hoi(proj_dir, t["vol"], t["hoi"])
        outline_files = sorted(proj_dir.glob("dan-khung-*.md"), key=_outline_sort_key)
        prev_tail_md = ""
        if outline_files:
            prev_ol = _parse_outline_file(outline_files[-1])
            last_sec = prev_ol["sections"][-1] if prev_ol["sections"] else None
            if last_sec:
                prev_tail_md = (
                    f"### Neo cuối Hồi trước (`{prev_ol['name']}` · {last_sec['heading']})\n"
                    + "\n\n".join(c["text"] for c in last_sec["chapters"][-3:])
                )
        target_body_md = (
            f"### Khung vĩ mô mục tiêu (`Q{t['vol']} H{t['hoi']}` · Ch. {t['startChapter']}–{t.get('endChapter') or '?'})\n"
            f"{macro_md}\n\n"
            + (f"{roadmap_excerpt}\n\n" if roadmap_excerpt else "")
            + (f"{prev_tail_md}\n\n" if prev_tail_md else "")
            + f"### Mẫu chuẩn bắt buộc (`mau/dan-khung-hoi.md`)\n```markdown\n{tpl}\n```"
        )

    macro_summary = t["macroRow"]["rawRow"] if t.get("macroRow") else "(không có)"
    pack_md = f"""# GÓI NGỮ CẢNH DUAL-GATE DÀN KHUNG — 《{plan['novelTitle']}》

- **MODE:** `{plan['mode']}`
- **Lý do:** {plan['reason']}
- **Đã viết mới nhất:** Ch. {plan['lastWrittenChapter']} (`{plan['lastWrittenFile']}`)
- **Chưa viết kế tiếp:** Ch. {plan['nextUnwrittenChapter']} (`{plan['nextWriteTargetFile']}`)
- **Tệp dàn khung mục tiêu:** `{t['outlineFile']}` ({'TẠO MỚI' if t.get('isNewFile') else 'RÀ / CẬP NHẬT'})
- **Phạm vi chương:** `Ch. {t['startChapter']}–{t.get('endChapter') or '?'}` ({t['sectionHeading']})
- **Dòng khung vĩ mô:** {macro_summary}

---
## 1. Mạch Nối Từ Chương Đã Viết Mới Nhất (Ch. {plan['lastWrittenChapter']})
### 5 đoạn cuối
{prev_ending or '(chưa có)'}

### Continuity Delta mới nhất
{prev_delta or '(không có)'}

---
## 2. Trạng Thái Sổ Cái Hiện Tại (Nén Gọn)
{compact_ledger}

---
## 3. Khóa Canon, Lore & Rào Chắn Quyển {t['vol'] or written['lastWrittenVol']}
{locks_md}

---
## 4. Trạng Thái Cổng 14 Hiện Tại (`--audit-outline`)
{chr(10).join(g14_lines)}

---
## 5. Nội Dung Mục Tiêu Cho Fable
{target_body_md}
"""

    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(pack_md, encoding="utf-8", newline="\n")
    if args.emit_draft and draft_to_emit:
        dp = Path(args.emit_draft)
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_text(draft_to_emit + "\n", encoding="utf-8", newline="\n")

    if args.json:
        print(json.dumps({
            "plan": plan,
            "packPath": str(Path(args.out).resolve()) if args.out else None,
            "draftPath": str(Path(args.emit_draft).resolve()) if (args.emit_draft and draft_to_emit) else None,
            "packChars": len(pack_md),
        }, ensure_ascii=False, indent=2))
    elif args.out:
        print(f"[OK] Đã xuất gói Dual-Gate ({len(pack_md):,} ký tự) -> {args.out}")
        if args.emit_draft and draft_to_emit:
            print(f"[OK] Đã xuất bản nháp cụm hiện tại -> {args.emit_draft}")
    else:
        print(pack_md)
    return 0


def cmd_critique(args: argparse.Namespace) -> int:
    proj_dir = _resolve_project(args.project)
    audit_mod = _load_audit_mod()
    cfg, _ = audit_mod.load_config(proj_dir)
    agy_bin = _resolve_agy_bin(args.agy_bin)

    draft_path = Path(args.draft)
    if not draft_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy tệp nháp dàn khung: `{draft_path}`")
    draft_text = draft_path.read_text(encoding="utf-8").strip()
    if len(draft_text) < 200:
        raise ValueError(f"Tệp nháp quá ngắn ({len(draft_text)} ký tự): `{draft_path}`")

    fable_notes = ""
    if args.fable_notes:
        fn_p = Path(args.fable_notes)
        fable_notes = fn_p.read_text(encoding="utf-8").strip() if fn_p.is_file() else args.fable_notes.strip()

    written = _scan_written_chapters(proj_dir, cfg, audit_mod)
    prev_ending = ""
    prev_delta = ""
    if written["lastWrittenFile"] and written["lastWrittenFile"].is_file():
        raw_prev = written["lastWrittenFile"].read_text(encoding="utf-8")
        prev_ending = _last_n_paragraphs(raw_prev, 5)[:2600]
        _, prev_delta = _split_body_delta(raw_prev)
        prev_delta = prev_delta[:1800]

    compact_state = _extract_compact_ledger(proj_dir, cfg, audit_mod, max_chars=2400)
    target_vol = args.volume if args.volume else written["lastWrittenVol"]
    lore_locks = _format_config_locks(cfg, target_vol)[:1600]

    # Tính ngân sách ký tự còn lại cho phần draft mỗi lô để tổng prompt luôn <= MAX_AGY_PROMPT_CHARS
    overhead = (
        2200
        + len(prev_ending)
        + len(prev_delta)
        + len(compact_state)
        + len(lore_locks)
        + min(len(fable_notes), 4000)
    )
    max_chunk_chars = max(6000, MAX_AGY_PROMPT_CHARS - overhead)
    chunks = _split_draft_into_chunks(draft_text, max_chunk_chars=max_chunk_chars)

    out_dir = Path(args.out_dir) if args.out_dir else Path(tempfile.mkdtemp(prefix="dual_gate_critique_"))
    out_dir.mkdir(parents=True, exist_ok=True)

    def _run_chunk(idx: int, label: str, blk: str) -> dict[str, Any]:
        prompt = _build_neon_critique_prompt(
            novel_title=cfg.get("novelTitle", proj_dir.name),
            round_num=args.round,
            chunk_label=label,
            draft_chunk=blk,
            prev_ending=prev_ending,
            prev_delta=prev_delta,
            compact_state=compact_state,
            lore_locks=lore_locks,
            fable_notes=fable_notes,
        )
        p_file = out_dir / f"neon-r{args.round}-part{idx:02d}-prompt.txt"
        j_file = out_dir / f"neon-r{args.round}-part{idx:02d}.jsonl"
        r_file = out_dir / f"neon-r{args.round}-part{idx:02d}-response.md"
        p_file.write_text(prompt, encoding="utf-8", newline="\n")

        ok, resp, err = _call_agy_neon(
            agy_bin=agy_bin,
            model=args.model,
            prompt=prompt,
            timeout_sec=args.timeout,
            jsonl_out=j_file,
        )
        if not ok:
            return {
                "part": idx,
                "label": label,
                "ok": False,
                "verdict": "ERROR",
                "error": err,
                "promptChars": len(prompt),
                "jsonlFile": str(j_file),
            }
        r_file.write_text(resp + "\n", encoding="utf-8", newline="\n")
        verdict = _parse_verdict(resp)
        return {
            "part": idx,
            "label": label,
            "ok": True,
            "verdict": verdict,
            "response": resp,
            "promptChars": len(prompt),
            "responseFile": str(r_file),
            "jsonlFile": str(j_file),
        }

    results: list[dict[str, Any]] = []
    workers = min(max(1, args.max_workers), len(chunks))
    if workers == 1:
        for idx, (label, blk) in enumerate(chunks, start=1):
            results.append(_run_chunk(idx, label, blk))
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_run_chunk, idx, label, blk) for idx, (label, blk) in enumerate(chunks, start=1)]
            for fut in concurrent.futures.as_completed(futs):
                results.append(fut.result())
        results.sort(key=lambda r: r["part"])

    has_error = any(not r["ok"] for r in results)
    all_approve = (not has_error) and all(r["verdict"] == "APPROVE" for r in results)
    overall = "ERROR" if has_error else ("APPROVE" if all_approve else "REVISE")

    combined_md = "\n\n---\n\n".join(
        f"## Lô {r['part']}: {r['label']} — VERDICT: {r['verdict']}\n\n"
        + (r.get("response") or f"LỖI: {r.get('error')}")
        for r in results
    )
    summary_file = out_dir / f"neon-r{args.round}-combined.md"
    summary_file.write_text(combined_md + "\n", encoding="utf-8", newline="\n")

    payload = {
        "round": args.round,
        "model": args.model,
        "chunks": len(chunks),
        "verdict": overall,
        "combinedFile": str(summary_file),
        "parts": [
            {k: v for k, v in r.items() if k != "response"}
            for r in results
        ],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"=== NEON XHIGH CRITIQUE | Vòng {args.round} | {len(chunks)} lô | OVERALL: {overall} ===")
        print(combined_md)
        print(f"\n[LOG] Lưu tại: {summary_file}")
    return 0 if overall != "ERROR" else 2


def cmd_approve(args: argparse.Namespace) -> int:
    proj_dir = _resolve_project(args.project)
    audit_mod = _load_audit_mod()
    cfg, _ = audit_mod.load_config(proj_dir)

    # 1. Cổng 14 bắt buộc sạch lỗi đỏ trước khi khóa duyệt
    g14_errs, g14_warns, g14_cnt = audit_mod.run_outline_audit(proj_dir, cfg)
    if g14_errs:
        print(f"[CHẶN APPROVE] Cổng 14 `--audit-outline` còn {len(g14_errs)} lỗi đỏ (trên {g14_cnt} tệp):", file=sys.stderr)
        for e in g14_errs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    # 2. Xác định tệp dàn khung & phạm vi chương cần khóa
    outline_name = args.outline
    ch_nums: list[int] = _parse_chapter_range_arg(args.chapters) if args.chapters else []
    if not outline_name or not ch_nums:
        plan = _compute_next_plan(proj_dir, cfg, audit_mod, advance=args.advance, scope=args.scope)
        t = plan["target"]
        if not outline_name:
            outline_name = t["outlineFile"]
        if not ch_nums:
            ch_nums = list(t.get("chapterNums") or [])

    ol_path = (proj_dir / outline_name) if not Path(outline_name).is_absolute() else Path(outline_name)
    if not ol_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy tệp dàn khung để khóa duyệt: `{ol_path}`")
    ol = _parse_outline_file(ol_path)
    if not ch_nums:
        ch_nums = [c["num"] for c in ol["chapters"]]

    missing = [n for n in ch_nums if n not in ol["chapterMap"]]
    if missing:
        raise ValueError(f"Các chương {missing} không tồn tại trong `{ol['name']}`.")

    # 3. Lưu SHA256 từng chương vào state.json
    state = _load_state(proj_dir)
    now_iso = datetime.now().isoformat(timespec="seconds")
    for n in ch_nums:
        c = ol["chapterMap"][n]
        state["chapters"][str(n)] = {
            "outlineFile": ol["name"],
            "sectionHeading": c["heading"],
            "hash": c["hash"],
            "approvedAt": now_iso,
            "rounds": args.rounds,
            "fableModel": args.fable_model,
            "neonModel": args.neon_model,
        }
    state["history"].append({
        "approvedAt": now_iso,
        "outlineFile": ol["name"],
        "startChapter": min(ch_nums),
        "endChapter": max(ch_nums),
        "count": len(ch_nums),
        "rounds": args.rounds,
        "fableModel": args.fable_model,
        "neonModel": args.neon_model,
        "notes": args.notes or "",
        "g14Warnings": len(g14_warns),
    })
    sp = _save_state(proj_dir, state)

    written = _scan_written_chapters(proj_dir, cfg, audit_mod)
    next_write = written["nextUnwrittenNum"]
    if args.json:
        print(json.dumps({
            "approved": True,
            "outlineFile": ol["name"],
            "chapters": [min(ch_nums), max(ch_nums)],
            "count": len(ch_nums),
            "stateFile": str(sp),
            "nextChapterToWrite": next_write,
            "g14Warnings": len(g14_warns),
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] Đã khóa Dual-Gate APPROVE: `{ol['name']}` · Ch. {min(ch_nums)}–{max(ch_nums)} ({len(ch_nums)} chương · {args.rounds} vòng · G14 0 lỗi đỏ / {len(g14_warns)} cảnh báo).")
        print(f"     Sổ duyệt: {sp}")
        print(f"     Bước tiếp theo -> VIẾT Chương {next_write} (chạy `write_chapter_workflow.py` hoặc nói `viết tiếp`).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Dual-Gate Outline Engine (Claude Fable + Gemini Neon XHigh) với Auto-Next.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def _add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--project", default="", help="Đường dẫn hoặc tên ngắn bộ truyện trong `novels/` (tự chọn nếu chỉ có 1 bộ).")
        sp.add_argument("--json", action="store_true", help="Xuất JSON máy đọc.")

    sp_next = sub.add_parser("next", aliases=["status"], help="Tự phát hiện bước dàn khung kế tiếp (0 token).")
    _add_common(sp_next)
    sp_next.add_argument("--advance", action="store_true", help="Nếu Chặng hiện tại đã duyệt sẵn, nhảy sang Chặng/Hồi chưa duyệt kế tiếp.")
    sp_next.add_argument("--scope", choices=("chang", "hoi"), default="chang", help="Phạm vi rà mặc định (`chang` = từng Chặng, `hoi` = phần còn lại của Hồi).")
    sp_next.add_argument("--chapters", default="", help="Ghi đè phạm vi chương cụ thể (vd `186-190`).")
    sp_next.add_argument("--new-hoi", action="store_true", help="Ép sang chế độ lập dàn khung Hồi mới kế tiếp.")
    sp_next.set_defaults(func=cmd_next)

    sp_pack = sub.add_parser("pack", help="Đóng gói ngữ cảnh phẫu thuật (0 token) cho Claude Fable.")
    _add_common(sp_pack)
    sp_pack.add_argument("--advance", action="store_true", help="Nhảy sang Chặng/Hồi chưa duyệt kế tiếp nếu Chặng hiện tại đã duyệt.")
    sp_pack.add_argument("--scope", choices=("chang", "hoi"), default="chang", help="Phạm vi đóng gói (`chang` | `hoi`).")
    sp_pack.add_argument("--chapters", default="", help="Ghi đè phạm vi chương cụ thể (vd `186-190`).")
    sp_pack.add_argument("--new-hoi", action="store_true", help="Ép đóng gói lập Hồi mới kế tiếp.")
    sp_pack.add_argument("--out", default="", help="Lưu gói ngữ cảnh ra file Markdown.")
    sp_pack.add_argument("--emit-draft", default="", help="Xuất sẵn khối dàn khung mục tiêu hiện tại ra file nháp cho chế độ REVIEW_CHANG.")
    sp_pack.set_defaults(func=cmd_pack)

    sp_crit = sub.add_parser("critique", help="Gửi bản nháp dàn khung cho Gemini Neon XHigh phản biện qua `agy.exe`.")
    _add_common(sp_crit)
    sp_crit.add_argument("--draft", required=True, help="Đường dẫn file Markdown bản nháp dàn khung cần Neon phản biện.")
    sp_crit.add_argument("--round", type=int, default=1, choices=(1, 2), help="Vòng phản biện (1 hoặc 2).")
    sp_crit.add_argument("--fable-notes", default="", help="Đường dẫn file (hoặc chuỗi) ghi rõ phân xử của Fable trước vòng 2.")
    sp_crit.add_argument("--volume", type=int, default=0, help="Số Quyển mục tiêu để nạp đúng khóa lore (0 = tự nhận từ chương gần nhất).")
    sp_crit.add_argument("--model", default=DEFAULT_NEON_MODEL, help=f"Model `agy` dùng phản biện (mặc định `{DEFAULT_NEON_MODEL}`).")
    sp_crit.add_argument("--agy-bin", default="", help="Đường dẫn tùy chọn tới `agy.exe`.")
    sp_crit.add_argument("--out-dir", default="", help="Thư mục lưu log `.jsonl`, prompt và kết quả phản biện.")
    sp_crit.add_argument("--max-workers", type=int, default=3, help="Số lô chạy song song tối đa khi tách Hồi dài.")
    sp_crit.add_argument("--timeout", type=int, default=900, help="Timeout (giây) mỗi lượt gọi Neon.")
    sp_crit.set_defaults(func=cmd_critique)

    sp_app = sub.add_parser("approve", help="Khóa dấu Dual-Gate APPROVE theo SHA256 từng chương (qua Cổng 14 trước).")
    _add_common(sp_app)
    sp_app.add_argument("--outline", default="", help="Tên tệp `dan-khung-*.md` (bỏ trống = tự nhận theo `next`).")
    sp_app.add_argument("--chapters", default="", help="Phạm vi chương đã duyệt (bỏ trống = tự nhận theo `next`).")
    sp_app.add_argument("--advance", action="store_true", help="Khớp cờ `--advance` nếu vừa duyệt gối đầu.")
    sp_app.add_argument("--scope", choices=("chang", "hoi"), default="chang")
    sp_app.add_argument("--rounds", type=int, default=1, help="Số vòng phản biện đã chạy (1 hoặc 2).")
    sp_app.add_argument("--fable-model", default="claude-fable-high", help="Nhãn model Fable đã dùng.")
    sp_app.add_argument("--neon-model", default=DEFAULT_NEON_MODEL, help="Nhãn model Neon đã dùng.")
    sp_app.add_argument("--notes", default="", help="Ghi chú ngắn chốt phiên duyệt.")
    sp_app.set_defaults(func=cmd_approve)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
