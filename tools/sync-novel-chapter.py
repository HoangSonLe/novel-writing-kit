#!/usr/bin/env python3
"""Zero-Token Post-Write Sync Engine cho Novel Writing Kit.

Thay thế hoàn toàn việc LLM phải đọc/sửa file `tien-do.json`, đánh dấu
`ĐÃ VIẾT` trong `dan-khung-*.md`, ghi nhật ký tùy chọn (`--log-file`),
chạy dashboard tùy biến (`paths.dashboardScript`) và đối chiếu `--sync-check`.

Cách chạy:
  py -3 tools/sync-novel-chapter.py --project novels/01-ten-bo --latest --audit-gate
  py -3 tools/sync-novel-chapter.py --project novels/01-ten-bo --chapter q1-c05.md --meta-json patch.json
  py -3 tools/sync-novel-chapter.py --project novels/01-ten-bo --latest --dry-run
    (--audit-gate: chạy audit 14 cổng trước, còn lỗi đỏ thì chặn sync — gộp audit + sync thành 1 lệnh)
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
AUDIT_SCRIPT = TOOLS_DIR / "audit-novel-chapter.py"

# Tái sử dụng helpers từ audit-novel-chapter.py để bảo đảm đồng bộ công thức đếm chữ & config 100%
sys.path.insert(0, str(TOOLS_DIR))
import importlib.util

_spec = importlib.util.spec_from_file_location("audit_novel_chapter", AUDIT_SCRIPT)
assert _spec and _spec.loader
_audit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_audit)


def strip_md_light(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def compute_sync_word_count(raw: str) -> int:
    """Khớp chính xác 100% công thức đếm chữ trong run_sync_check của audit-novel-chapter.py."""
    head_body = re.split(r"\r?\n---\s*(?:\r?\n)+##\s+Continuity Delta", raw, maxsplit=1, flags=re.I)[0]
    return len(head_body.split())


def truncate_clean(text: str, max_len: int = 700) -> str:
    """Cắt chuỗi sạch trên ranh giới cụm/từ — tuyệt đối không cắt đứt giữa chữ."""
    text = text.strip()
    if len(text) <= max_len:
        return text
    cut = text[: max_len - 1]
    # Ưu tiên cắt tại dấu ngắt câu/vế gần cuối, nếu không có thì cắt tại khoảng trắng cuối cùng
    for sep in (" · ", "; ", ". ", ", "):
        pos = cut.rfind(sep)
        if pos >= int(max_len * 0.6):
            return cut[:pos].rstrip(" ,;·.") + "…"
    sp = cut.rfind(" ")
    if sp > 0:
        return cut[:sp].rstrip(" ,;·.") + "…"
    return cut + "…"


def compose_moc_nien_bieu(prev_moc: str, new_value: str) -> str:
    """Giữ nguyên tiền tố kỷ nguyên (vd: 'Năm 812 Tân Kỷ') khi cập nhật mocNienBieu."""
    val = new_value.strip()
    if not val:
        return prev_moc
    # Nếu giá trị mới đã có sẵn tiền tố kỷ nguyên thì dùng thẳng
    if re.match(r"(?i)^Năm\s+\d+", val) or "Chu kỳ" in val or "Niên hiệu" in val:
        return val
    # Tách tiền tố từ prev_moc trước dấu ' · ' đầu tiên (nếu là tiền tố năm/kỷ)
    m_pref = re.match(r"^(Năm\s+(\d+)[^·]*?)\s*·\s*", prev_moc.strip(), flags=re.I)
    if not m_pref:
        return val
    prefix = m_pref.group(1).strip()
    old_year = m_pref.group(2)
    # Tự nâng số năm trong tiền tố nếu mốc mới sang năm mới (vd: 18/01/813)
    m_yr = re.search(r"/(\d{3,4})\b", val)
    if m_yr and m_yr.group(1) != old_year:
        prefix = re.sub(rf"\b{re.escape(old_year)}\b", m_yr.group(1), prefix, count=1)
    return f"{prefix} · {val}"


def extract_delta_fields(delta: str) -> tuple[str, str]:
    """Trích dòng thời gian/địa điểm và bản tóm tắt sạch (không cắt giữa chữ) từ Continuity Delta."""
    timeline = ""
    parts: list[str] = []
    label_strip_re = re.compile(
        r"(?i)^(?:Thời gian\s*(?:/\s*Địa điểm)?[^:]*|Trạng thái[^:]*|Tồn kho[^:]*|Thông tin[^:]*|Điểm dừng[^:]*):\s*"
    )
    for ln in delta.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        clean = strip_md_light(re.sub(r"^[-*•]\s*", "", s))
        if not clean:
            continue
        m_t = re.match(r"(?i)^Thời gian\s*(?:/\s*Địa điểm)?[^:]*:\s*(.+)$", clean)
        if m_t and not timeline:
            timeline = m_t.group(1).strip()
        short_clean = label_strip_re.sub("", clean).strip()
        if short_clean:
            parts.append(short_clean)
    compact = truncate_clean(" · ".join(parts), max_len=700)
    return timeline, compact


def extract_outline_info(project_dir: Path, ch_num: int, vol_num: int) -> tuple[Path | None, str, str]:
    """Trích (outline_path, pov, plain_beats) từ dan-khung-*.md."""
    outline_path, _, _, _, pov, beat_block, _ = _audit._find_outline_beat(project_dir, ch_num, vol_num)
    if not beat_block:
        return outline_path, pov, ""
    beat_lines = beat_block.splitlines()
    body_lines = [ln for ln in beat_lines[1:] if ln.strip()]
    beats_raw = " ".join(re.sub(r"^\s*[-*]\s*\*?Beats:\*?\s*", "", ln, flags=re.I) for ln in body_lines)
    return outline_path, pov, strip_md_light(beats_raw)


def mark_outline_written(outline_path: Path, ch_num: int, dry_run: bool = False) -> tuple[bool, str]:
    """Đánh dấu `ĐÃ VIẾT` vào đúng dòng tiêu đề chương N trong dan-khung-*.md (idempotent)."""
    if not outline_path or not outline_path.exists():
        return False, "Không tìm thấy file dàn khung chứa chương này"
    lines = outline_path.read_text(encoding="utf-8").splitlines(keepends=True)
    ch_re = re.compile(rf"^\s*(?:{ch_num}\.\s+|[-*]\s+|###\s+)\*\*Chương\s+{ch_num}\b", flags=re.I)
    changed = False
    msg = f"{outline_path.name}: không tìm thấy dòng Chương {ch_num}"
    for i, ln in enumerate(lines):
        if not ch_re.match(ln):
            continue
        if re.search(r"ĐÃ\s+VIẾT", ln, flags=re.I):
            return False, f"{outline_path.name}: Chương {ch_num} đã đánh dấu ĐÃ VIẾT từ trước"
        eol = "\r\n" if ln.endswith("\r\n") else ("\n" if ln.endswith("\n") else "")
        core = ln[:-len(eol)] if eol else ln
        if core.endswith(")*"):
            new_core = core[:-2] + " · **ĐÃ VIẾT**)*"
        elif core.endswith(")"):
            new_core = core[:-1] + " · **ĐÃ VIẾT**)"
        else:
            new_core = core + " *(**ĐÃ VIẾT**)*"
        lines[i] = new_core + eol
        changed = True
        msg = f"{outline_path.name}: đã đánh dấu ĐÃ VIẾT cho Chương {ch_num}"
        break
    if changed and not dry_run:
        outline_path.write_text("".join(lines), encoding="utf-8")
    return changed, msg


def format_vi_number(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def update_progress_json(
    prog_path: Path,
    ch_path: Path,
    vol_num: int,
    ch_num: int,
    title: str,
    words: int,
    ch_rel_file: str,
    cfg: dict[str, Any],
    pov: str,
    timeline: str,
    beats: str,
    delta_summary: str,
    meta_patch: dict[str, Any],
    overwrite_fields: bool = False,
    dry_run: bool = False,
) -> tuple[bool, dict[str, Any]]:
    """Upsert bản ghi chương vào tien-do.json và cập nhật bộ đếm tổng mà không nạp vào LLM.

    Thứ tự ưu tiên trường văn xuôi (chống ghi đè bản viết tay khi chạy lại sync):
      1. Giá trị truyền tường minh trong `--meta-json`
      2. Giá trị viết tay đang có sẵn trong `prev_entry` (trừ khi bật `--overwrite-fields`)
      3. Bản tự trích fallback từ dàn khung / Continuity Delta
    """
    data = json.loads(prog_path.read_text(encoding="utf-8"))
    chapters: list[dict[str, Any]] = data.get("chapters", [])
    vol_id = f"Q{vol_num}"
    ch_id = f"q{vol_num}_c{ch_num:02d}"
    target_words = int(data.get("meta", {}).get("mucTieuChuMoiChuong", cfg["length"].get("minWords", 3000)))

    existing_idx = None
    for idx, c in enumerate(chapters):
        if str(c.get("file", "")).replace("\\", "/") == ch_rel_file:
            existing_idx = idx
            break

    prev_entry = chapters[existing_idx] if existing_idx is not None else {}
    preserved_fields: list[str] = []

    def _pick(patch_key: str, prev_key: str, auto_val: str, default_val: str = "") -> str:
        if meta_patch.get(patch_key):
            return str(meta_patch[patch_key]).strip()
        if not overwrite_fields and prev_entry.get(prev_key):
            preserved_fields.append(prev_key)
            return str(prev_entry[prev_key])
        return auto_val or str(prev_entry.get(prev_key) or "") or default_val

    entry = {
        "id": prev_entry.get("id", ch_id),
        "volume": vol_id,
        "number": ch_num,
        "title": title,
        "status": "da-viet",
        "pov": _pick("pov", "pov", pov, "Main"),
        "timeline": _pick("timeline", "timeline", timeline, ""),
        "words": words,
        "targetWords": int(meta_patch.get("targetWords", prev_entry.get("targetWords", target_words))),
        "outlineBeats": _pick("outlineBeats", "outlineBeats", beats, ""),
        "continuityDelta": _pick("continuityDelta", "continuityDelta", delta_summary, ""),
        "file": ch_rel_file,
    }

    action = "updated" if existing_idx is not None else "inserted"
    if existing_idx is not None:
        chapters[existing_idx] = entry
    else:
        chapters.append(entry)

    # Sắp xếp chuẩn theo (volume, number)
    def _sort_key(c: dict[str, Any]) -> tuple[int, int]:
        m = re.search(r"(\d+)", str(c.get("volume", "Q1")))
        return (int(m.group(1)) if m else 1, int(c.get("number", 0)))

    chapters.sort(key=_sort_key)
    data["chapters"] = chapters

    # Tính lại bộ đếm theo từng Quyển và tổng toàn truyện
    vol_counts: dict[str, int] = {}
    total_words = 0
    for c in chapters:
        vid = str(c.get("volume", "Q1"))
        vol_counts[vid] = vol_counts.get(vid, 0) + 1
        total_words += int(c.get("words", 0))

    for v in data.get("volumes", []):
        vid = str(v.get("id", ""))
        v["chuongDaViet"] = vol_counts.get(vid, 0)

    meta = data.setdefault("meta", {})
    meta["chuongDaViet"] = len(chapters)
    # Quyển hiện tại = quyển của chương mới nhất; sync lại chương cũ ở quyển trước không được kéo lùi
    meta["quyenHienTai"] = max(vol_num, _sort_key(chapters[-1])[0])

    # meta.giaiDoan: nhận bản viết lại từ --meta-json (nếu có), rồi luôn đếm lại bộ đếm "Tổng N chương · X chữ"
    giai_doan_stale = False
    if meta_patch.get("giaiDoan"):
        meta["giaiDoan"] = meta_patch["giaiDoan"]
    elif action == "inserted" and meta.get("giaiDoan"):
        giai_doan_stale = True
    if isinstance(meta.get("giaiDoan"), str):
        gd = re.sub(r"(Tổng\s+)\d+(\s+chương)", lambda m: f"{m.group(1)}{len(chapters)}{m.group(2)}", meta["giaiDoan"])
        gd = re.sub(
            r"(Tổng\s+\d+\s+chương\s*[·,]\s*)[\d\.]+(\s+chữ)",
            lambda m: f"{m.group(1)}{format_vi_number(total_words)}{m.group(2)}",
            gd,
        )
        meta["giaiDoan"] = gd

    # Giữ nguyên tiền tố kỷ nguyên cho mocNienBieu; không ghi đè bản viết tay khi re-sync chương cũ không kèm patch
    prev_moc = str(meta.get("mocNienBieu") or "")
    if meta_patch.get("mocNienBieu"):
        meta["mocNienBieu"] = compose_moc_nien_bieu(prev_moc, str(meta_patch["mocNienBieu"]))
    elif action == "inserted" and chapters and chapters[-1]["file"] == ch_rel_file and timeline:
        meta["mocNienBieu"] = compose_moc_nien_bieu(prev_moc, timeline)

    for opt_k in ("canhGioiMain", "danhTinhDangDung", "tacGia"):
        if opt_k in meta_patch and meta_patch[opt_k] is not None and meta_patch[opt_k] != "":
            meta[opt_k] = meta_patch[opt_k]

    if isinstance(meta_patch.get("ageUpdates"), dict):
        for ak, av in meta_patch["ageUpdates"].items():
            if av is not None:
                meta[ak] = av

    if isinstance(meta_patch.get("metaExtras"), dict):
        for mk, mv in meta_patch["metaExtras"].items():
            if mv is not None:
                meta[mk] = mv

    # Upsert milestones (nếu truyền milestoneUpdates qua --meta-json)
    ms_updated: list[str] = []
    if isinstance(meta_patch.get("milestoneUpdates"), list) and meta_patch["milestoneUpdates"]:
        milestones: list[dict[str, Any]] = data.setdefault("milestones", [])
        ms_map = {str(m.get("id")): m for m in milestones if m.get("id")}
        for upd in meta_patch["milestoneUpdates"]:
            if not isinstance(upd, dict) or not upd.get("id"):
                continue
            mid = str(upd["id"])
            if mid in ms_map:
                for k in ("status", "title"):
                    if upd.get(k):
                        ms_map[mid][k] = upd[k]
            else:
                milestones.append({
                    "id": mid,
                    "title": upd.get("title", mid),
                    "status": upd.get("status", "in_progress"),
                })
            ms_updated.append(mid)

    # Upsert foreshadowing (nếu truyền foreshadowingUpdates qua --meta-json)
    fs_updated: list[str] = []
    if isinstance(meta_patch.get("foreshadowingUpdates"), list) and meta_patch["foreshadowingUpdates"]:
        fs_list: list[dict[str, Any]] = data.setdefault("foreshadowing", [])
        fs_map = {str(f.get("id")): f for f in fs_list if f.get("id")}
        for upd in meta_patch["foreshadowingUpdates"]:
            if not isinstance(upd, dict) or not upd.get("id"):
                continue
            fid = str(upd["id"])
            if fid in fs_map:
                for k in ("title", "tier", "seededAt", "status", "note"):
                    if upd.get(k):
                        fs_map[fid][k] = upd[k]
            else:
                fs_list.append({
                    "id": fid,
                    "title": upd.get("title", fid),
                    "tier": upd.get("tier", "Tầng 1–2"),
                    "seededAt": upd.get("seededAt", f"Ch. {ch_num}"),
                    "status": upd.get("status", "dang-treo"),
                    "note": upd.get("note", ""),
                })
            fs_updated.append(fid)

    if not dry_run:
        prog_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    info: dict[str, Any] = {
        "action": action,
        "chapterId": entry["id"],
        "file": ch_rel_file,
        "words": words,
        "totalChapters": len(chapters),
        "totalWords": total_words,
        "mocNienBieu": meta.get("mocNienBieu", ""),
        "preservedExistingFields": preserved_fields,
    }
    if ms_updated:
        info["milestonesUpdated"] = ms_updated
    if fs_updated:
        info["foreshadowingUpdated"] = fs_updated
    reminders: list[str] = []
    if not meta_patch and action == "inserted":
        reminders.append(
            "Chạy không có --meta-json: nếu chương có đổi tuổi, cảnh giới, danh tính, "
            "milestone hoặc phục bút (hiển thị trên Dashboard), hãy truyền thêm --meta-json."
        )
    if giai_doan_stale:
        info["giaiDoanStale"] = meta["giaiDoan"]
        reminders.append(
            "meta.giaiDoan mới chỉ được đếm lại số chương/chữ; khoảng Ch., Chặng/Hồi và câu tóm tắt vẫn của chương trước "
            "— chạy lại với --meta-json '{\"giaiDoan\": \"...\"}' để viết lại."
        )
    if reminders:
        info["reminder"] = " ".join(reminders)
    return True, info


def append_activity_log(
    log_file: Path,
    proj_dir: Path,
    novel_title: str,
    ch_num: int,
    ch_title: str,
    ch_rel_file: str,
    words: int,
    summary_text: str,
    extra_updated: list[str],
    dry_run: bool = False,
) -> tuple[bool, str]:
    """Append 1 entry nhật ký vào file log tùy chọn (idempotent theo file chương trong ngày)."""
    if not log_file.exists():
        return False, f"Không tìm thấy {log_file}"
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        proj_rel = proj_dir.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        proj_rel = proj_dir.name
    created_rel = f"{proj_rel}/{ch_rel_file}"
    existing = log_file.read_text(encoding="utf-8")
    today_chunks = existing.split(f"## [{today}]")[1:]
    if any(created_rel in chunk for chunk in today_chunks):
        return False, f"{log_file.name} đã có entry hôm nay cho {created_rel} (bỏ qua ghi trùng)"

    updated_list = [f"`{proj_rel}/{u}`" if not u.startswith("`") else u for u in extra_updated]
    updated_str = ", ".join(dict.fromkeys(updated_list)) if updated_list else "(none)"
    entry = (
        f"\n\n## [{today}] edit | Viết hoàn chỉnh {ch_title} 《{novel_title}》 ({format_vi_number(words)} chữ)\n"
        f"- Summary: {summary_text}\n"
        f"- Pages created: `{created_rel}`\n"
        f"- Pages updated: {updated_str}\n"
    )
    if not dry_run:
        log_file.write_text(existing.rstrip() + entry, encoding="utf-8")
    return True, f"Đã append {log_file.name} cho {created_rel}"


def run_step(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    return proc.returncode, out.strip()


def load_meta_patch(raw_arg: str | None) -> dict[str, Any]:
    if not raw_arg:
        return {}
    p = Path(raw_arg)
    if p.exists() and p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return json.loads(raw_arg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-Token Novel Chapter Sync Engine")
    parser.add_argument(
        "--project",
        type=Path,
        default=None,
        help="Thư mục dự án tiểu thuyết (vd: novels/01-ten-bo; bỏ trống nếu novels/ chỉ có 1 bộ)",
    )
    target_grp = parser.add_mutually_exclusive_group(required=True)
    target_grp.add_argument("--latest", action="store_true", help="Đồng bộ chương mới nhất trên đĩa")
    target_grp.add_argument("--chapter", help="Đồng bộ 1 file chương cụ thể (vd: q1-c05.md)")
    parser.add_argument("--meta-json", default=None, help="Đường dẫn file JSON hoặc chuỗi JSON chứa override metadata")
    parser.add_argument("--log-file", type=Path, default=None, help="File nhật ký Markdown tùy chọn để append sau khi sync")
    parser.add_argument("--log-summary", default=None, help="Tóm tắt 1–2 câu ghi vào file nhật ký")
    parser.add_argument("--extra-updated", nargs="*", default=[], help="Danh sách file đã cập nhật thêm (tương đối theo thư mục bộ)")
    parser.add_argument("--overwrite-fields", action="store_true", help="Cho phép ghi đè timeline/outlineBeats/continuityDelta cũ bằng bản tự trích")
    parser.add_argument("--no-outline", action="store_true", help="Không sửa đánh dấu ĐÃ VIẾT trong dan-khung-*.md")
    parser.add_argument("--no-log", action="store_true", help="Bỏ qua ghi nhật ký kể cả khi có cấu hình logFile")
    parser.add_argument("--skip-build", action="store_true", help="Bỏ qua chạy dashboard & --sync-check")
    parser.add_argument("--dry-run", action="store_true", help="Chạy thử không ghi bất kỳ file nào")
    parser.add_argument("--audit-gate", action="store_true", help="Chạy audit-novel-chapter.py trước; còn lỗi đỏ thì dừng, không sync")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Xuất kết quả dạng JSON")
    args = parser.parse_args()

    proj_dir = _audit.resolve_project_dir(args.project, for_init=False)
    if not proj_dir.exists():
        print(f"ERROR: Không tìm thấy thư mục dự án: {proj_dir}", file=sys.stderr)
        return 1

    cfg, _ = _audit.load_config(proj_dir)
    ch_dir_name = cfg["paths"].get("chaptersDir", "chuong")
    ch_dir = proj_dir / ch_dir_name
    glob_pat = cfg["paths"].get("chapterGlob", "q*-c*.md")
    all_ch = sorted(ch_dir.glob(glob_pat), key=lambda p: _audit.chapter_sort_key(p, cfg)) if ch_dir.exists() else []

    if args.latest:
        if not all_ch:
            print("ERROR: Không có file chương nào trong", ch_dir, file=sys.stderr)
            return 1
        ch_path = all_ch[-1]
    else:
        p = Path(args.chapter)
        ch_path = p if p.exists() else (ch_dir / args.chapter)
        if not ch_path.exists():
            print(f"ERROR: Không tìm thấy file chương: {args.chapter}", file=sys.stderr)
            return 1

    raw = ch_path.read_text(encoding="utf-8")
    ch_title, _, delta = _audit.split_chapter(raw)
    words = compute_sync_word_count(raw)
    vol_num = _audit.detect_volume(ch_path.name, cfg)
    ch_num = _audit.detect_chapter_num(ch_path.name, cfg)
    ch_rel_file = f"{ch_dir_name}/{ch_path.name}"

    # 0. Cổng audit 14 cổng (--audit-gate): còn lỗi đỏ thì chặn toàn bộ sync
    audit_out: str | None = None
    if args.audit_gate:
        audit_target = ["--latest"] if args.latest else ["--chapter", str(ch_path)]
        a_rc, audit_out = run_step(
            [sys.executable, str(AUDIT_SCRIPT), "--project", str(proj_dir), *audit_target],
            cwd=REPO_ROOT,
        )
        if a_rc != 0:
            if args.as_json:
                print(json.dumps(
                    {"blocked": True, "chapterFile": ch_rel_file, "audit": {"exitCode": a_rc, "output": audit_out}},
                    ensure_ascii=False, indent=2,
                ))
            else:
                print(audit_out)
                print(f"\n=== SYNC BỊ CHẶN · {ch_rel_file} còn lỗi đỏ — sửa xong rồi chạy lại đúng lệnh này ===")
            return 1
        if not args.as_json:
            print(audit_out + "\n")

    meta_patch = load_meta_patch(args.meta_json)
    outline_path, outline_pov, outline_beats = extract_outline_info(proj_dir, ch_num, vol_num)
    delta_timeline, delta_compact = extract_delta_fields(delta)

    report: dict[str, Any] = {
        "dryRun": args.dry_run,
        "novelTitle": cfg["novelTitle"],
        "chapterFile": ch_rel_file,
        "chapterTitle": ch_title,
        "words": words,
        "steps": {},
    }
    if audit_out is not None:
        report["audit"] = {"exitCode": 0, "output": audit_out}

    # 1. Cập nhật tien-do.json
    prog_name = cfg["paths"].get("progressJson", "tien-do.json")
    prog_path = proj_dir / prog_name
    if prog_path.exists():
        _, prog_info = update_progress_json(
            prog_path=prog_path,
            ch_path=ch_path,
            vol_num=vol_num,
            ch_num=ch_num,
            title=ch_title,
            words=words,
            ch_rel_file=ch_rel_file,
            cfg=cfg,
            pov=outline_pov,
            timeline=delta_timeline,
            beats=outline_beats,
            delta_summary=delta_compact,
            meta_patch=meta_patch,
            overwrite_fields=args.overwrite_fields,
            dry_run=args.dry_run,
        )
        report["steps"]["progressJson"] = prog_info
    else:
        report["steps"]["progressJson"] = {"skipped": f"Không có {prog_name}"}

    # 2. Đánh dấu ĐÃ VIẾT trong dan-khung-*.md
    updated_rel_files = [prog_name]
    if not args.no_outline and outline_path:
        changed, o_msg = mark_outline_written(outline_path, ch_num, dry_run=args.dry_run)
        report["steps"]["outline"] = {"changed": changed, "message": o_msg}
        if changed:
            updated_rel_files.append(outline_path.name)
    else:
        report["steps"]["outline"] = {"skipped": True}

    for extra in list(args.extra_updated) + list(meta_patch.get("updatedFiles", [])):
        if extra and extra not in updated_rel_files:
            updated_rel_files.append(extra)

    # 3. Append nhật ký tùy chọn (chỉ chạy nếu truyền --log-file hoặc khai báo paths.logFile)
    cfg_log = cfg.get("paths", {}).get("logFile")
    target_log: Path | None = None
    if args.log_file:
        target_log = args.log_file if args.log_file.is_absolute() else (REPO_ROOT / args.log_file)
    elif cfg_log:
        cand_log = Path(str(cfg_log))
        target_log = cand_log if cand_log.is_absolute() else (proj_dir / cand_log)

    if not args.no_log and target_log is not None:
        log_summary = (
            args.log_summary
            or meta_patch.get("logSummary")
            or f"Hoàn tất `{ch_rel_file}` ({format_vi_number(words)} chữ) và đồng bộ tự động `tien-do.json`, dàn khung. {truncate_clean(delta_compact, 220)}"
        )
        l_ok, l_msg = append_activity_log(
            log_file=target_log,
            proj_dir=proj_dir,
            novel_title=cfg["novelTitle"],
            ch_num=ch_num,
            ch_title=ch_title,
            ch_rel_file=ch_rel_file,
            words=words,
            summary_text=log_summary,
            extra_updated=updated_rel_files,
            dry_run=args.dry_run,
        )
        report["steps"]["log"] = {"appended": l_ok, "message": l_msg}
    else:
        report["steps"]["log"] = {"skipped": "Không cấu hình --log-file hoặc đã bật --no-log"}

    # 4. Build Dashboard (nếu bộ khai báo paths.dashboardScript trong config) + --sync-check
    sync_exit = 0
    if not args.dry_run and not args.skip_build:
        py_exe = sys.executable
        dash_cfg = cfg.get("paths", {}).get("dashboardScript")
        dash_script: Path | None = None
        if dash_cfg:
            cand = Path(str(dash_cfg))
            dash_script = cand if cand.is_absolute() else (REPO_ROOT / cand)
            if not dash_script.exists():
                dash_script = proj_dir / cand

        if dash_script and dash_script.exists():
            rc, out = run_step([py_exe, str(dash_script)], cwd=REPO_ROOT)
            report["steps"]["dashboard"] = {"script": dash_script.name, "exitCode": rc, "output": out[:300]}
        else:
            report["steps"]["dashboard"] = {
                "skipped": "Bộ truyện chưa cấu hình paths.dashboardScript trong novel-audit.config.json"
            }
        rc, out = run_step(
            [py_exe, str(AUDIT_SCRIPT), "--project", str(proj_dir), "--sync-check", "--json"],
            cwd=REPO_ROOT,
        )
        sync_exit = rc
        try:
            report["steps"]["syncCheck"] = json.loads(out)
        except Exception:
            report["steps"]["syncCheck"] = {"exitCode": rc, "output": out[:400]}
    else:
        report["steps"]["buildAndSyncCheck"] = {"skipped": "dry-run hoặc --skip-build"}

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        tag = "[DRY-RUN] " if args.dry_run else ""
        print(f"=== {tag}SYNC ENGINE · 《{cfg['novelTitle']}》 · {ch_rel_file} ({words} chữ) ===")
        for k, v in report["steps"].items():
            print(f"  - {k}: {v}")
    return sync_exit


if __name__ == "__main__":
    sys.exit(main())
