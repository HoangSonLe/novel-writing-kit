"""
O(1) Open-Ended Anthology / Folklore Archive Writing Workflow v2.0 (Fan-Out / Serial-Merge Engine)
for Antigravity (`run_workflow`).

Chuyên biệt cho mô hình **Kho Truyện Sưu Tầm Mở / Tuyển Tập Hồ Sơ Độc Lập** (dị bản cổ tích,
đồng dao/bài vè, truyền miệng đô thị, hồ sơ kỳ án đa thời đại có Khung Lưu Trữ 2 tầng:
Tầng B = người lưu trữ/khung hiện tại; Tầng A = thân truyện độc lập nhiều thời đại):

1. **Chế độ Fan-Out / Serial-Merge (mặc định khi batch có `>= 2` Hồ Sơ độc lập & `fanout=True`):**
   - **Pha 0 (0-token đồng bộ trước khi rẽ nhánh):** Nạp sạch gói `--context-pack` cho từng chương
     mục tiêu, tự nhận diện khung hồ sơ (`standalone` / `open` / `middle` / `close`), tự bóc năm
     bối cảnh Tầng A động (không hardcode năm), và gom chương thành từng **Hồ Sơ độc lập**.
   - **Pha 1 + 2+2B Fan-Out song song (`parallel()` theo từng Hồ Sơ độc lập):**
     • Mỗi Hồ Sơ độc lập chạy song song trọn chuỗi **Pha 0 → Pha 1 (Writer · `inherit`) →
       Pha 2+2B (14 cổng JSON + Local Anthology Lint + `Critic-Logic inherit || Critic-Craft flash`
       + 1 lượt sửa gộp + hậu kiểm 0-token)**, ghi ra file `chuong/qX-cNN.md` tách biệt nhau.
     • **Trong cùng 1 Hồ Sơ nhiều chương** (vd `open → middle → close`), các chương vẫn chạy
       **tuần tự nội bộ**, tự ghép Mục 2 (320 chữ đuôi + `Continuity Delta`) trực tiếp từ file
       chương liền trước trong cùng Hồ Sơ (tránh 100% race condition khi Hồ Sơ anh em ghi đĩa).
     • Tối đa `max_parallel_dossiers` Hồ Sơ chạy cùng đợt để bảo vệ hạn mức.
   - **Pha 3 Serial-Merge tuần tự 1 lượt & Build Dashboard 1 lần duy nhất:**
     • Gom toàn bộ chương đã chốt theo thứ tự tăng dần số chương.
     • Hậu kiểm liên chương 14 cổng (tự đối soát/vá nhẹ `Continuity Delta` liên Hồ Sơ bằng
       Reconciler `flash` nếu lệch đếm G10/G11 sau khi gộp) → chạy tuần tự `Anthology Clerk (flash)`
       + `sync-novel-chapter.py --audit-gate --skip-build` cho từng chương để Sổ Cái & `tien-do.json`
       tăng tiến nối tiếp chính xác 100%.
     • Chương cuối cùng của toàn batch chạy full `sync-novel-chapter.py --audit-gate` (không
       `--skip-build`) → **build Dashboard + Command Center + `--sync-check` đúng 1 lần duy nhất**
       (có `finally` bảo vệ nếu dừng giữa chừng).

2. **Chế độ 1 Hồ Sơ (khi `count == 1` hoặc toàn batch nằm trong cùng 1 Hồ Sơ nhiều chương, hoặc `fanout=False`):**
   - Giữ nguyên động cơ gối đầu Zero-Quality-Loss (`Pha 3 Ch. N || Pha 1 Ch. N+1` khi `pipeline=True`).

Args (tất cả tùy chọn):
  - project (str): Tên thư mục bộ truyện hoặc đường dẫn tương đối/tuyệt đối. Bỏ trống → tự dò nếu chỉ có 1 bộ.
  - count (int): Số chương viết liên tiếp trong 1 lần chạy (bỏ qua nếu truyền `chapters`). Mặc định: 1
  - next_chapter (int | None): Ép số chương bắt đầu (khi dùng `count`). Mặc định: chương mới nhất + 1
  - chapters (list[int] | None): Danh sách số chương cụ thể cần viết (vd `[3, 4, 5, 6]` hoặc `[2, 12]`). Mặc định: None
  - fanout (bool): Bật Fan-Out song song nhiều Hồ Sơ độc lập + Serial-Merge Pha 3. Mặc định: True
  - max_parallel_dossiers (int): Số Hồ Sơ tối đa chạy song song mỗi đợt Fan-Out. Mặc định: 4
  - framing_mode (str): `"auto"` (mặc định) | `"standalone"` | `"open"` | `"middle"` | `"close"` (áp dụng khi viết 1 chương)
  - extra_notes (str): Ghi chú bổ sung của tác giả. Mặc định: ""
  - fix_warnings (bool): Tự sửa luôn cảnh báo 14 cổng. Mặc định: True
  - max_fix_rounds (int): Số vòng hậu kiểm sửa thêm tối đa sau lượt sửa gộp. Mặc định: 2
  - pipeline (bool): Khi chỉ có 1 Hồ Sơ nhiều chương (không Fan-Out), bật gối đầu Pha 3 || Pha 1. Mặc định: True
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


MODERN_EXEMPT_PRESETS = {"do-thi-viet-nam", "trinh-tham-kinh-di", "sci-fi"}
SKIP_DISCOVERY_DIRS = {
    ".git",
    "node_modules",
    "_template",
    "exports",
    "luu-tru",
    "chuong",
    "__pycache__",
}


def _discover_novel_dirs(ws_root: Path) -> list[Path]:
    """Find novel project directories containing novel-audit.config.json without hardcoding vault names."""
    found: list[Path] = []
    seen: set[Path] = set()

    novels_root = ws_root / "novels"
    if novels_root.is_dir():
        for p in sorted(novels_root.iterdir()):
            if p.is_dir() and not p.name.startswith(".") and (
                (p / "novel-audit.config.json").exists() or (p / "chuong").is_dir()
            ):
                rp = p.resolve()
                if rp not in seen:
                    seen.add(rp)
                    found.append(rp)

    for cfg_file in sorted(ws_root.glob("**/novel-audit.config.json")):
        if any(part in SKIP_DISCOVERY_DIRS or part.startswith(".") for part in cfg_file.parts):
            continue
        rp = cfg_file.parent.resolve()
        if rp not in seen:
            seen.add(rp)
            found.append(rp)

    return found


def _find_kit_assets(proj_dir: Path, ws_root: Path) -> tuple[Path, Path, Path, Path]:
    """Walk upward from proj_dir (and fallback to ws_root) to locate tools/ & hot-card generically."""
    search_roots: list[Path] = []
    for p in [proj_dir, *proj_dir.parents]:
        if p not in search_roots:
            search_roots.append(p)
        if p == ws_root:
            break
    if ws_root not in search_roots:
        search_roots.append(ws_root)

    kit_root: Path | None = None
    audit_script: Path | None = None
    sync_script: Path | None = None
    hot_card: Path | None = None

    for root in search_roots:
        cand_audit = root / "tools" / "audit-novel-chapter.py"
        cand_sync = root / "tools" / "sync-novel-chapter.py"
        if audit_script is None and cand_audit.exists():
            kit_root = root
            audit_script = cand_audit
            if cand_sync.exists():
                sync_script = cand_sync

        if hot_card is None:
            direct_card = root / "skills" / "ban-loi-nong-o1.md"
            if direct_card.exists():
                hot_card = direct_card
            else:
                for pat in ("*/*ban-loi-nong*.md", "*/*Bản lõi nóng*.md"):
                    matches = sorted(root.glob(pat))
                    if matches:
                        hot_card = matches[0]
                        break

        if audit_script and sync_script and hot_card:
            break

    if not audit_script or not audit_script.exists():
        raise FileNotFoundError(
            f"Không tìm thấy tools/audit-novel-chapter.py khi dò ngược từ {proj_dir}"
        )
    if not sync_script or not sync_script.exists():
        raise FileNotFoundError(
            f"Không tìm thấy tools/sync-novel-chapter.py khi dò ngược từ {proj_dir}"
        )
    if not hot_card or not hot_card.exists():
        raise FileNotFoundError(
            f"Không tìm thấy file Bản lõi nóng O(1) (*ban-loi-nong*.md / *Bản lõi nóng*.md) từ {proj_dir}"
        )

    return kit_root or ws_root, audit_script, sync_script, hot_card


def resolve_paths(project_arg: str) -> dict:
    ws_root = Path(WORKSPACES[0]).resolve() if WORKSPACES else Path.cwd().resolve()
    novels_root = ws_root / "novels"

    proj_dir: Path | None = None
    if project_arg.strip():
        cand = Path(project_arg)
        if cand.is_absolute() and cand.is_dir():
            proj_dir = cand.resolve()
        elif (ws_root / project_arg).is_dir():
            proj_dir = (ws_root / project_arg).resolve()
        elif (novels_root / project_arg).is_dir():
            proj_dir = (novels_root / project_arg).resolve()
        else:
            discovered = _discover_novel_dirs(ws_root)
            key = project_arg.strip().lower()
            exact = [p for p in discovered if p.name.lower() == key]
            partial = [p for p in discovered if key in p.name.lower()]
            if len(exact) == 1:
                proj_dir = exact[0]
            elif len(partial) == 1:
                proj_dir = partial[0]
            else:
                avail = ", ".join(p.name for p in discovered) or "(chưa có bộ nào)"
                raise FileNotFoundError(
                    f"Không tìm thấy thư mục dự án tiểu thuyết '{project_arg}'. Các bộ hiện có: {avail}"
                )
    else:
        found = _discover_novel_dirs(ws_root)
        if len(found) == 1:
            proj_dir = found[0]
        elif not found:
            raise FileNotFoundError(
                f"Chưa có bộ truyện nào có novel-audit.config.json trong {ws_root}."
            )
        else:
            names = ", ".join(p.name for p in found)
            raise ValueError(
                f"Có {len(found)} bộ truyện ({names}). Hãy truyền rõ tham số `project`."
            )

    cfg_path = proj_dir / "novel-audit.config.json"
    cfg: dict = {}
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}

    kit_root, audit_script, sync_script, hot_card = _find_kit_assets(proj_dir, ws_root)
    ledger_name = (cfg.get("paths") or {}).get("ledgerFile", "so-cai-nhat-quan.md")
    progress_name = (cfg.get("paths") or {}).get("progressJson", "tien-do.json")

    return {
        "ws_root": ws_root,
        "kit_root": kit_root,
        "proj_dir": proj_dir,
        "cfg": cfg,
        "audit_script": audit_script,
        "sync_script": sync_script,
        "hot_card": hot_card,
        "ledger": proj_dir / ledger_name,
        "progress_json": proj_dir / progress_name,
    }


def run_py(script: Path, cli_args: list[str], cwd: Path) -> tuple[int, str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(script), *cli_args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def fetch_context_pack(paths: dict, override_next: int | None = None) -> str:
    pack_cli = ["--project", str(paths["proj_dir"]), "--context-pack"]
    if override_next is not None:
        pack_cli += ["--next-chapter", str(override_next)]
    rc, pack_out, pack_err = run_py(paths["audit_script"], pack_cli, paths["ws_root"])
    if rc != 0:
        raise RuntimeError(f"Lỗi chạy --context-pack (rc={rc}): {pack_err or pack_out}")
    # Nếu nguồn dàn khung chỉ rõ Quyển mới (vd `dan-khung-q2-tap2.md`) trong khi chương cuối trên đĩa
    # vẫn thuộc Quyển cũ (vd `q1-c12.md`), tự đồng bộ prefix `q<V>-` trong đường dẫn mục tiêu.
    m_hdr = re.search(
        r"(##\s*1\.\s*Mục tiêu chương sắp viết:\s*`Chương\s+\d+:[^`]+`\s*→\s*`)([^`]+)(`)",
        pack_out,
    )
    m_out = re.search(
        r"-\s*\*\*Nguồn dàn khung:\*\*\s*`dan-khung-q(\d+)-[^`]+`",
        pack_out,
        flags=re.I,
    )
    if m_hdr and m_out:
        out_vol = m_out.group(1)
        old_rel = m_hdr.group(2).strip()
        new_rel = re.sub(r"(^|[/\\])q\d+-c", rf"\g<1>q{out_vol}-c", old_rel, count=1)
        if new_rel != old_rel:
            pack_out = pack_out[: m_hdr.start(2)] + new_rel + pack_out[m_hdr.end(2) :]
    return pack_out


def parse_target_from_pack(pack_text: str) -> tuple[int, str, str]:
    """Extract (chapter_num, chapter_title, relative_chapter_path) from --context-pack header."""
    m = re.search(
        r"##\s*1\.\s*Mục tiêu chương sắp viết:\s*`Chương\s+(\d+):\s*([^`]+)`\s*→\s*`([^`]+)`",
        pack_text,
    )
    if not m:
        raise RuntimeError(
            "Không trích xuất được mục tiêu chương từ output của --context-pack."
        )
    return int(m.group(1)), m.group(2).strip(), m.group(3).strip()


def parse_dossier_heading_from_pack(pack_text: str) -> str:
    """Extract the outline section/dossier heading (after `·`) from Mục 1 of --context-pack."""
    sec1 = extract_h2_section(pack_text, 1)
    m = re.search(r"-\s*\*\*Nguồn dàn khung:\*\*\s*`[^`]+`\s*·\s*(.+)", sec1)
    return m.group(1).strip() if m else ""


def extract_delta_block(chapter_text: str) -> str:
    m = re.search(r"(##\s*Continuity Delta[\s\S]*)$", chapter_text)
    return m.group(1).strip() if m else chapter_text[-1800:].strip()


def extract_h2_section(pack_text: str, section_num: int) -> str:
    pattern = rf"(^##\s+{section_num}\.\s+[\s\S]*?)(?=^##\s+\d+\.\s+|\Z)"
    m = re.search(pattern, pack_text, flags=re.MULTILINE)
    return m.group(1).strip() if m else ""


def replace_h2_section(pack_text: str, section_num: int, new_section: str) -> str:
    if not new_section.strip():
        return pack_text
    pattern = rf"(^##\s+{section_num}\.\s+[\s\S]*?)(?=^##\s+\d+\.\s+|\Z)"
    replacement = new_section.strip() + "\n\n"
    if re.search(pattern, pack_text, flags=re.MULTILINE):
        return re.sub(pattern, lambda _: replacement, pack_text, count=1, flags=re.MULTILINE)
    return pack_text.rstrip() + "\n\n" + new_section.strip() + "\n"


def splice_fresh_ledger_and_meta(pack_pre: str, fresh_pack: str) -> str:
    updated = pack_pre
    fresh_sec3 = extract_h2_section(fresh_pack, 3)
    fresh_sec7 = extract_h2_section(fresh_pack, 7)
    if fresh_sec3:
        updated = replace_h2_section(updated, 3, fresh_sec3)
    if fresh_sec7:
        updated = replace_h2_section(updated, 7, fresh_sec7)
    return updated


def build_prev_chapter_section(prev_ch_path: Path, tail_words: int = 320) -> str:
    """Build an exact Mục 2 snippet directly from a specific predecessor file (race-free inside Fan-Out)."""
    raw = prev_ch_path.read_text(encoding="utf-8")
    parts = re.split(r"\r?\n---\s*(?:\r?\n)+##\s+Continuity Delta", raw, maxsplit=1, flags=re.I)
    head_body = parts[0].strip()
    delta_raw = ("## Continuity Delta" + parts[1]).strip() if len(parts) == 2 else ""

    lines = head_body.splitlines()
    title = lines[0].lstrip("#").strip() if lines and lines[0].startswith("#") else prev_ch_path.stem
    body = "\n".join(lines[1:]).strip() if lines and lines[0].startswith("#") else head_body
    words = body.split()
    paras = [p.strip() for p in re.split(r"\r?\n\s*\r?\n", body) if p.strip()]
    picked: list[str] = []
    acc = 0
    for para in reversed(paras):
        picked.append(para)
        acc += len(para.split())
        if acc >= tail_words:
            break
    tail_snippet = "\n\n".join(reversed(picked))

    return (
        f"## 2. Chương liền trước trong cùng Hồ Sơ: `{prev_ch_path.name}` — {title} ({len(words)} chữ)\n\n"
        f"### Đoạn cuối nối mạch (~{acc} chữ · trọn đoạn)\n"
        f"{tail_snippet}\n\n"
        f"### Continuity Delta cuối chương\n"
        f"{delta_raw or '(chưa có)'}"
    )


def inject_pipeline_notice(pack_text: str, prev_ch_num: int) -> str:
    notice = (
        f"> ⚠️ **LƯU Ý PIPELINE GỐI ĐẦU:** Ảnh chụp Sổ Cái ở Mục 3 dưới đây được lấy ngay trước "
        f"Chương {prev_ch_num} trong lúc Clerk đang đồng bộ nền. **Mọi biến động mới nhất của "
        f"Chương {prev_ch_num} (mốc ngày/giờ Tầng B, số Hồ Sơ, Di Chứng Thực, Cross-Links vừa gieo) "
        f"đều đã chốt 100% trong `Continuity Delta` ở Mục 2 phía trên và LUÔN có quyền ưu tiên cao nhất.**\n\n"
    )
    m = re.search(r"^##\s+3\.", pack_text, flags=re.MULTILINE)
    if m:
        return pack_text[: m.start()] + notice + pack_text[m.start() :]
    return notice + pack_text


def inject_fanout_notice(
    pack_text: str,
    dossier_label: str,
    group_idx: int,
    total_groups: int,
    expected_prev_dossiers: int | None,
    sibling_labels: list[str],
) -> str:
    """Clarify isolation & expected archive counter for a dossier running in parallel Fan-Out."""
    counter_line = (
        f"- **Số Hồ Sơ dự kiến đã lưu TRƯỚC khi mở Hồ Sơ này:** `{expected_prev_dossiers}` hồ sơ "
        f"(khi chương khép Hồ Sơ này hoàn tất, cập nhật tăng +1 lên `{expected_prev_dossiers + 1}` hồ sơ trong `Continuity Delta`).\n"
        if expected_prev_dossiers is not None
        else ""
    )
    siblings_txt = "; ".join(sibling_labels) if sibling_labels else "(các hồ sơ khác trong batch)"
    notice = (
        f"> 🔀 **CHẾ ĐỘ FAN-OUT SONG SONG ({group_idx + 1}/{total_groups} · {dossier_label}):**\n"
        f"- Hồ Sơ này đang được viết **song song độc lập** với các Hồ Sơ khác trong cùng batch ({siblings_txt}); "
        f"Pha 3 Serial-Merge sẽ gộp tuần tự Sổ Cái & `tien-do.json` sau khi mọi Hồ Sơ chốt bản.\n"
        f"{counter_line}"
        f"- **Cách ly tuyệt đối:** Cấm tham chiếu các chi tiết nội bộ chưa viết của Hồ Sơ đứng trước trong cùng batch; "
        f"giữ đúng mốc ngày/giờ **Tầng B** theo dàn khung ở Mục 1 (chỉ dùng 1 ngày `DD/MM/YYYY` duy nhất là mốc Tầng B trong `Continuity Delta`).\n\n"
    )
    m = re.search(r"^##\s+3\.", pack_text, flags=re.MULTILINE)
    if m:
        return pack_text[: m.start()] + notice + pack_text[m.start() :]
    return notice + pack_text


def _extract_years(text: str) -> list[str]:
    """Extract distinct 4-digit historical/modern years (1000–2099) preserving order."""
    return list(dict.fromkeys(re.findall(r"\b(?:1\d{3}|20\d{2})\b", text)))


def _infer_tier_b_year(beat_only: str, pack_text: str) -> str | None:
    """Dynamically infer Tầng B current frame year from Tầng B markers in pack (zero hardcoded years)."""
    for scope in (beat_only, extract_h2_section(pack_text, 7), extract_h2_section(pack_text, 2), extract_h2_section(pack_text, 3)):
        if not scope:
            continue
        m = re.search(r"(?i)Tầng\s+B[^·\n\)]{0,100}?\b(1\d{3}|20\d{2})\b", scope)
        if m:
            return m.group(1)
        m_dt = re.search(r"\b\d{1,2}/\d{1,2}/(1\d{3}|20\d{2})\b", scope)
        if m_dt and scope is not beat_only:
            return m_dt.group(1)
    return None


def _extract_tier_a_era_hints(beat_only: str, pack_text: str) -> list[str]:
    """Extract Tầng A (story body) era years dynamically without hardcoding any calendar year."""
    # Priority 1: Explicit Tầng A / Thân Truyện markers inside this chapter's beat
    explicit_chunks: list[str] = []
    explicit_chunks.extend(re.findall(r"(?i)Tầng\s+A[^·\)\n]{0,120}", beat_only))
    explicit_chunks.extend(re.findall(r"(?i)Thân\s+Truyện[^\n:]{0,120}", beat_only))
    p1_years = _extract_years(" ".join(explicit_chunks))
    if p1_years:
        return p1_years

    # Priority 2: Dossier header line (`- **Nguồn dàn khung:** ... · ## ...`)
    dossier_head = parse_dossier_heading_from_pack(pack_text)
    p2_years = _extract_years(dossier_head)
    if p2_years:
        return p2_years

    # Priority 3: Strip Tầng B / Lời Dẫn / Ghi Chú Hậu Kiểm clauses, then inspect remaining beat text
    cleaned = re.sub(r"(?i)Tầng\s+B[^·\)\n]{0,120}", " ", beat_only)
    cleaned = re.sub(r"(?im)^\s*-\s*\*(?:Lời Dẫn|Ghi Chú Hậu Kiểm|Lời Bạt)[^\n]*$", " ", cleaned)
    p3_years = _extract_years(cleaned)
    if p3_years:
        return p3_years

    # Priority 4: Fallback to all years in beat_only (filter Tầng B year ONLY if distinct historical years also exist)
    all_years = _extract_years(beat_only)
    tier_b_year = _infer_tier_b_year(beat_only, pack_text)
    if tier_b_year:
        non_b = [y for y in all_years if y != tier_b_year]
        if non_b:
            return non_b
    return all_years


def detect_dossier_framing(pack_text: str, framing_override: str = "auto") -> dict:
    """Detect dossier framing role (`standalone`/`open`/`middle`/`close`) and dynamic Tầng A era years."""
    mode = (framing_override or "auto").strip().lower()
    sec1 = extract_h2_section(pack_text, 1)
    beat_only = re.split(
        r"^>\s*\*\*ĐIỂM DỪNG CỨNG|^###\s+Kỷ luật khóa cứng",
        sec1,
        maxsplit=1,
        flags=re.MULTILINE,
    )[0]

    if mode == "standalone":
        needs_intro, needs_outro = True, True
    elif mode == "open":
        needs_intro, needs_outro = True, False
    elif mode == "middle":
        needs_intro, needs_outro = False, False
    elif mode == "close":
        needs_intro, needs_outro = False, True
    else:
        needs_intro = bool(
            re.search(r"(?i)(?:Lời Dẫn|Mở đầu lưu trữ|Hồ sơ mở đầu)", beat_only)
        )
        needs_outro = bool(
            re.search(r"(?i)(?:Ghi Chú Hậu Kiểm|Lời Bạt|Kết HS\d+|Hậu kiểm\s*\()", beat_only)
        )
        if needs_intro and needs_outro:
            mode = "standalone"
        elif needs_intro:
            mode = "open"
        elif needs_outro:
            mode = "close"
        else:
            mode = "middle"

    tier_a_years = _extract_tier_a_era_hints(beat_only, pack_text)
    dossier_heading = parse_dossier_heading_from_pack(pack_text)

    return {
        "mode": mode,
        "needs_intro": needs_intro,
        "needs_outro": needs_outro,
        "is_standalone": needs_intro and needs_outro,
        "era_hints": tier_a_years,
        "dossier_heading": dossier_heading,
    }


def group_items_into_dossiers(items: list[dict]) -> list[list[dict]]:
    """Group pre-packed chapter items into independent dossiers (preserving sequential order inside each dossier)."""
    groups: list[list[dict]] = []
    heading_to_group_idx: dict[str, int] = {}

    for item in items:
        framing = item["framing"]
        ch_num = item["ch_num"]
        heading = (framing.get("dossier_heading") or "").strip()

        # Standalone 1-chapter dossier is ALWAYS its own independent group (even under a shared volume heading)
        if framing["is_standalone"]:
            groups.append([item])
            continue

        # Multi-chapter dossier (`open` / `middle` / `close`):
        # If heading matches an existing open/non-closed dossier group and this item isn't starting a new `open`, append to it.
        if heading and heading in heading_to_group_idx:
            g_idx = heading_to_group_idx[heading]
            prev_last = groups[g_idx][-1]
            if not framing["needs_intro"] and not prev_last["framing"]["needs_outro"]:
                groups[g_idx].append(item)
                continue

        # Otherwise start a new group (or attach `middle`/`close` without heading to the immediately preceding unclosed group)
        if not heading and not framing["needs_intro"] and groups and not groups[-1][-1]["framing"]["needs_outro"]:
            groups[-1].append(item)
            continue

        groups.append([item])
        if heading:
            heading_to_group_idx[heading] = len(groups) - 1

    return groups


def estimate_current_dossier_count(paths: dict, pack_text: str) -> int | None:
    """Estimate current stored Hồ Sơ count from the latest written chapter's Continuity Delta or Sổ Cái."""
    sec2 = extract_h2_section(pack_text, 2)
    m = re.search(r"(?:tổng số\s+Hồ Sơ[^0-9\n]{0,20}|đã lưu trữ\s+)(\d+)", sec2, flags=re.I)
    if not m:
        m = re.search(r"(\d+)\s*Hồ Sơ\b", sec2, flags=re.I)
    if m:
        return int(m.group(1))
    if paths["ledger"].exists():
        ltxt = paths["ledger"].read_text(encoding="utf-8")
        m2 = re.search(r"Hồ Sơ đã lưu[^\n]*\|\s*`?(\d+)`?\s*hồ sơ", ltxt, flags=re.I)
        if m2:
            return int(m2.group(1))
    return None


def get_length_bounds(cfg: dict, framing: dict) -> tuple[int, int, int]:
    """Return (min_w, target_max_w, hard_max_w) tailored for standalone 1-ch dossier vs multi-ch chapter."""
    len_cfg = cfg.get("length", {}) if isinstance(cfg, dict) else {}
    min_w = int(len_cfg.get("minWords") or 2000)
    soft_max_w = int(len_cfg.get("softMaxWords") or 3400)
    hard_max_w = int(len_cfg.get("maxWords") or max(soft_max_w, 4200))

    if framing.get("is_standalone"):
        target_max_w = min(hard_max_w - 150, max(soft_max_w + 450, 3800))
        target_min_w = max(min_w, 2600)
        return target_min_w, target_max_w, hard_max_w

    return min_w, soft_max_w, hard_max_w


def is_milestone_chapter(cfg: dict, ch_num: int) -> bool:
    oa_cfg = cfg.get("outlineAudit", {}) if isinstance(cfg, dict) else {}
    m_list = oa_cfg.get("milestoneChapters") or []
    if m_list:
        return ch_num in m_list
    return ch_num > 0 and (ch_num % 6 == 0)


def read_pending_milestones(paths: dict) -> str:
    pj = paths["progress_json"]
    if not pj.exists():
        return "(Không có tien-do.json)"
    try:
        data = json.loads(pj.read_text(encoding="utf-8"))
        rows = []
        for m in data.get("milestones") or []:
            if m.get("status") != "done":
                rows.append(f"- `{m.get('id')}` ({m.get('status')}): {m.get('title')}")
        return "\n".join(rows) if rows else "(Tất cả milestone hiện tại đã done)"
    except Exception:
        return "(Không đọc được milestones từ tien-do.json)"


def build_pronoun_rule_text(cfg: dict) -> str:
    pro_cfg = cfg.get("pronouns", {}) if isinstance(cfg, dict) else {}
    forbid_kinship = bool(pro_cfg.get("forbidRuralKinship", False))
    if forbid_kinship:
        return (
            "Cấm từ họ hàng nông thôn Việt (`bác`, `chú` kể cả trong `bác bỏ`), cấm trộn `tôi – ngươi`, "
            "giữ nhất quán 100% bảng xưng hô trong Mục 4."
        )
    return (
        "Dùng xưng hô vùng miền / đời thường Việt Nam tự nhiên đúng vai vế (`chú`, `bác`, `cô`, `ông`, `bà`, "
        "`anh`, `chị`, `cháu`, `mày`, `tao`…) phù hợp từng thời đại/địa phương của Hồ Sơ; cấm `tôi – ngươi` "
        "và **bắt buộc khóa chặt nhất quán đại từ trong cùng một cặp nhân vật** (cấm nhảy `cháu → tôi → cháu` "
        "hoặc đổi xưng hô vô cớ giữa cùng một cảnh hội thoại)."
    )


def build_mature_horror_text(cfg: dict) -> tuple[str, str]:
    """Return (writer_directive, critic_directive) when style.matureHorror is enabled in config."""
    style_cfg = cfg.get("style", {}) if isinstance(cfg, dict) else {}
    if not bool(style_cfg.get("matureHorror", False)):
        return "", ""
    writer_block = (
        "\n   - **CHUẨN KINH DỊ TRƯỞNG THÀNH 18+ CHO TẦNG A (*Mature Folk Horror* — chỉ áp dụng Tầng A, giữ Tầng B điềm tĩnh làm đối trọng):** "
        "(a) **Cấm cắt cảnh né giây ghê nhất (*Zero Off-Screen Cop-Out*):** tả thẳng cận cảnh giác quan vật lý "
        "(mùi tử khí, phân hủy, máu/dịch, da thịt bóc lỏng, khớp xương trật/gãy, dị vật cựa dưới da, cơn đói xé ruột) "
        "bằng văn chương lạnh lùng, sắc nét — không gore bắn máu vô nghĩa hay la hét giật gân; "
        "(b) **Nhục cảm lạnh & mặt tối người lớn (*Sensual-Macabre · Dark Adult Taboo*):** khai thác góc tối tâm lý trưởng thành "
        "(ghen tuông xác thịt, ngoại tình thủ tiêu, chiếm hữu bệnh hoạn, bạo lực kín giữa ruột thịt, dục vọng trộn tử khí — "
        "tuyệt đối KHÔNG khiêu dâm thô tục câu view); "
        "(c) **Kết cục tàn khốc/đắt giá (`>= 60%` hồ sơ):** hạn chế kiểu công an/y tế khép gọn quá êm, ưu tiên cái giá máu thịt "
        "hoặc tâm thần vĩnh viễn cho đúng chất kinh dị trưởng thành (trừ các hồ sơ dàn khung định vị thuần bi thương thơ mộng)."
    )
    critic_block = (
        "\n   - **Kiểm chuẩn Kinh Dị Trưởng Thành 18+ Tầng A (nếu hồ sơ thuộc tông kinh dị/nhục thể/tội lỗi):** "
        "BẮT LỖI P1 ngay nếu tác giả cắt cảnh né giây ghê nhất (*off-screen cop-out* kiểu nghe qua vách/ngất đi rồi sáng ra tóm tắt), "
        "tả thân xác/hậu quả quá 'hiền' kiểu truyền hình, hoặc ép kết cục công an/y tế an toàn quá mức so với dàn khung — "
        "đồng thời giữ ranh giới văn chương sắc lạnh (không gore rác hay thô tục)."
    )
    return writer_block, critic_block


def build_framing_instructions(framing: dict) -> str:
    mode = framing["mode"]
    if mode == "standalone":
        return (
            "**CẤU TRÚC KHUNG 3 PHẦN BẮT BUỘC (HỒ SƠ ĐỘC LẬP 1 CHƯƠNG):**\n"
            "1. **Lời Dẫn Lưu Trữ (`180–320` chữ):** Viết bằng khối trích dẫn `> ...` ngay dưới tiêu đề H1 (giọng Ngôi 1 của Người Lưu Trữ Tầng B — điềm tĩnh, chừng mực; dùng văn xuôi thuần Việt gọn sạch kiểu `> Hồ sơ số XX, Ngăn Y — Tên Ngăn.`; **CẤM** mọi dấu `*`, dấu chấm giữa `·`, ngoặc đơn `(...)`, nháy đơn `'...'`, ký hiệu `&`, dấu `/` hay ngày tháng số `DD/MM/YYYY`; giới thiệu mã hồ sơ, nguồn tư liệu, bút phê nếu có).\n"
            "2. Tách sang phần tiếp theo bằng **dòng trống chuyển đoạn** (**TUYỆT ĐỐI CẤM** dùng `* * *`, `***` hay `---`).\n"
            "3. **Thân Truyện Độc Lập (phần trọng tâm):** Giọng kể/bối cảnh/thời đại riêng hoàn toàn của nhân chứng hoặc câu chuyện Tầng A. Tuyệt đối KHÔNG để Người Lưu Trữ Tầng B nhảy ngang bình luận phá nhịp giữa thân truyện. Kết trọn vẹn câu chuyện với dư âm lạnh gáy/ám ảnh.\n"
            "4. Tách sang Lời Bạt bằng **dòng trống chuyển đoạn** (KHÔNG dùng `* * *` hay `---`).\n"
            "5. **Ghi Chú Hậu Kiểm (`150–280` chữ):** Viết bằng văn xuôi thường (KHÔNG dùng bất kỳ dấu `*` nào), mở đầu tự nhiên bằng dòng `Ghi chú hậu kiểm — ...` (tránh lặp ngày lịch số quá giới hạn config). Kiểm chứng báo cũ/sổ điền dã, lướt Cross-Link cực nhẹ (1–2 câu nếu dàn khung yêu cầu), và khép bằng một dư âm/Plot Twist Cameo gọn lạnh (nếu dàn khung có) — tuyệt đối KHÔNG giảng giải cơ chế siêu nhiên và KHÔNG chất đống lời nguyền nặng nề lên Người Lưu Trữ."
        )
    if mode == "open":
        return (
            "**CẤU TRÚC KHUNG 2 PHẦN BẮT BUỘC (CHƯƠNG MỞ HỒ SƠ NHIỀU CHƯƠNG):**\n"
            "1. **Lời Dẫn Lưu Trữ (`180–300` chữ):** Viết bằng khối trích dẫn `> ...` ngay dưới tiêu đề H1 (giọng Ngôi 1 Tầng B; dòng mở gọn sạch kiểu `> Hồ sơ số XX, Ngăn Y — Tên Ngăn.`, **CẤM** dấu `*`, `·`, `(...)`, `'...'`, `&`, `/`).\n"
            "2. Tách sang Thân Truyện bằng **dòng trống chuyển đoạn** (**TUYỆT ĐỐI CẤM** dùng `* * *`, `***` hay `---`).\n"
            "3. **Thân Truyện Phần 1:** Dựng trọn vẹn bối cảnh thời đại Tầng A và đẩy căng thẳng tới đúng ĐIỂM DỪNG CỨNG (cliffhanger sắc). **TUYỆT ĐỐI KHÔNG** viết Ghi Chú Hậu Kiểm / Lời Bạt ở cuối chương này!"
        )
    if mode == "close":
        return (
            "**CẤU TRÚC KHUNG 2 PHẦN BẮT BUỘC (CHƯƠNG KHÉP HỒ SƠ NHIỀU CHƯƠNG):**\n"
            "1. **Thân Truyện Phần Kết:** Mở thẳng vào mạch chuyện đang bỏ ngỏ từ chương trước (**TUYỆT ĐỐI KHÔNG** chèn Lời Dẫn Lưu Trữ `> ...` ở đầu chương!), đưa hồ sơ đến cao trào và kết cục trọn vẹn.\n"
            "2. Tách sang Lời Bạt bằng **dòng trống chuyển đoạn** (**TUYỆT ĐỐI CẤM** dùng `* * *`, `***` hay `---`).\n"
            "3. **Ghi Chú Hậu Kiểm (`150–280` chữ):** Văn xuôi thường mở đầu bằng `Ghi chú hậu kiểm — ...` (KHÔNG dùng bất kỳ dấu `*` nào), đối chiếu tư liệu/Cross-Links nhẹ và dư âm/Plot Twist Cameo gọn lạnh — không giảng giải luật siêu nhiên."
        )
    return (
        "**CẤU TRÚC CHƯƠNG GIỮA HỒ SƠ NHIỀU CHƯƠNG:**\n"
        "- Viết **Thân Truyện thuần túy**, nối thẳng mạch đang dang dở từ chương trước và dừng chính xác ở ĐIỂM DỪNG CỨNG (KHÔNG dùng `* * *` hay bất kỳ dấu `*` nào).\n"
        "- **TUYỆT ĐỐI KHÔNG** chèn Lời Dẫn Lưu Trữ `> ...` ở đầu chương và **TUYỆT ĐỐI KHÔNG** chèn Ghi Chú Hậu Kiểm ở cuối chương."
    )


def extra_local_lint(
    chapter_text: str,
    words_with_h1: int,
    cfg: dict,
    framing: dict,
) -> list[str]:
    """Zero-token local checks specifically calibrated for Anthology / Folklore Archive chapters."""
    body = re.split(r"\r?\n---\s*(?:\r?\n)+##\s*Continuity Delta", chapter_text, maxsplit=1)[0]
    body_no_h1 = re.sub(r"^#\s+[^\r\n]+\r?\n+", "", body, count=1).strip()
    min_w, target_max_w, hard_max_w = get_length_bounds(cfg, framing)
    preset = str(cfg.get("genrePreset", "trinh-tham-kinh-di")).lower()
    findings: list[str] = []

    if words_with_h1 < min_w:
        findings.append(
            f"[LOCAL · Độ dài] Chương chỉ dài {words_with_h1} chữ (dưới ngưỡng tối thiểu {min_w} chữ — "
            f"hãy bung cảnh sâu hơn bằng chi tiết giác quan/đối thoại thật, không đệm chữ rỗng)."
        )
    elif words_with_h1 > target_max_w:
        findings.append(
            f"[LOCAL · Độ dài] Chương dài {words_with_h1} chữ (vượt mục tiêu {target_max_w} chữ / trần {hard_max_w} chữ — "
            f"hãy cắt gọn mượt về {min_w}–{target_max_w - 30} chữ)."
        )

    non_empty_lines = [ln.strip() for ln in body_no_h1.splitlines() if ln.strip()]
    first_nonempty = non_empty_lines[0] if non_empty_lines else ""
    has_blockquote_intro = first_nonempty.startswith(">")
    has_story_body = any(not ln.startswith(">") for ln in non_empty_lines)
    has_outro_heading = bool(re.search(r"(?im)^ghi\s+chú\s+hậu\s+kiểm\b", body_no_h1))

    if framing["needs_intro"] and not has_blockquote_intro:
        findings.append(
            "[LOCAL · Khung Lời Dẫn] Chương mở Hồ Sơ thiếu khối trích dẫn `> ...` (Lời Dẫn Lưu Trữ) ngay sau tiêu đề H1."
        )
    if framing["needs_intro"] and not has_story_body:
        findings.append(
            "[LOCAL · Khung Lưu Trữ] Thiếu phần Thân Truyện Độc Lập (văn xuôi thường, không bắt đầu bằng `>`) sau khối Lời Dẫn."
        )
    if (not framing["needs_intro"]) and has_blockquote_intro:
        findings.append(
            "[LOCAL · Khung Lời Dẫn] Chương giữa/khép Hồ Sơ KHÔNG được mở đầu bằng khối Lời Dẫn `> ...`."
        )
    if framing["needs_outro"] and not has_outro_heading:
        findings.append(
            "[LOCAL · Khung Lời Bạt] Chương khép Hồ Sơ cần có đoạn mở đầu bằng `Ghi chú hậu kiểm — ...` (tách bằng dòng trống, không dùng `* * *` hay in nghiêng `*...*`)."
        )
    if (not framing["needs_outro"]) and has_outro_heading:
        findings.append(
            "[LOCAL · Khung Lời Bạt] Chương mở/giữa Hồ Sơ nhiều chương KHÔNG được chèn đoạn `Ghi chú hậu kiểm` ở cuối."
        )
    if "*" in body_no_h1:
        findings.append(
            "[LOCAL · Sạch dấu sao TTS] Còn ký tự `*` trong thân chương (cấm sạch `*...*`, `**...**`, `* * *` để TTS đọc file `.md` không đọc thành 'sao')."
        )

    for m in re.finditer(r"“[^”\n]*\(tháng\s+[^)]+\)[^”\n]*”", body):
        findings.append(
            f"[LOCAL · Thoại có chú thích tháng] Không đặt '(tháng ...)' trong lời thoại: {m.group(0)[:90]}"
        )

    stutter_re = re.compile(r"(?i)\b(đều đều|rào rào|keng keng|ngà ngà|là là|phăm phăm)\b")
    for m in stutter_re.finditer(body_no_h1):
        start = max(0, m.start() - 25)
        end = min(len(body_no_h1), m.end() + 25)
        snippet = body_no_h1[start:end].replace("\n", " ")
        findings.append(
            f"[LOCAL · Từ láy vấp TTS] '{m.group(0)}' trong: ...{snippet}... "
            f"(đổi sang từ thuần tự nhiên như 'đều đặn', 'rào rạt', 'vang khẽ'…)"
        )

    if preset not in MODERN_EXEMPT_PRESETS:
        modern_re = re.compile(
            r"(?i)\b(?:ô-xít|oxit|đối lưu|địa chất|tần số|bazan|bavia|ê-tô|đặc vụ|"
            r"hóa học|vật lý|tâm lý học|dữ liệu|kỹ thuật số)\b"
        )
        for m in modern_re.finditer(body):
            start = max(0, m.start() - 25)
            end = min(len(body), m.end() + 25)
            snippet = body[start:end].replace("\n", " ")
            findings.append(
                f"[LOCAL · Từ hiện đại lạc thời đại] '{m.group(0)}' trong: ...{snippet}..."
            )

    tech_report_re = re.compile(
        r"(?i)\b(?:không trở kháng|trở kháng|lõi ferit|điện dung|trục trống đảo pha|"
        r"trường định pha|khe hở gốm cách điện|đốt sống ngực thứ|biên độ dao động|"
        r"nhiễu điện từ|véc-tơ|vectơ|phương trình sóng)\b"
    )
    for m in tech_report_re.finditer(body):
        start = max(0, m.start() - 25)
        end = min(len(body), m.end() + 25)
        snippet = body[start:end].replace("\n", " ")
        findings.append(
            f"[LOCAL · Văn báo cáo kỹ thuật] '{m.group(0)}' trong: ...{snippet}... "
            f"(đổi sang hình ảnh giác quan/từ đời thường trực quan hơn)"
        )

    frac_sec_matches = re.findall(
        r"(?i)(?:(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín)\s+phần\s+(?:mười|trăm)\s+giây|\b0,[1-9]\s*(?:giây|s)\b)",
        body,
    )
    if len(frac_sec_matches) >= 3:
        findings.append(
            f"[LOCAL · Chẻ nhỏ thời gian quá mức] Phát hiện {len(frac_sec_matches)} lần chia phần mười/trăm giây "
            f"({', '.join(frac_sec_matches[:5])}) — đổi sang 'một nhịp tim / nửa hơi thở / chớp mắt'."
        )

    # Dual-Timeline G10 Guard: Continuity Delta should ONLY use DD/MM/YYYY for Tầng B
    delta_parts = re.split(r"\r?\n---\s*(?:\r?\n)+##\s*Continuity Delta", chapter_text, maxsplit=1)
    if len(delta_parts) == 2:
        delta_dates = re.findall(r"\b\d{1,2}/\d{1,2}/(\d{3,4})\b", delta_parts[1])
        distinct_years = list(dict.fromkeys(delta_dates))
        if len(distinct_years) >= 2:
            findings.append(
                f"[LOCAL · Khóa Timeline 2 Tầng (G10)] Continuity Delta đang chứa nhiều năm DD/MM/YYYY khác nhau "
                f"({', '.join(distinct_years)}) — chỉ giữ DD/MM/YYYY cho mốc Tầng B; mốc thời đại Tầng A trong ngoặc "
                f"phải viết dạng 'tháng MM/YYYY' hoặc 'năm YYYY' để Cổng 10 không bắt nhầm nhảy năm!"
            )

    return findings


def _is_inter_chapter_gate(msg: str) -> bool:
    return bool(re.match(r"^\s*\[G10\s*·\s*Timeline\]|^\s*\[G11\s*·\s*Tồn kho", msg))


def run_audit_once(
    paths: dict,
    ch_filename: str,
    ch_abs_path: Path,
    ch_num: int,
    framing: dict,
    defer_inter_chapter_gates: bool = False,
) -> dict:
    """Run audit-novel-chapter.py --json ONCE + local anthology lint.

    When `defer_inter_chapter_gates=True` (cross-dossier boundary chapter during parallel Fan-Out),
    transient G10/G11 messages against unfinished sibling dossiers are separated into `deferred_gates`
    and strictly enforced during Pha 3 Serial-Merge once all files are complete on disk.
    """
    rc, out_json_raw, err_txt = run_py(
        paths["audit_script"],
        ["--project", str(paths["proj_dir"]), "--chapter", ch_filename, "--json"],
        paths["ws_root"],
    )
    errors: list[str] = []
    warnings: list[str] = []
    deferred_gates: list[str] = []
    words_h1 = 0
    ledger_warn = ""
    forward_due = is_milestone_chapter(paths["cfg"], ch_num)

    try:
        parsed = json.loads(out_json_raw)
        if parsed.get("forwardAuditDue"):
            forward_due = True
        ledger_warn = str((parsed.get("ledger") or {}).get("warning") or "")
        chapters = parsed.get("chapters") or parsed.get("results") or []
        if chapters:
            c0 = chapters[0]
            raw_errors = list(c0.get("errors") or [])
            raw_warnings = list(c0.get("warnings") or [])
            words_h1 = int(c0.get("wordsWithH1") or 0)
            if defer_inter_chapter_gates:
                for e in raw_errors:
                    if _is_inter_chapter_gate(e):
                        deferred_gates.append(f"ERR(deferred): {e}")
                    else:
                        errors.append(e)
                for w in raw_warnings:
                    if _is_inter_chapter_gate(w):
                        deferred_gates.append(f"WARN(deferred): {w}")
                    else:
                        warnings.append(w)
            else:
                errors = raw_errors
                warnings = raw_warnings
    except Exception:
        if rc != 0:
            errors = [err_txt or out_json_raw or f"audit-novel-chapter.py exit={rc}"]

    chapter_text = ch_abs_path.read_text(encoding="utf-8")
    local_issues = extra_local_lint(chapter_text, words_h1, paths["cfg"], framing)

    lines: list[str] = []
    for e in errors:
        lines.append(f"ERR:  {e}")
    for w in warnings:
        lines.append(f"WARN: {w}")
    if ledger_warn:
        lines.append(f"LEDGER: {ledger_warn}")
    for loc in local_issues:
        lines.append(loc)

    return {
        "exit_code": rc,
        "words_h1": words_h1,
        "errors": errors,
        "warnings": warnings,
        "deferred_gates": deferred_gates,
        "local_issues": local_issues,
        "ledger_warn": ledger_warn,
        "forward_audit_due": forward_due,
        "report_text": "\n".join(lines).strip(),
    }


def format_audit_for_fix(audit_info: dict, fix_warnings: bool) -> str:
    lines: list[str] = []
    for e in audit_info["errors"]:
        lines.append(f"- [14-CỔNG · LỖI CỨNG] {e}")
    if fix_warnings:
        for w in audit_info["warnings"]:
            lines.append(f"- [14-CỔNG · CẢNH BÁO] {w}")
    for loc in audit_info["local_issues"]:
        lines.append(f"- {loc}")
    return "\n".join(lines).strip()


def format_critic_issues(tag: str, critic_res: dict) -> str:
    issues = critic_res.get("issues") or []
    if critic_res.get("passed") or not issues:
        return ""
    rows = []
    for it in issues:
        quote = (it.get("quote") or "").strip()
        q_part = f" (Đoạn: {quote})" if quote else ""
        rows.append(
            f"- [{tag} · {it.get('severity', 'P1')} · {it.get('category', '')}] "
            f"{it.get('reason', '')}{q_part} → Cách vá: {it.get('fix', '')}"
        )
    return "\n".join(rows).strip()


def fallback_refresh_dashboard(paths: dict) -> None:
    """Safety net: rebuild custom Dashboard nếu dừng giữa batch sau --skip-build."""
    cfg = paths["cfg"]
    dash_cfg = (cfg.get("paths") or {}).get("dashboardScript")
    if not dash_cfg:
        return
    cand = Path(str(dash_cfg))
    for base in (paths["ws_root"], paths["kit_root"], paths["proj_dir"]):
        dash_script = cand if cand.is_absolute() else (base / cand)
        if dash_script.exists():
            run_py(dash_script, [], paths["ws_root"])
            return


WRITER_SCHEMA = {
    "type": "object",
    "properties": {
        "chapter_path": {"type": "string"},
        "chapter_title": {"type": "string"},
        "summary": {"type": "string"},
        "framing_mode": {"type": "string"},
        "cross_links_touched": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["chapter_path", "chapter_title", "summary"],
}

CRITIC_SCHEMA = {
    "type": "object",
    "properties": {
        "passed": {"type": "boolean"},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string"},
                    "category": {"type": "string"},
                    "quote": {"type": "string"},
                    "reason": {"type": "string"},
                    "fix": {"type": "string"},
                },
                "required": ["severity", "category", "reason", "fix"],
            },
        },
    },
    "required": ["passed", "issues"],
}

RECONCILE_SCHEMA = {
    "type": "object",
    "properties": {
        "fixed": {"type": "boolean"},
        "note": {"type": "string"},
    },
    "required": ["fixed", "note"],
}

CLERK_SCHEMA = {
    "type": "object",
    "properties": {
        "giaiDoan": {"type": "string"},
        "mocNienBieu": {"type": "string"},
        "logSummary": {"type": "string"},
        "ledger_updated": {"type": "boolean"},
        "canhGioiMain": {"type": "string"},
        "danhTinhDangDung": {"type": "string"},
        "milestoneUpdates": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "status": {"type": "string"},
                },
                "required": ["id", "status"],
            },
        },
    },
    "required": ["giaiDoan", "mocNienBieu", "logSummary", "ledger_updated"],
}


async def write_anthology_phase1(
    paths: dict,
    hot_card_text: str,
    pack_out: str,
    framing: dict,
    ch_num: int,
    ch_title: str,
    ch_abs_path: Path,
    extra_notes: str,
    pipelined_prev_ch: int | None = None,
) -> tuple:
    """Phase 1: Anthology Writer (inherit) writes full chapter + Tầng B Continuity Delta."""
    min_w, target_max_w, hard_max_w = get_length_bounds(paths["cfg"], framing)
    pronoun_rule = build_pronoun_rule_text(paths["cfg"])
    mature_writer_block, _ = build_mature_horror_text(paths["cfg"])
    framing_rules = build_framing_instructions(framing)
    era_hint_str = (
        ", ".join(framing["era_hints"])
        if framing.get("era_hints")
        else "đúng năm ghi trong dàn khung"
    )
    pack_for_writer = (
        inject_pipeline_notice(pack_out, pipelined_prev_ch)
        if pipelined_prev_ch is not None
        else pack_out
    )

    notes_block = (
        f"\n## Ghi chú bổ sung từ tác giả\n{extra_notes.strip()}\n"
        if extra_notes.strip()
        else ""
    )

    writer_standing = (
        "Bạn là tác giả văn học linh dị dân gian / tuyển tập hồ sơ chuyên nghiệp tuân thủ "
        "nghiêm ngặt chế độ O(1). CẤM đọc toàn bộ `tien-do.json`, `story-bible.md`, "
        "`so-cai-nhat-quan.md`, `dan-khung-*.md`, hay toàn bộ chương cũ (chỉ dùng tìm kiếm/grep "
        "chọn lọc nếu cần kiểm chứng một chi tiết callback/Cross-Link cụ thể). Trả lời mọi ghi chú bằng tiếng Việt."
    )

    writer_prompt = f"""Viết hoàn chỉnh **Chương {ch_num}: {ch_title}** (chế độ **Kho Sưu Tầm Mở / Anthology**) và ghi trực tiếp ra file `{ch_abs_path}`.

### Luật nền tảng chung (Bản lõi nóng — áp dụng kỷ luật văn chương & sạch TTS)
{hot_card_text}

### Quy Tắc Chuyên Biệt Chế Độ Anthology / Kho Sưu Tầm Mở (ƯU TIÊN CAO HƠN CÁC MỤC CHIẾN ĐẤU DÀI KỲ)
{framing_rules}

### Gói ngữ cảnh phẫu thuật O(1) (`--context-pack`)
{pack_for_writer}
{notes_block}

### Yêu cầu kỹ thuật bắt buộc trước khi gọi `finish`
1. **Độ dài thân chương + H1:** khóa trong khoảng **{min_w}–{target_max_w - 30} chữ** (tuyệt đối KHÔNG vượt quá {target_max_w} chữ / trần {hard_max_w} chữ). Không đệm tả cảnh thừa, không tua nhanh cao trào, dừng chính xác ở ĐIỂM DỪNG CỨNG.
2. **Xác thực thời đại Tầng A (`{era_hint_str}`):** Từng chi tiết sinh hoạt, phương tiện, ánh sáng, tiền tệ, khẩu khí vùng miền trong Thân Truyện Độc Lập phải khớp 100% bối cảnh lịch sử–địa phương của Hồ Sơ đó — **CẤM đồ công nghệ/ngôn ngữ hiện đại đi trước thời đại**.
3. **Phân tách giọng kể 2 tầng & Không khí dân gian–tâm lý:**
   - Giọng Tầng B (Người Lưu Trữ): điềm tĩnh, cổ kính vừa đủ, chừng mực, văn phong khảo cứu.
   - Giọng Tầng A (Nhân chứng / câu chuyện độc lập): đổi hẳn khẩu khí, nhịp thở, sắc thái cảm xúc đúng chất Hồ Sơ này (mộc mạc, tội lỗi, ám ảnh sông nước / đường đêm / bao cấp / đô thị…). Tuyệt đối không dùng jumpscare rẻ tiền hay triết lý sáo rỗng.{mature_writer_block}
4. **Kỷ luật *Mystery Folklore*, Cross-Links & *Plot Twist Cameo*:**
   - Cấm giảng giải cơ chế siêu nhiên thành bảng luật/giáo trình; cấm kéo về âm mưu trùm cuối hay đại kết thúc vũ trụ; tuyệt đối `0` rò rỉ Lore Loại 2.
   - Cross-Links (nếu dàn khung có) chỉ lướt tự nhiên 1–2 câu như hạt bụi cho độc giả tinh mắt tự ghép.
   - Plot Twist Cameo ở cuối Lời Bạt (nếu có): cực gọn, lạnh gáy, bỏ ngỏ tinh tế (1–3 câu), KHÔNG chất đống lời nguyền nặng nề lên Người Lưu Trữ.
5. **Xưng hô & Ngoại hình bất biến:** {pronoun_rule} Khớp tuyệt đối trái/phải mọi vết sẹo, nốt ruồi, vết bớt, tay thuận trong Sổ Cái Mục 3.
6. **Vệ sinh TTS, Chuẩn Viết Hoa & Cú pháp thuần Việt:** Ngoặc kép cong `“...”`, dấu ba chấm `…`, **CẤM** dấu phẩy đóng ngoặc kiểu tiếng Anh `,”`, **CẤM TUYỆT ĐỐI mọi dấu `*`** (`*in nghiêng*`, `**bold**`, `* * *` — chuyển cảnh chỉ dùng dòng trống + câu neo thời gian/không gian để TTS không đọc thành "sao"), **CẤM** dấu `/`, `·`, `&`, ngoặc đơn `(...)`, nháy đơn `'...'`, `...` ASCII, vạch `---` giữa thân chương, tượng thanh tiếng Anh viết hoa, phá tường thứ 4 (`Quyển Một/Hai`), hay `` `code` `` trong thân chương; **chỉ viết hoa danh từ riêng chuẩn tiếng Việt** (cấm Title Case kiểu skill game cho khái niệm chung); kiềm chế `! <= 30`, `!! <= 3`, `lập tức <= 5`; tránh lặp tên riêng/biệt danh đụng từ thường cùng vế câu, tránh mâu thuẫn cảm giác–nhiệt độ nội câu, tránh từ láy trùng âm đôi vấp TTS (`đều đều`, `rào rào`, `ngà ngà`, `là là`, `keng keng`), sạch 100% Danh sách Đen (`không chỉ... mà còn`, `một cách `, `chạy dọc sống lưng`, `lạnh sống lưng`, `tựa hồ`, `nhất thời`, `không khỏi`, `bất giác`, `thầm nghĩ`, `bỗng dưng`, `quả nhiên`, `đồng tử co rút mạnh`).
7. **Khóa ngày–giờ 3 tầng:** `0` ngày lịch số trong thoại; hạn chế tối đa ngày lịch số dạng `DD/MM/YYYY` và giờ phút lẻ trong thân chương (diễn bằng chữ thuần Việt như `tháng Tám năm chín mốt`, `nửa đêm`, `ba tháng sau`…).
8. **Khối `## Continuity Delta` chuẩn Anthology cuối file:**
   - Ngăn bằng dòng `---` rồi `## Continuity Delta` gồm đúng 4 gạch đầu dòng:
     - `- Thời gian / Địa điểm kết chương:` **CHỈ ghi DUY NHẤT mốc ngày dạng `DD/MM/YYYY` của Tầng B** (đơn điệu sau chương trước!). Ghi chú mốc thời đại Tầng A trong ngoặc BẮT BUỘC viết dạng `tháng MM/YYYY` hoặc `năm YYYY` (TUYỆT ĐỐI KHÔNG ghi `DD/MM/YYYY` của Tầng A trong Continuity Delta để Cổng 10 không bắt nhầm năm cũ!).
     - `- Trạng thái nhân vật & Tài nguyên lưu trữ:` tình trạng Người Lưu Trữ, số vết Di Chứng Thực hiện có, tổng số Hồ Sơ đã lưu trữ (khớp `trackedResources`).
     - `- Thông tin / Cross-Links & Dư âm vừa gieo:` liệt kê rõ các mã Cross-Link đã chạm (`CL-xx`) và chi tiết dư âm/cameo.
     - `- Điểm dừng:` hành động/dư âm chốt chương.
9. Tự rà ngầm trước khi hoàn tất, rồi gọi `finish` trả về JSON tóm tắt.
"""

    writer = agent(
        prompt=writer_standing,
        role=f"Anthology Writer · Ch.{ch_num}",
        model="inherit",
    )
    w_res = await writer(writer_prompt, WRITER_SCHEMA)
    if not ch_abs_path.exists():
        raise RuntimeError(f"Writer kết thúc nhưng không thấy file chương tại {ch_abs_path}")
    log(
        f"Writer hoàn tất Ch.{ch_num} (khung={framing['mode']}): "
        f"{w_res.get('chapter_title', ch_title)}"
    )
    return writer, w_res


async def review_and_repair_anthology(
    paths: dict,
    writer,
    pack_fresh: str,
    framing: dict,
    ch_num: int,
    ch_rel_path: str,
    ch_abs_path: Path,
    ch_filename: str,
    fix_warnings: bool,
    max_fix_rounds: int,
    defer_inter_chapter_gates: bool = False,
    emit_phase: bool = True,
) -> dict:
    """Phase 2 + 2B Unified: 0-token 14-gate audit + Parallel Anthology Critics (Logic inherit || Craft flash) -> 1 unified repair."""
    if emit_phase:
        phase(f"Pha 2+2B · Kiểm định 14 cổng & Phản biện Anthology song song Chương {ch_num}")

    novel_title = str(paths["cfg"].get("novelTitle") or paths["proj_dir"].name)
    min_w, target_max_w, hard_max_w = get_length_bounds(paths["cfg"], framing)
    era_hint_str = (
        ", ".join(framing["era_hints"])
        if framing.get("era_hints")
        else "đúng năm trong dàn khung"
    )
    pronoun_rule = build_pronoun_rule_text(paths["cfg"])
    _, mature_critic_block = build_mature_horror_text(paths["cfg"])

    audit_info = run_audit_once(
        paths,
        ch_filename,
        ch_abs_path,
        ch_num,
        framing,
        defer_inter_chapter_gates=defer_inter_chapter_gates,
    )
    forward_audit_due = audit_info["forward_audit_due"]
    defer_tag = f", hoãn liên chương={len(audit_info['deferred_gates'])}" if defer_inter_chapter_gates else ""
    log(
        f"Audit sơ bộ Ch.{ch_num}: exit={audit_info['exit_code']}, chữ={audit_info['words_h1']}, "
        f"lỗi={len(audit_info['errors'])}, cảnh báo={len(audit_info['warnings'])}, "
        f"local={len(audit_info['local_issues'])}{defer_tag}"
    )

    chapter_text = ch_abs_path.read_text(encoding="utf-8")

    logic_prompt = f"""Bạn là Biên Tập Viên Phản Biện Logic, Thời Đại & Canon (Adversarial Anthology Critic) cực kỳ khắt khe cho kho truyện 《{novel_title}》. Nhiệm vụ của bạn là BẮT LỖI thật sâu, KHÔNG khen xã giao, KHÔNG bỏ qua lỗ hổng nhỏ.

Bỏ qua lỗi dấu câu/từ vấp TTS (đã có Critic Văn Phong xử lý song song) — dồn 100% tập trung vào **4 trục sát thủ cho Kho Truyện Sưu Tầm Mở**:
1. **Xác Thực Thời Đại Tầng A (`{era_hint_str}`) & Dòng Thời Gian Đơn Điệu Tầng B (P0):**
   - Trong Thân Truyện Độc Lập (Tầng A), có bất kỳ vật dụng, công nghệ, tiền tệ, ánh sáng, cách sinh hoạt hay thuật ngữ nào đi trước thời đại của Hồ Sơ đó không?
   - Trong `## Continuity Delta`, CHỈ ghi DUY NHẤT 1 ngày dạng `DD/MM/YYYY` là mốc của **Tầng B** (đơn điệu đúng dàn khung); mốc Tầng A trong ngoặc chỉ ghi `tháng MM/YYYY` hoặc `năm YYYY`; số đếm Hồ Sơ / Di Chứng Thực khớp 100%.
2. **Tính Độc Lập, Kỷ Luật *Mystery Folklore* & Chống Lời Nguyền Nặng Nề (P0–P1):**
   - Vai trò khung chương này là `{framing['mode']}` (`needs_intro={framing['needs_intro']}`, `needs_outro={framing['needs_outro']}`). Thân truyện độc lập có bị Người Lưu Trữ Tầng B nhảy ngang cắt nhịp không? Nếu là hồ sơ 1 chương (`standalone`), câu chuyện có trọn vẹn cao trào–nhân quả–dư âm không?
   - Có đoạn nào sa đà **giảng giải cơ chế siêu nhiên thành bảng luật**, lộ mùi âm mưu trùm cuối/tận thế, hay rò rỉ **Lore Loại 2** không?
   - Nếu Lời Bạt có *Plot Twist Cameo* nhá hàng: có giữ gọn lạnh, bỏ ngỏ tự nhiên (1–3 câu) thay vì chất đống lời nguyền nặng nề lên Người Lưu Trữ không?
3. **Cách Ly POV, Hình Học Không Gian & Tính Thực Tế Vật Chứng (P0 — Zero Knowledge Leak & Zero Idiot-Ball):**
   - Nhân chứng Tầng A CHỈ biết những gì chính họ trực tiếp thấy/nghe/trải qua trong câu chuyện (tuyệt đối không biết chuyện của Tầng B hay thông tin của Hồ Sơ khác).
   - Hình học không gian, đạo cụ, khoảng cách và phản ứng tâm lý nhân vật có hợp lý thực tế không, có ai bị hạ trí bất hợp lý không?
4. **Cross-Links Mờ Ảo, Ngoại Hình Trái–Phải Bất Biến & Khớp `## Continuity Delta` (P1):**
   - Cross-Links (nếu dàn khung yêu cầu) có lướt tự nhiên 1–2 câu như hạt bụi (không giải thích lộ liễu) không?
   - Mọi đặc điểm trái/phải bất biến (tay thuận, vết sẹo, nốt ruồi, vết bớt…) có khớp 100% Mục 3 không?
   - Khối `## Continuity Delta` cuối file có khớp từng hành động, địa danh, vật chứng, số Hồ Sơ trong thân chương không?

### Gói ngữ cảnh O(1) mới nhất (`--context-pack`)
{pack_fresh}

### Toàn văn Chương {ch_num} cần soi lỗ hổng (`{ch_abs_path}`)
{chapter_text}

CHỈ trả về `passed: true` khi thực sự sạch 0 lỗi P0 và 0 lỗi P1 đáng kể. Nếu phát hiện lỗi, liệt kê chi tiết kèm trích dẫn và cách vá cụ thể rồi gọi `finish`.
"""

    craft_prompt = f"""Bạn là Biên Tập Viên Văn Phong Dân Gian, Giọng Kể & Vệ Sinh TTS (Anthology Craft Critic) cực kỳ khắt khe cho kho truyện 《{novel_title}》. Nhiệm vụ của bạn là BẮT LỖI chính xác, KHÔNG khen xã giao.

Bỏ qua phân tích logic lịch sử đa tầng (đã có Critic Logic xử lý song song) — dồn 100% tập trung vào **4 trục Văn Phong Anthology**:
1. **Cấu Trúc Khung Lưu Trữ & Vệ Sinh Định Dạng TTS (P1):**
   - Khớp đúng vai trò khung `{framing['mode']}` (`needs_intro={framing['needs_intro']}`, `needs_outro={framing['needs_outro']}`): Lời Dẫn dùng `> ...`, ngăn cách phần bằng dòng trống (CẤM `* * *`), Lời Bạt mở bằng `Ghi chú hậu kiểm — ...` viết văn xuôi thường không dùng bất kỳ dấu `*` nào.
   - Sạch 100% cú pháp thoại thuần Việt (`“...”`, CẤM `,”`), **CẤM TUYỆT ĐỐI mọi dấu `*`** (`*...*`, `**...**`, `* * *`), CẤM dấu `/`, `·`, `&`, ngoặc đơn `(...)`, nháy đơn `'...'`, `...` ASCII, vạch `---` giữa thân chương, tượng thanh tiếng Anh, phá tường thứ 4 (`Quyển Một/Hai`); kiểm chuẩn viết hoa tiếng Việt (cấm Title Case cho danh từ thường), kiềm chế `! <= 30`, `!! <= 3`, `lập tức <= 5`; bắt lỗi lặp tên riêng đụng từ thường cùng vế câu, mâu thuẫn cảm giác–nhiệt độ nội câu và từ láy trùng âm đôi vấp TTS (`đều đều`, `rào rào`…).
2. **Phân Hóa Giọng Tầng B / Tầng A & Khóa Trượt Đại Từ (P0–P1):**
   - Giọng Tầng B (người lưu trữ điềm tĩnh, chừng mực) có tách bạch rõ với giọng Tầng A (khẩu khí địa phương/nhân chứng riêng của Hồ Sơ này) không?
   - {pronoun_rule} Soi CỰC KỸ từng đoạn hội thoại để bắt lỗi **trượt đại từ giữa chừng**!
   - Kiểm tra lại trái/phải vết sẹo, nốt ruồi, vết bớt theo Mục 3.
3. **Chất Văn Dân Gian, Không Khí & Chống Sáo Ngữ AI / Jumpscare Rẻ Tiền (P1):**
   - Không khí rờn rợn/bi thương/tội lỗi có được dựng từ giác quan đời thực thay vì jumpscare la hét rẻ tiền không?{mature_critic_block}
   - Bắt sạch Danh sách Đen & câu kết triết lý giáo điều (`chạy dọc sống lưng`, `lạnh sống lưng`, `không khỏi`, `bất giác`, `một cách `, `tựa hồ`, `nhất thời`, `quả nhiên`, `đồng tử co rút mạnh`, câu tổng kết răn dạy).
4. **Độ Dài, Nhịp Đoạn Văn & Điểm Dừng Cứng (P1):**
   - Thân chương + H1 nằm gọn trong `{min_w}–{target_max_w}` chữ (hiện tại ~`{audit_info['words_h1']}` chữ, trần cứng `{hard_max_w}`)?
   - Đoạn văn thoáng mắt 3–4 câu, không lặp tả cảnh mưa/sương/đèn nhiều lần trong cùng cảnh, không giải thích lại điều độc giả đã tự hiểu, dừng đúng beat chốt chương.

### Gói ngữ cảnh O(1) mới nhất (`--context-pack`)
{pack_fresh}

### Toàn văn Chương {ch_num} cần rà soát (`{ch_abs_path}`)
{chapter_text}

CHỈ trả về `passed: true` khi thực sự sạch lỗi đáng kể ở 4 trục trên. Nếu phát hiện lỗi, liệt kê chi tiết kèm trích dẫn và cách vá cụ thể rồi gọi `finish`.
"""

    critic_jobs = [
        ("logic", f"Anthology Critic-Logic · Ch.{ch_num}", "inherit", logic_prompt),
        ("craft", f"Anthology Critic-Craft · Ch.{ch_num}", "flash", craft_prompt),
    ]
    logic_res, craft_res = await parallel(
        critic_jobs,
        lambda job: agent(prompt=job[3], schema=CRITIC_SCHEMA, role=job[1], model=job[2]),
    )

    logic_issues = logic_res.get("issues") or []
    craft_issues = craft_res.get("issues") or []
    log(
        f"Phản biện Anthology song song Ch.{ch_num}: "
        f"Logic(inherit) passed={logic_res.get('passed')} ({len(logic_issues)} lỗi) · "
        f"Craft(flash) passed={craft_res.get('passed')} ({len(craft_issues)} lỗi)"
    )

    audit_block = format_audit_for_fix(audit_info, fix_warnings)
    logic_block = format_critic_issues("CRITIC-LOGIC", logic_res)
    craft_block = format_critic_issues("CRITIC-CRAFT", craft_res)

    combined_sections = [s for s in (audit_block, logic_block, craft_block) if s]
    audit_passed = (
        len(audit_info["errors"]) == 0
        and (not fix_warnings or len(audit_info["warnings"]) == 0)
        and len(audit_info["local_issues"]) == 0
    )

    if combined_sections:
        merged_findings = "\n".join(combined_sections)
        unified_fix_prompt = f"""Báo cáo hợp nhất từ Kiểm định 14 cổng, Local Anthology Lint, Critic Logic và Critic Văn Phong cho `{ch_abs_path}`:

{merged_findings}

Hãy dùng `edit_file` xử lý dứt điểm TOÀN BỘ các mục trên trong **1 lượt sửa gọn sạch**:
- Vá sạch 100% lỗi Thời đại Tầng A / Dòng thời gian Tầng B / POV / Hình học / Mystery Folklore và cập nhật khớp khối `## Continuity Delta` nếu có đổi tình tiết.
- Vá sạch lỗi Khung 3 phần, lỗi 14 cổng TTS, trượt đại từ hội thoại, ngoại hình trái/phải, sáo ngữ AI.
- Giữ tổng độ dài thân chương + H1 gọn trong khoảng **{min_w}–{target_max_w - 30} chữ** (không vượt {target_max_w} chữ), không làm gãy cảm xúc hay phát sinh lỗi audit mới.
Sửa xong gọi `finish`.
"""
        await writer(unified_fix_prompt, WRITER_SCHEMA)

        audit_passed = False
        for re_attempt in range(max_fix_rounds + 1):
            audit_info = run_audit_once(
                paths,
                ch_filename,
                ch_abs_path,
                ch_num,
                framing,
                defer_inter_chapter_gates=defer_inter_chapter_gates,
            )
            if audit_info["forward_audit_due"]:
                forward_audit_due = True
            err_n = len(audit_info["errors"])
            warn_n = len(audit_info["warnings"])
            loc_n = len(audit_info["local_issues"])
            log(
                f"Hậu-kiểm Ch.{ch_num} vòng {re_attempt + 1}: exit={audit_info['exit_code']}, "
                f"chữ={audit_info['words_h1']}, lỗi={err_n}, cảnh báo={warn_n}, local={loc_n}"
            )
            need_more = (err_n > 0) or (fix_warnings and warn_n > 0) or (loc_n > 0)
            if not need_more:
                audit_passed = True
                break
            if re_attempt >= max_fix_rounds:
                if err_n == 0:
                    audit_passed = True
                    log(
                        f"Ch.{ch_num} còn cảnh báo nhỏ sau hết vòng hậu kiểm, 0 lỗi cứng → tiếp tục."
                    )
                break
            tail_fix = format_audit_for_fix(audit_info, fix_warnings)
            await writer(
                f"Hậu-kiểm 14 cổng sau lượt sửa gộp vẫn còn mục sau ở `{ch_abs_path}`:\n\n"
                f"{tail_fix}\n\nDùng `edit_file` sửa dứt điểm rồi gọi `finish`.",
                WRITER_SCHEMA,
            )

    del writer

    if not audit_passed:
        raise RuntimeError(
            f"SYNC BỊ CHẶN: {ch_rel_path} vẫn còn lỗi cứng sau vòng sửa:\n{audit_info['report_text']}"
        )

    return {
        "forward_audit_due": forward_audit_due,
        "words_h1": audit_info["words_h1"],
        "logic_issues_fixed": len(logic_issues),
        "craft_issues_fixed": len(craft_issues),
        "warnings_remaining": len(audit_info["warnings"]),
        "local_remaining": len(audit_info["local_issues"]),
        "deferred_gates": audit_info["deferred_gates"],
    }


async def reconcile_serial_merge_gates(
    paths: dict,
    item: dict,
    max_reconcile_rounds: int = 2,
) -> dict:
    """Strict full 14-gate sequential check right before Clerk+Sync in Serial-Merge.
    Auto-reconciles any cross-dossier G10/G11 Continuity Delta discrepancy using a lightweight flash agent.
    """
    ch_num = item["ch_num"]
    ch_fname = item["ch_fname"]
    ch_abs = item["ch_abs"]
    framing = item["framing"]

    for attempt in range(max_reconcile_rounds + 1):
        audit_info = run_audit_once(
            paths,
            ch_fname,
            ch_abs,
            ch_num,
            framing,
            defer_inter_chapter_gates=False,
        )
        if len(audit_info["errors"]) == 0:
            return audit_info
        if attempt >= max_reconcile_rounds:
            raise RuntimeError(
                f"SERIAL-MERGE BỊ CHẶN: {item['ch_rel']} còn lỗi cứng liên chương:\n{audit_info['report_text']}"
            )
        err_block = "\n".join(f"- {e}" for e in audit_info["errors"])
        ledger_snip = paths["ledger"].read_text(encoding="utf-8") if paths["ledger"].exists() else ""
        reconcile_prompt = f"""Kiểm định liên chương Serial-Merge cho `{ch_abs}` (Chương {ch_num}) phát hiện lỗi cứng sau khi gộp song song các Hồ Sơ:

{err_block}

### Sổ Cái hiện tại (đã đồng bộ xong các chương đứng trước)
{ledger_snip}

Hãy đọc đúng đoạn cuối (`## Continuity Delta`) hoặc dòng liên quan trong `{ch_abs}` và dùng `edit_file` đối soát sửa dứt điểm lỗi cứng trên (KHÔNG phá hỏng thân truyện hay văn phong, đảm bảo `Continuity Delta` chỉ chứa 1 ngày `DD/MM/YYYY` của Tầng B và khớp số đếm tài nguyên/Hồ Sơ liên chương). Xong gọi `finish`.
"""
        rec = await agent(
            prompt=reconcile_prompt,
            schema=RECONCILE_SCHEMA,
            role=f"Serial-Merge Reconciler · Ch.{ch_num}",
            model="flash",
        )
        log(f"Reconciler Ch.{ch_num} vòng {attempt + 1}: {rec.get('note', '')}")

    raise RuntimeError(f"SERIAL-MERGE BỊ CHẶN: không thể đối soát {item['ch_rel']}")


async def sync_anthology_phase3(
    paths: dict,
    ch_num: int,
    ch_title: str,
    ch_rel_path: str,
    ch_abs_path: Path,
    ch_filename: str,
    pack_fresh: str,
    framing: dict,
    forward_audit_due: bool,
    summary: str,
    skip_build: bool,
) -> dict:
    """Phase 3: Anthology Clerk (flash) updates Sổ Cái Lưu Trữ + 0-token sync-novel-chapter.py."""
    chapter_text = ch_abs_path.read_text(encoding="utf-8")
    delta_block = extract_delta_block(chapter_text)
    pack_sec3 = extract_h2_section(pack_fresh, 3)
    pack_sec7 = extract_h2_section(pack_fresh, 7)
    pending_ms = read_pending_milestones(paths)
    max_ledger_lines = int((paths["cfg"].get("ledger") or {}).get("maxLines") or 260)

    clerk_prompt = f"""Cập nhật **Sổ Cái Lưu Trữ & Cross-Links Mở** và tạo metadata đồng bộ cho **Chương {ch_num}: {ch_title}** (`{ch_rel_path}`, vai trò khung: `{framing['mode']}`).

### Đường dẫn Sổ Cái cần cập nhật
`{paths["ledger"]}`

### Continuity Delta của Chương {ch_num} (nguồn sự thật duy nhất vừa viết)
{delta_block}

### Ảnh chụp Sổ Cái trước chương này
{pack_sec3}

### Trạng thái Dashboard trước chương này (Mục 7 của gói)
{pack_sec7}

### Các Milestone chưa `done` trong `tien-do.json`
{pending_ms}

### Nhiệm vụ
1. Đọc đúng các bảng trong `{paths["ledger"]}` và dùng `edit_file` cập nhật chính xác (KHÔNG chế thêm bảng súng đạn/chiến đấu nếu Sổ Cái không có):
   - **Bảng 1 (Nhóm Tầng B):** cập nhật cột *Trạng thái hiện tại* của Người Lưu Trữ (và cộng sự nếu xuất hiện) theo đúng biến động mới nhất.
   - **Bảng 2 — Sổ Tồn Kho Thư Khố & Di Chứng Thực:** cập nhật ngày/giờ tiêu đề mục, tăng số **Hồ Sơ đã lưu trữ** (chỉ tăng khi chương này khép/lưu hoàn tất một Hồ Sơ mới), cập nhật số **Di Chứng Thực** và ghi gọn **dư âm / cameo** vừa xuất hiện; cập nhật dòng **Sổ Mạch Đang Mở** sang hồ sơ kế tiếp.
   - **Bảng 2 — Dòng Thời Gian 2 Tầng:** nối đúng 1 gạch đầu dòng vào cuối **Tầng B** cho Ch. {ch_num}, và đánh dấu **`ĐÃ KỂ`** (nếu Hồ Sơ hoàn tất) ở dòng **Biên Niên Tầng A**.
   - **Bảng 3 — Sổ Giao Điểm Mở (Cross-Links):** cập nhật cột Trạng thái của các mã `CL-xx` vừa gieo hoặc vừa lặp lại trong Ch. {ch_num}.
   - Giữ tổng số dòng Sổ Cái `< {max_ledger_lines}` dòng.
2. KHÔNG sửa tay `tien-do.json` hay `dan-khung-*.md` (script Python phía sau sẽ tự làm 0-token).
3. Gọi `finish` trả về JSON gồm:
   - `giaiDoan`: viết lại từ Mục 7 theo đúng văn phong Kho Sưu Tầm Mở, nêu rõ các Hồ Sơ đã hoàn tất tới Ch. {ch_num} và Hồ Sơ kế tiếp;
   - `mocNienBieu`: chuỗi mô tả mốc thời gian Tầng B mới nhất + sự kiện vừa chốt ở Ch. {ch_num} (giữ đúng định dạng `Tầng B: ...` nếu bộ đang dùng);
   - `logSummary`: 1–2 câu gọn bằng tiếng Việt tóm tắt Hồ Sơ/Chương vừa hoàn thành;
   - `milestoneUpdates`: mảng `[{{ "id": "...", "status": "done" }}]` nếu chương vừa viết (hoặc chương trước đã viết xong nhưng milestone còn `pending`) khép trọn một milestone trong danh sách trên; nếu không có thì trả `[]`;
   - `ledger_updated`: `true`.
"""

    clerk_res = await agent(
        prompt=clerk_prompt,
        schema=CLERK_SCHEMA,
        role=f"Anthology Clerk · Ch.{ch_num}",
        model="flash",
    )

    meta_payload: dict = {
        "giaiDoan": clerk_res["giaiDoan"],
        "mocNienBieu": clerk_res["mocNienBieu"],
        "logSummary": clerk_res["logSummary"],
    }
    for opt_k in ("canhGioiMain", "danhTinhDangDung"):
        val = (clerk_res.get(opt_k) or "").strip()
        if val:
            meta_payload[opt_k] = val
    if clerk_res.get("milestoneUpdates"):
        meta_payload["milestoneUpdates"] = clerk_res["milestoneUpdates"]

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=f"-anth-c{ch_num}.json", encoding="utf-8", delete=False
    ) as tf:
        json.dump(meta_payload, tf, ensure_ascii=False, indent=2)
        meta_path = Path(tf.name)

    sync_cli = [
        "--project",
        str(paths["proj_dir"]),
        "--chapter",
        ch_filename,
        "--audit-gate",
        "--meta-json",
        str(meta_path),
        "--extra-updated",
        paths["ledger"].name,
        "--json",
    ]
    if skip_build:
        sync_cli.append("--skip-build")

    try:
        s_rc, s_out, s_err = run_py(paths["sync_script"], sync_cli, paths["ws_root"])
    finally:
        try:
            meta_path.unlink(missing_ok=True)
        except Exception:
            pass

    if s_rc != 0:
        raise RuntimeError(f"sync-novel-chapter.py thất bại (rc={s_rc}):\n{s_out}\n{s_err}")

    sync_data = {}
    try:
        sync_data = json.loads(s_out)
    except Exception:
        sync_data = {"raw": s_out}

    outline_audit_msg = ""
    if forward_audit_due:
        _, oa_out, oa_err = run_py(
            paths["audit_script"],
            ["--project", str(paths["proj_dir"]), "--audit-outline"],
            paths["ws_root"],
        )
        outline_audit_msg = oa_out or oa_err
        log(f"[FORWARD AUDIT · Ch.{ch_num}] {outline_audit_msg}")

    prog = (sync_data.get("steps") or {}).get("progressJson") or sync_data.get("progressJson") or {}
    mode_tag = "skip-build (chờ chốt cuối batch)" if skip_build else "full sync + build Dashboard + sync-check"
    log(
        f"Hoàn tất đồng bộ Ch.{ch_num} ({mode_tag}): {prog.get('words', '?')} chữ · "
        f"Tổng {prog.get('totalChapters', '?')} chương ({prog.get('totalWords', '?')} chữ)"
    )

    return {
        "chapter": ch_num,
        "title": ch_title,
        "framing": framing["mode"],
        "file": str(ch_abs_path),
        "words": prog.get("words"),
        "totalChapters": prog.get("totalChapters"),
        "totalWords": prog.get("totalWords"),
        "forwardAuditDue": forward_audit_due,
        "outlineAudit": outline_audit_msg,
        "summary": summary,
    }


async def run_dossier_fanout_worker(
    paths: dict,
    hot_card_text: str,
    group_items: list[dict],
    group_idx: int,
    total_groups: int,
    expected_prev_dossiers: int | None,
    sibling_labels: list[str],
    extra_notes: str,
    fix_warnings: bool,
    max_fix_rounds: int,
) -> list[dict]:
    """Execute Pha 1 -> Pha 2+2B sequentially for every chapter inside ONE independent dossier."""
    dossier_label = (
        group_items[0]["framing"].get("dossier_heading")
        or f"Hồ Sơ Ch.{group_items[0]['ch_num']}"
    )
    ch_span = ", ".join(f"Ch.{it['ch_num']}({it['framing']['mode']})" for it in group_items)
    log(f"[Fan-Out Hồ Sơ {group_idx + 1}/{total_groups}] Bắt đầu {dossier_label} [{ch_span}]")

    written: list[dict] = []
    prev_ch_abs: Path | None = None

    for local_idx, item in enumerate(group_items):
        ch_num = item["ch_num"]
        ch_title = item["ch_title"]
        ch_rel = item["ch_rel"]
        ch_abs = item["ch_abs"]
        ch_fname = item["ch_fname"]
        framing = item["framing"]

        # Build race-free context pack for this chapter:
        # - First chapter of dossier uses pre-batch pack (+ Fan-Out isolation contract if group_idx > 0).
        # - Subsequent chapters inside the SAME multi-chapter dossier splice Mục 2 directly from the
        #   just-finalized predecessor in this same dossier (zero race with sibling parallel dossiers!).
        pack_for_ch = item["pre_pack"]
        if local_idx > 0 and prev_ch_abs is not None:
            in_dossier_sec2 = build_prev_chapter_section(prev_ch_abs, tail_words=320)
            pack_for_ch = replace_h2_section(pack_for_ch, 2, in_dossier_sec2)

        if group_idx > 0 or total_groups > 1:
            pack_for_ch = inject_fanout_notice(
                pack_for_ch,
                dossier_label=dossier_label,
                group_idx=group_idx,
                total_groups=total_groups,
                expected_prev_dossiers=expected_prev_dossiers,
                sibling_labels=sibling_labels,
            )

        writer, w_res = await write_anthology_phase1(
            paths=paths,
            hot_card_text=hot_card_text,
            pack_out=pack_for_ch,
            framing=framing,
            ch_num=ch_num,
            ch_title=ch_title,
            ch_abs_path=ch_abs,
            extra_notes=extra_notes,
            pipelined_prev_ch=None,
        )

        # Defer G10/G11 ONLY on cross-dossier boundary (local_idx == 0 and group_idx > 0),
        # because its true Ch. N-1 lives in an earlier sibling dossier still running in parallel.
        defer_inter = (local_idx == 0) and (group_idx > 0)
        rev = await review_and_repair_anthology(
            paths=paths,
            writer=writer,
            pack_fresh=pack_for_ch,
            framing=framing,
            ch_num=ch_num,
            ch_rel_path=ch_rel,
            ch_abs_path=ch_abs,
            ch_filename=ch_fname,
            fix_warnings=fix_warnings,
            max_fix_rounds=max_fix_rounds,
            defer_inter_chapter_gates=defer_inter,
            emit_phase=False,
        )

        prev_ch_abs = ch_abs
        written.append(
            {
                "ch_num": ch_num,
                "ch_title": ch_title,
                "ch_rel": ch_rel,
                "ch_abs": ch_abs,
                "ch_fname": ch_fname,
                "framing": framing,
                "forward_audit_due": rev["forward_audit_due"],
                "summary": w_res.get("summary", ""),
                "words_h1": rev["words_h1"],
                "logic_issues_fixed": rev["logic_issues_fixed"],
                "craft_issues_fixed": rev["craft_issues_fixed"],
            }
        )

    log(f"[Fan-Out Hồ Sơ {group_idx + 1}/{total_groups}] Hoàn tất Pha 1+2B cho {dossier_label} ({len(written)} chương)")
    return written


# ======================================================================
# Entry point (Anthology v2.0: Fan-Out / Serial-Merge + Single-Dossier Engine)
# ======================================================================
project_arg = str(args.get("project", ""))
count = max(1, int(args.get("count", 1)))
next_chapter_arg = args.get("next_chapter", None)
if next_chapter_arg is not None:
    next_chapter_arg = int(next_chapter_arg)
chapters_arg = args.get("chapters", None)
fanout_enabled = bool(args.get("fanout", True))
max_parallel_dossiers = max(1, int(args.get("max_parallel_dossiers", 4)))
framing_arg = str(args.get("framing_mode", "auto"))
extra_notes_arg = str(args.get("extra_notes", ""))
fix_warnings_arg = bool(args.get("fix_warnings", True))
max_fix_rounds_arg = max(0, int(args.get("max_fix_rounds", 2)))
pipeline_enabled = bool(args.get("pipeline", True))

paths = resolve_paths(project_arg)
hot_card_text = paths["hot_card"].read_text(encoding="utf-8")

results: list[dict] = []
batch_state = {"needs_fallback_refresh": False}
execution_mode = "single-dossier"

try:
    # ------------------------------------------------------------------
    # Pha 0 · Pre-flight: Resolve target chapters, fetch clean pre-batch
    # context packs synchronously (0-token) & group into independent dossiers
    # ------------------------------------------------------------------
    phase("Pha 0 · Nạp gói ngữ cảnh Anthology O(1) & Phân nhóm Hồ Sơ")

    pre_items: list[dict] = []
    if chapters_arg is not None:
        if isinstance(chapters_arg, str):
            raw_list = [int(x.strip()) for x in chapters_arg.split(",") if x.strip()]
        else:
            raw_list = [int(x) for x in chapters_arg]
        target_nums = sorted(dict.fromkeys(raw_list))
        if not target_nums:
            raise ValueError("Tham số `chapters` không được rỗng.")
        for n in target_nums:
            pk = fetch_context_pack(paths, n)
            c_num, c_title, c_rel = parse_target_from_pack(pk)
            c_framing = detect_dossier_framing(pk, framing_arg if len(target_nums) == 1 else "auto")
            c_abs = (paths["proj_dir"] / c_rel).resolve()
            pre_items.append(
                {
                    "ch_num": c_num,
                    "ch_title": c_title,
                    "ch_rel": c_rel,
                    "ch_abs": c_abs,
                    "ch_fname": c_abs.name,
                    "framing": c_framing,
                    "pre_pack": pk,
                }
            )
    else:
        first_pk = fetch_context_pack(paths, next_chapter_arg)
        first_num, first_title, first_rel = parse_target_from_pack(first_pk)
        first_framing = detect_dossier_framing(first_pk, framing_arg if count == 1 else "auto")
        first_abs = (paths["proj_dir"] / first_rel).resolve()
        pre_items.append(
            {
                "ch_num": first_num,
                "ch_title": first_title,
                "ch_rel": first_rel,
                "ch_abs": first_abs,
                "ch_fname": first_abs.name,
                "framing": first_framing,
                "pre_pack": first_pk,
            }
        )
        for offset in range(1, count):
            n = first_num + offset
            pk = fetch_context_pack(paths, n)
            c_num, c_title, c_rel = parse_target_from_pack(pk)
            c_framing = detect_dossier_framing(pk, "auto")
            c_abs = (paths["proj_dir"] / c_rel).resolve()
            pre_items.append(
                {
                    "ch_num": c_num,
                    "ch_title": c_title,
                    "ch_rel": c_rel,
                    "ch_abs": c_abs,
                    "ch_fname": c_abs.name,
                    "framing": c_framing,
                    "pre_pack": pk,
                }
            )

    dossier_groups = group_items_into_dossiers(pre_items)
    group_summaries = [
        f"G{i + 1}:[" + ",".join(f"Ch.{it['ch_num']}({it['framing']['mode']})" for it in grp) + "]"
        for i, grp in enumerate(dossier_groups)
    ]
    log(
        f"Đã nạp {len(pre_items)} chương thuộc {len(dossier_groups)} Hồ Sơ độc lập: "
        + " · ".join(group_summaries)
    )

    # ==================================================================
    # BRANCH A: FAN-OUT / SERIAL-MERGE (when >= 2 independent dossiers)
    # ==================================================================
    if fanout_enabled and len(dossier_groups) >= 2:
        execution_mode = "fan-out-serial-merge"
        base_hoso_count = estimate_current_dossier_count(paths, pre_items[0]["pre_pack"])

        # Precompute expected dossier counters & labels per group before parallel fan-out
        group_specs: list[dict] = []
        prior_closed = 0
        all_labels = [
            (grp[0]["framing"].get("dossier_heading") or f"Hồ Sơ Ch.{grp[0]['ch_num']}")
            for grp in dossier_groups
        ]
        for g_idx, grp in enumerate(dossier_groups):
            expected_prev = (base_hoso_count + prior_closed) if base_hoso_count is not None else None
            siblings = [lbl for j, lbl in enumerate(all_labels) if j != g_idx]
            group_specs.append(
                {
                    "group_idx": g_idx,
                    "items": grp,
                    "expected_prev": expected_prev,
                    "siblings": siblings,
                }
            )
            if any(it["framing"]["needs_outro"] for it in grp):
                prior_closed += 1

        phase(
            f"Pha 1+2B · Fan-Out song song {len(dossier_groups)} Hồ Sơ độc lập "
            f"(tối đa {max_parallel_dossiers} Hồ Sơ/đợt)"
        )

        all_written: list[dict] = []
        for wave_start in range(0, len(group_specs), max_parallel_dossiers):
            wave = group_specs[wave_start : wave_start + max_parallel_dossiers]
            wave_results = await parallel(
                wave,
                lambda spec: run_dossier_fanout_worker(
                    paths=paths,
                    hot_card_text=hot_card_text,
                    group_items=spec["items"],
                    group_idx=spec["group_idx"],
                    total_groups=len(dossier_groups),
                    expected_prev_dossiers=spec["expected_prev"],
                    sibling_labels=spec["siblings"],
                    extra_notes=extra_notes_arg,
                    fix_warnings=fix_warnings_arg,
                    max_fix_rounds=max_fix_rounds_arg,
                ),
            )
            for grp_written in wave_results:
                all_written.extend(grp_written)

        # Sort strictly ascending by chapter number for deterministic Serial-Merge
        all_written.sort(key=lambda x: x["ch_num"])

        phase(
            f"Pha 3 · Serial-Merge tuần tự {len(all_written)} chương "
            f"(Đối soát 14 cổng → Clerk → Sync · Build Dashboard 1 lần cuối)"
        )
        for m_idx, item in enumerate(all_written):
            is_final = m_idx == (len(all_written) - 1)

            # Strict sequential 14-gate audit (with lightweight Reconciler if cross-dossier Delta differs)
            await reconcile_serial_merge_gates(paths, item, max_reconcile_rounds=2)

            # Fetch 100% fresh Sổ Cái (Mục 3) & Dashboard meta (Mục 7) post-previous chapter
            fresh_pack_for_clerk = fetch_context_pack(paths, item["ch_num"])
            res = await sync_anthology_phase3(
                paths=paths,
                ch_num=item["ch_num"],
                ch_title=item["ch_title"],
                ch_rel_path=item["ch_rel"],
                ch_abs_path=item["ch_abs"],
                ch_filename=item["ch_fname"],
                pack_fresh=fresh_pack_for_clerk,
                framing=item["framing"],
                forward_audit_due=item["forward_audit_due"],
                summary=item["summary"],
                skip_build=not is_final,
            )
            results.append(res)
            batch_state["needs_fallback_refresh"] = not is_final

    # ==================================================================
    # BRANCH B: SINGLE-DOSSIER / SEQUENTIAL-PIPELINED ENGINE
    # (1 chapter, OR multiple chapters inside 1 single dossier, OR fanout=False)
    # ==================================================================
    else:
        execution_mode = "single-dossier-pipelined" if (len(pre_items) > 1 and pipeline_enabled) else "single-dossier"
        cur = pre_items[0]
        cur_pack = cur["pre_pack"]
        cur_num, cur_title, cur_rel, cur_abs, cur_fname, cur_framing = (
            cur["ch_num"],
            cur["ch_title"],
            cur["ch_rel"],
            cur["ch_abs"],
            cur["ch_fname"],
            cur["framing"],
        )
        log(
            f"Mục tiêu đầu tiên: Chương {cur_num}: {cur_title} → {cur_rel} "
            f"(khung={cur_framing['mode']}, bối cảnh={cur_framing['era_hints'] or ['auto']})"
        )

        phase(f"Pha 1 · Viết Chương {cur_num}: {cur_title} ({cur_framing['mode']})")
        cur_writer, cur_w_res = await write_anthology_phase1(
            paths=paths,
            hot_card_text=hot_card_text,
            pack_out=cur_pack,
            framing=cur_framing,
            ch_num=cur_num,
            ch_title=cur_title,
            ch_abs_path=cur_abs,
            extra_notes=extra_notes_arg,
            pipelined_prev_ch=None,
        )

        for idx in range(len(pre_items)):
            is_last = idx == (len(pre_items) - 1)

            rev = await review_and_repair_anthology(
                paths=paths,
                writer=cur_writer,
                pack_fresh=cur_pack,
                framing=cur_framing,
                ch_num=cur_num,
                ch_rel_path=cur_rel,
                ch_abs_path=cur_abs,
                ch_filename=cur_fname,
                fix_warnings=fix_warnings_arg,
                max_fix_rounds=max_fix_rounds_arg,
                defer_inter_chapter_gates=False,
                emit_phase=True,
            )

            if is_last:
                phase(f"Pha 3 · Anthology Clerk & Đồng bộ chốt Chương {cur_num}")
                res = await sync_anthology_phase3(
                    paths=paths,
                    ch_num=cur_num,
                    ch_title=cur_title,
                    ch_rel_path=cur_rel,
                    ch_abs_path=cur_abs,
                    ch_filename=cur_fname,
                    pack_fresh=cur_pack,
                    framing=cur_framing,
                    forward_audit_due=rev["forward_audit_due"],
                    summary=cur_w_res.get("summary", ""),
                    skip_build=False,
                )
                results.append(res)
                batch_state["needs_fallback_refresh"] = False
                break

            nxt = pre_items[idx + 1]
            next_num, next_title, next_rel, next_abs, next_fname, next_framing = (
                nxt["ch_num"],
                nxt["ch_title"],
                nxt["ch_rel"],
                nxt["ch_abs"],
                nxt["ch_fname"],
                nxt["framing"],
            )

            if pipeline_enabled:
                next_pack_pre = replace_h2_section(
                    nxt["pre_pack"],
                    2,
                    build_prev_chapter_section(cur_abs, tail_words=320),
                )

                phase(f"Pha Gối Đầu · Đồng bộ Ch.{cur_num} || Viết Ch.{next_num}: {next_title}")
                log(
                    f"Gối đầu song song: Clerk+Sync Ch.{cur_num} || "
                    f"Anthology Writer Ch.{next_num} (khung={next_framing['mode']}) → {next_rel}"
                )

                async def _run_prev_sync(
                    _num=cur_num,
                    _title=cur_title,
                    _rel=cur_rel,
                    _abs=cur_abs,
                    _fname=cur_fname,
                    _pack=cur_pack,
                    _framing=cur_framing,
                    _fwd=rev["forward_audit_due"],
                    _sum=cur_w_res.get("summary", ""),
                ):
                    sync_res = await sync_anthology_phase3(
                        paths=paths,
                        ch_num=_num,
                        ch_title=_title,
                        ch_rel_path=_rel,
                        ch_abs_path=_abs,
                        ch_filename=_fname,
                        pack_fresh=_pack,
                        framing=_framing,
                        forward_audit_due=_fwd,
                        summary=_sum,
                        skip_build=True,
                    )
                    batch_state["needs_fallback_refresh"] = True
                    return sync_res

                async def _run_next_write(
                    _pack=next_pack_pre,
                    _framing=next_framing,
                    _num=next_num,
                    _title=next_title,
                    _abs=next_abs,
                    _prev=cur_num,
                ):
                    return await write_anthology_phase1(
                        paths=paths,
                        hot_card_text=hot_card_text,
                        pack_out=_pack,
                        framing=_framing,
                        ch_num=_num,
                        ch_title=_title,
                        ch_abs_path=_abs,
                        extra_notes=extra_notes_arg,
                        pipelined_prev_ch=_prev,
                    )

                prev_res, (next_writer, next_w_res) = await parallel(
                    ["sync_prev", "write_next"],
                    lambda branch: _run_prev_sync() if branch == "sync_prev" else _run_next_write(),
                )
                results.append(prev_res)

                fresh_snapshot = fetch_context_pack(paths, next_num)
                cur_pack = splice_fresh_ledger_and_meta(next_pack_pre, fresh_snapshot)
                cur_num, cur_title, cur_rel, cur_abs, cur_fname, cur_framing = (
                    next_num,
                    next_title,
                    next_rel,
                    next_abs,
                    next_fname,
                    next_framing,
                )
                cur_writer, cur_w_res = next_writer, next_w_res
            else:
                phase(f"Pha 3 · Anthology Clerk & Đồng bộ Chương {cur_num}")
                prev_res = await sync_anthology_phase3(
                    paths=paths,
                    ch_num=cur_num,
                    ch_title=cur_title,
                    ch_rel_path=cur_rel,
                    ch_abs_path=cur_abs,
                    ch_filename=cur_fname,
                    pack_fresh=cur_pack,
                    framing=cur_framing,
                    forward_audit_due=rev["forward_audit_due"],
                    summary=cur_w_res.get("summary", ""),
                    skip_build=True,
                )
                batch_state["needs_fallback_refresh"] = True
                results.append(prev_res)

                phase(f"Pha 0 · Nạp gói ngữ cảnh Anthology O(1) Chương {next_num}")
                cur_pack = fetch_context_pack(paths, next_num)
                cur_num, cur_title, cur_rel = parse_target_from_pack(cur_pack)
                cur_framing = detect_dossier_framing(cur_pack, "auto")
                cur_abs = (paths["proj_dir"] / cur_rel).resolve()
                cur_fname = cur_abs.name

                phase(f"Pha 1 · Viết Chương {cur_num}: {cur_title} ({cur_framing['mode']})")
                cur_writer, cur_w_res = await write_anthology_phase1(
                    paths=paths,
                    hot_card_text=hot_card_text,
                    pack_out=cur_pack,
                    framing=cur_framing,
                    ch_num=cur_num,
                    ch_title=cur_title,
                    ch_abs_path=cur_abs,
                    extra_notes=extra_notes_arg,
                    pipelined_prev_ch=None,
                )
finally:
    if batch_state["needs_fallback_refresh"]:
        log("Chạy đồng bộ dự phòng Dashboard sau khi dừng giữa batch...")
        fallback_refresh_dashboard(paths)

print(
    json.dumps(
        {"mode": execution_mode, "dossier_groups": len(dossier_groups), "completed": results},
        ensure_ascii=False,
        indent=2,
    )
)
