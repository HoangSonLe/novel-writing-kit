"""
O(1) Open-Ended Anthology / Folklore Archive Writing Workflow v1.0 for Antigravity (`run_workflow`).

Chuyên biệt cho mô hình **Kho Truyện Sưu Tầm Mở / Tuyển Tập Hồ Sơ Độc Lập** (dị bản cổ tích,
đồng dao/bài vè, truyền miệng đô thị, hồ sơ kỳ án đa thời đại có Khung Lưu Trữ 2 tầng:
Tầng B = người lưu trữ/khung hiện tại; Tầng A = thân truyện độc lập nhiều thời đại):
  - Pha 0 (0-token Python): Tự động dò layout thư mục (đa repo, không hardcode đường dẫn riêng),
    sinh `--context-pack` phẫu thuật, nạp Bản lõi nóng, tự nhận diện **vai trò khung hồ sơ**
    (`standalone` = Lời Dẫn + Thân Truyện + Lời Bạt | `open` = Lời Dẫn + Phần 1 |
    `middle` = Thân Truyện thuần | `close` = Phần Kết + Lời Bạt).
  - Pha 1 (Writer · model="inherit"): Viết chương hoàn chỉnh theo kỷ luật Anthology 2 tầng
    (tách giọng Tầng B / Tầng A, xác thực thời đại Tầng A, Mystery Folklore không giảng luật,
    Cross-Links lướt nhẹ, Plot Twist Cameo gọn lạnh nếu có) + `## Continuity Delta` chuẩn Tầng B.
  - Pha 2 + 2B Hợp Nhất (1 lần audit JSON + 2 Critic Anthology chạy song song + 1 lượt sửa gộp):
      • 0-token 14 cổng (`audit-novel-chapter.py --json`, gọi 1 lần) + Local Anthology Lint
        (kiểm cấu trúc khung `>` & `* * *`, trần chữ theo loại chương, lỗi `,”`, từ vấp TTS,
        rác Markdown, từ hiện đại chỉ khóa với thể loại cổ đại/giả tưởng).
      • Chạy song song (`parallel`):
          - `Critic-Logic` (model="inherit"): soi Xác thực Thời đại Tầng A & Mốc đơn điệu Tầng B (P0),
            Tính độc lập / Mystery Folklore / Anti-Over-Explain / Anti-Curse-Bloat (P0–P1),
            Cách ly POV & Hình học không gian–vật chứng (P0), Cross-Links, Ngoại hình trái/phải & Delta.
          - `Critic-Craft` (model="flash"): soi Khung 3 phần & Vệ sinh TTS, Phân hóa giọng Tầng B/Tầng A
            & Trượt đại từ hội thoại (P0–P1), Không khí dân gian–tâm lý (Zero Jumpscare/Slop),
            Nhịp độ & Chống kéo giãn thừa.
      • Gom toàn bộ lỗi vào ĐÚNG 1 lượt sửa duy nhất của chính Writer, rồi hậu kiểm 0-token 14 cổng
        (tối đa `max_fix_rounds`). Còn lỗi cứng → chặn đồng bộ.
  - Pha 3 (Anthology Clerk · model="flash" + Sync 0-token) & Pipelining Gối Đầu khi `count > 1`:
      • Clerk cập nhật chính xác Sổ Cái Lưu Trữ (trạng thái Tầng B, số Hồ Sơ & Di Chứng/Dư âm,
        Dòng thời gian Tầng B, đánh dấu `ĐÃ KỂ` Biên Niên Tầng A, trạng thái Cross-Links, Watchlist)
        và sinh `--meta-json` (bao gồm `milestoneUpdates` nếu khép xong một Hồ Sơ có mốc trong `tien-do.json`).
      • Chạy `sync-novel-chapter.py --audit-gate` (và tự chạy `--audit-outline` khi chạm mốc).

Args (tất cả tùy chọn):
  - project (str): Tên thư mục bộ truyện hoặc đường dẫn tương đối/tuyệt đối. Bỏ trống → tự dò nếu chỉ có 1 bộ.
  - count (int): Số chương viết liên tiếp trong 1 lần chạy. Mặc định: 1
  - next_chapter (int | None): Ép số chương bắt đầu (cho phép viết nhảy Hồ Sơ tự do). Mặc định: chương mới nhất + 1
  - framing_mode (str): `"auto"` (mặc định, tự đọc từ dàn khung) | `"standalone"` | `"open"` | `"middle"` | `"close"`
  - extra_notes (str): Ghi chú bổ sung của tác giả (tông cảm xúc, cameo, chi tiết vùng miền…). Mặc định: ""
  - fix_warnings (bool): Tự sửa luôn cảnh báo 14 cổng. Mặc định: True
  - max_fix_rounds (int): Số vòng hậu kiểm sửa thêm tối đa sau lượt sửa gộp. Mặc định: 2
  - pipeline (bool): Bật gối đầu Pha 3 (Ch. N) || Pha 1 (Ch. N+1) khi count > 1. Mặc định: True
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
                # Generic shallow scan inside immediate subdirectories (e.g. Skills folder)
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


def detect_dossier_framing(pack_text: str, framing_override: str = "auto") -> dict:
    """Detect whether this chapter opens/closes a dossier (Lời Dẫn / Ghi Chú Hậu Kiểm) from Section 1."""
    mode = (framing_override or "auto").strip().lower()
    sec1 = extract_h2_section(pack_text, 1)
    # Strip the general "### Kỷ luật khóa cứng" block so we inspect ONLY the target chapter's own beat
    beat_only = re.split(r"^###\s+Kỷ luật khóa cứng", sec1, maxsplit=1, flags=re.MULTILINE)[0]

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
            re.search(r"(?i)(?:Lời Dẫn|Mở đầu lưu trữ|Hồ sơ mở đầu|Mở Ngăn)", beat_only)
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

    # Extract dossier era hint (e.g. 1991, 1983, 2006) if present
    era_matches = re.findall(r"\b(18\d{2}|19\d{2}|20[0-2]\d)\b", beat_only)
    tier_a_years = [y for y in dict.fromkeys(era_matches) if y != "2024"]

    return {
        "mode": mode,
        "needs_intro": needs_intro,
        "needs_outro": needs_outro,
        "is_standalone": needs_intro and needs_outro,
        "era_hints": tier_a_years,
    }


def get_length_bounds(cfg: dict, framing: dict) -> tuple[int, int, int]:
    """Return (min_w, target_max_w, hard_max_w) tailored for standalone 1-ch dossier vs multi-ch chapter."""
    len_cfg = cfg.get("length", {}) if isinstance(cfg, dict) else {}
    min_w = int(len_cfg.get("minWords") or 2000)
    soft_max_w = int(len_cfg.get("softMaxWords") or 3400)
    hard_max_w = int(len_cfg.get("maxWords") or max(soft_max_w, 4200))

    if framing.get("is_standalone"):
        # 1-chapter standalone dossier includes ~450w of Lời Dẫn + Lời Bạt, so allow generous ceiling inside maxWords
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
    """Read compact list of pending milestones from tien-do.json (0-token helper for Clerk)."""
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


def build_framing_instructions(framing: dict) -> str:
    mode = framing["mode"]
    if mode == "standalone":
        return (
            "**CẤU TRÚC KHUNG 3 PHẦN BẮT BUỘC (HỒ SƠ ĐỘC LẬP 1 CHƯƠNG):**\n"
            "1. **Lời Dẫn Lưu Trữ (`180–320` chữ):** Viết bằng khối trích dẫn `> ...` ngay dưới tiêu đề H1 (giọng Ngôi 1 của Người Lưu Trữ Tầng B — điềm tĩnh, chừng mực; KHÔNG in nghiêng tên riêng; KHÔNG đặt dấu `/` hay ngày tháng số dạng `DD/MM/YYYY` trong thân văn kể; giới thiệu mã hồ sơ, nguồn tư liệu, bút phê nếu có).\n"
            "2. Dòng ngăn cách độc lập `* * *`.\n"
            "3. **Thân Truyện Độc Lập (phần trọng tâm):** Giọng kể/bối cảnh/thời đại riêng hoàn toàn của nhân chứng hoặc câu chuyện Tầng A. Tuyệt đối KHÔNG để Người Lưu Trữ Tầng B nhảy ngang bình luận phá nhịp giữa thân truyện. Kết trọn vẹn câu chuyện với dư âm lạnh gáy/ám ảnh.\n"
            "4. Dòng ngăn cách độc lập `* * *`.\n"
            "5. **Ghi Chú Hậu Kiểm (`150–280` chữ):** Viết bằng văn xuôi thường (KHÔNG bọc `*(...)*` in nghiêng toàn đoạn để tránh lỗi G2 dấu câu/tên riêng), mở đầu tự nhiên bằng dòng `Ghi chú hậu kiểm — ...` (tránh lặp ngày lịch số quá giới hạn config). Kiểm chứng báo cũ/sổ điền dã, lướt Cross-Link cực nhẹ (1–2 câu nếu dàn khung yêu cầu), và khép bằng một dư âm/Plot Twist Cameo gọn lạnh (nếu dàn khung có) — tuyệt đối KHÔNG giảng giải cơ chế siêu nhiên và KHÔNG chất đống lời nguyền nặng nề lên Người Lưu Trữ."
        )
    if mode == "open":
        return (
            "**CẤU TRÚC KHUNG 2 PHẦN BẮT BUỘC (CHƯƠNG MỞ HỒ SƠ NHIỀU CHƯƠNG):**\n"
            "1. **Lời Dẫn Lưu Trữ (`180–300` chữ):** Viết bằng khối trích dẫn `> ...` ngay dưới tiêu đề H1 (giọng Ngôi 1 Tầng B).\n"
            "2. Dòng ngăn cách độc lập `* * *`.\n"
            "3. **Thân Truyện Phần 1:** Dựng trọn vẹn bối cảnh thời đại Tầng A và đẩy căng thẳng tới đúng ĐIỂM DỪNG CỨNG (cliffhanger sắc). **TUYỆT ĐỐI KHÔNG** viết Ghi Chú Hậu Kiểm / Lời Bạt ở cuối chương này!"
        )
    if mode == "close":
        return (
            "**CẤU TRÚC KHUNG 2 PHẦN BẮT BUỘC (CHƯƠNG KHÉP HỒ SƠ NHIỀU CHƯƠNG):**\n"
            "1. **Thân Truyện Phần Kết:** Mở thẳng vào mạch chuyện đang bỏ ngỏ từ chương trước (**TUYỆT ĐỐI KHÔNG** chèn Lời Dẫn Lưu Trữ `> ...` ở đầu chương!), đưa hồ sơ đến cao trào và kết cục trọn vẹn.\n"
            "2. Dòng ngăn cách độc lập `* * *`.\n"
            "3. **Ghi Chú Hậu Kiểm (`150–280` chữ):** Văn xuôi thường (KHÔNG bọc in nghiêng cả đoạn), đối chiếu tư liệu/Cross-Links nhẹ và dư âm/Plot Twist Cameo gọn lạnh — không giảng giải luật siêu nhiên."
        )
    return (
        "**CẤU TRÚC CHƯƠNG GIỮA HỒ SƠ NHIỀU CHƯƠNG:**\n"
        "- Viết **Thân Truyện thuần túy**, nối thẳng mạch đang dang dở từ chương trước và dừng chính xác ở ĐIỂM DỪNG CỨNG.\n"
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

    # 1. Word count bounds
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

    # 2. Framing Device structural verification
    dividers = re.findall(r"(?m)^\s*\*\s*\*\s*\*\s*$", body_no_h1)
    first_nonempty = next((ln.strip() for ln in body_no_h1.splitlines() if ln.strip()), "")
    has_blockquote_intro = first_nonempty.startswith(">")

    if framing["needs_intro"] and not has_blockquote_intro:
        findings.append(
            "[LOCAL · Khung Lời Dẫn] Chương mở Hồ Sơ thiếu khối trích dẫn `> ...` (Lời Dẫn Lưu Trữ) ngay sau tiêu đề H1."
        )
    if (not framing["needs_intro"]) and has_blockquote_intro:
        findings.append(
            "[LOCAL · Khung Lời Dẫn] Chương giữa/khép Hồ Sơ KHÔNG được mở đầu bằng khối Lời Dẫn `> ...`."
        )
    if framing["is_standalone"] and len(dividers) < 2:
        findings.append(
            f"[LOCAL · Khung 3 Phần] Hồ Sơ độc lập 1 chương cần ít nhất 2 dòng ngăn `* * *` "
            f"(Lời Dẫn → `* * *` → Thân Truyện → `* * *` → Ghi Chú Hậu Kiểm); hiện chỉ có {len(dividers)}."
        )
    elif (framing["needs_intro"] or framing["needs_outro"]) and len(dividers) < 1:
        findings.append(
            "[LOCAL · Khung Lưu Trữ] Thiếu dòng ngăn cách `* * *` giữa phần Khung Lưu Trữ (Tầng B) và Thân Truyện (Tầng A)."
        )
    if framing["needs_outro"]:
        tail_after_last_div = re.split(r"(?m)^\s*\*\s*\*\s*\*\s*$", body_no_h1)[-1].strip()
        if tail_after_last_div.startswith("*(") or tail_after_last_div.startswith("*Ghi chú"):
            findings.append(
                "[LOCAL · Định dạng Lời Bạt] Không bọc Ghi Chú Hậu Kiểm trong chữ in nghiêng `*...*` "
                "(dễ kích hoạt lỗi G2 in nghiêng tên riêng & thiếu dấu chấm cuối dòng) — viết bằng văn xuôi thường."
            )

    # 3. Parenthetical (tháng ...) inside spoken dialogue
    for m in re.finditer(r"“[^”\n]*\(tháng\s+[^)]+\)[^”\n]*”", body):
        findings.append(
            f"[LOCAL · Thoại có chú thích tháng] Không đặt '(tháng ...)' trong lời thoại: {m.group(0)[:90]}"
        )

    # 4. TTS identical-syllable stutters (safe for legitimate folklore onomatopoeia like 'bập bùng', 'tò te', 'lộc cộc')
    stutter_re = re.compile(r"(?i)\b(đều đều|rào rào|keng keng|ngà ngà|là là|phăm phăm)\b")
    for m in stutter_re.finditer(body_no_h1):
        start = max(0, m.start() - 25)
        end = min(len(body_no_h1), m.end() + 25)
        snippet = body_no_h1[start:end].replace("\n", " ")
        findings.append(
            f"[LOCAL · Từ láy vấp TTS] '{m.group(0)}' trong: ...{snippet}... "
            f"(đổi sang từ thuần tự nhiên như 'đều đặn', 'rào rạt', 'vang khẽ'…)"
        )

    # 5. Modern science/industrial loanwords out of era (skip for modern/horror/sci-fi presets)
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

    # 6. Heavy textbook/engineering-report jargon (ALL presets)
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

    # 7. Over-slicing fractional seconds like a lab log
    frac_sec_matches = re.findall(
        r"(?i)(?:(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín)\s+phần\s+(?:mười|trăm)\s+giây|\b0,[1-9]\s*(?:giây|s)\b)",
        body,
    )
    if len(frac_sec_matches) >= 3:
        findings.append(
            f"[LOCAL · Chẻ nhỏ thời gian quá mức] Phát hiện {len(frac_sec_matches)} lần chia phần mười/trăm giây "
            f"({', '.join(frac_sec_matches[:5])}) — đổi sang 'một nhịp tim / nửa hơi thở / chớp mắt'."
        )

    # 8. Dual-Timeline G10 Guard: Continuity Delta should ONLY use DD/MM/YYYY for Tầng B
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


def run_audit_once(
    paths: dict,
    ch_filename: str,
    ch_abs_path: Path,
    ch_num: int,
    framing: dict,
) -> dict:
    """Run audit-novel-chapter.py --json ONCE (zero redundant calls) + local anthology lint."""
    rc, out_json_raw, err_txt = run_py(
        paths["audit_script"],
        ["--project", str(paths["proj_dir"]), "--chapter", ch_filename, "--json"],
        paths["ws_root"],
    )
    errors: list[str] = []
    warnings: list[str] = []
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
            errors = list(c0.get("errors") or [])
            warnings = list(c0.get("warnings") or [])
            words_h1 = int(c0.get("wordsWithH1") or 0)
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
   - Giọng Tầng A (Nhân chứng / câu chuyện độc lập): đổi hẳn khẩu khí, nhịp thở, sắc thái cảm xúc đúng chất Hồ Sơ này (mộc mạc, tội lỗi, ám ảnh sông nước / đường đêm / bao cấp / đô thị…). Tuyệt đối không dùng jumpscare rẻ tiền hay triết lý sáo rỗng.
4. **Kỷ luật *Mystery Folklore*, Cross-Links & *Plot Twist Cameo*:**
   - Cấm giảng giải cơ chế siêu nhiên thành bảng luật/giáo trình; cấm kéo về âm mưu trùm cuối hay đại kết thúc vũ trụ; tuyệt đối `0` rò rỉ Lore Loại 2.
   - Cross-Links (nếu dàn khung có) chỉ lướt tự nhiên 1–2 câu như hạt bụi cho độc giả tinh mắt tự ghép.
   - Plot Twist Cameo ở cuối Lời Bạt (nếu có): cực gọn, lạnh gáy, bỏ ngỏ tinh tế (1–3 câu), KHÔNG chất đống lời nguyền nặng nề lên Người Lưu Trữ.
5. **Xưng hô & Ngoại hình bất biến:** {pronoun_rule} Khớp tuyệt đối trái/phải mọi vết sẹo, nốt ruồi, vết bớt, tay thuận trong Sổ Cái Mục 3.
6. **Vệ sinh TTS & Cú pháp thuần Việt:** Ngoặc kép cong `“...”`, dấu ba chấm `…`, **CẤM** dấu phẩy đóng ngoặc kiểu tiếng Anh `,”`, **CẤM** dấu `/`, **CẤM** `...` ASCII, **CẤM** `*Tên Riêng*`, **CẤM** `**bold**` hay `` `code` `` trong thân chương, **CẤM** `(tháng ...)` trong lời thoại, tránh từ láy trùng âm đôi vấp TTS (`đều đều`, `rào rào`, `ngà ngà`, `là là`, `keng keng`), sạch 100% Danh sách Đen (`không chỉ... mà còn`, `một cách `, `chạy dọc sống lưng`, `lạnh sống lưng`, `tựa hồ`, `nhất thời`, `không khỏi`, `bất giác`, `thầm nghĩ`, `bỗng dưng`, `quả nhiên`, `đồng tử co rút mạnh`).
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
        role=f"Anthology Writer · Chương {ch_num}",
        model="inherit",
    )
    w_res = await writer(writer_prompt, WRITER_SCHEMA)
    if not ch_abs_path.exists():
        raise RuntimeError(f"Writer kết thúc nhưng không thấy file chương tại {ch_abs_path}")
    log(
        f"Writer hoàn tất Chương {ch_num} (framing={framing['mode']}): "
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
) -> dict:
    """Phase 2 + 2B Unified: 0-token 14-gate audit + Parallel Anthology Critics (Logic inherit || Craft flash) -> 1 unified repair."""
    phase(f"Pha 2+2B · Kiểm định 14 cổng & Phản biện Anthology song song Chương {ch_num}")

    novel_title = str(paths["cfg"].get("novelTitle") or paths["proj_dir"].name)
    min_w, target_max_w, hard_max_w = get_length_bounds(paths["cfg"], framing)
    era_hint_str = (
        ", ".join(framing["era_hints"])
        if framing.get("era_hints")
        else "đúng năm trong dàn khung"
    )
    pronoun_rule = build_pronoun_rule_text(paths["cfg"])

    # Step 1: 0-token 14-gate audit (1 single JSON call) + local anthology lint
    audit_info = run_audit_once(paths, ch_filename, ch_abs_path, ch_num, framing)
    forward_audit_due = audit_info["forward_audit_due"]
    log(
        f"Audit sơ bộ Ch.{ch_num}: exit={audit_info['exit_code']}, chữ={audit_info['words_h1']}, "
        f"lỗi={len(audit_info['errors'])}, cảnh báo={len(audit_info['warnings'])}, "
        f"local={len(audit_info['local_issues'])}"
    )

    # Step 2: Parallel Anthology Dual Critics — Logic on `inherit`, Craft on `flash`
    chapter_text = ch_abs_path.read_text(encoding="utf-8")

    logic_prompt = f"""Bạn là Biên Tập Viên Phản Biện Logic, Thời Đại & Canon (Adversarial Anthology Critic) cực kỳ khắt khe cho kho truyện 《{novel_title}》. Nhiệm vụ của bạn là BẮT LỖI thật sâu, KHÔNG khen xã giao, KHÔNG bỏ qua lỗ hổng nhỏ.

Bỏ qua lỗi dấu câu/từ vấp TTS (đã có Critic Văn Phong xử lý song song) — dồn 100% tập trung vào **4 trục sát thủ cho Kho Truyện Sưu Tầm Mở**:
1. **Xác Thực Thời Đại Tầng A (`{era_hint_str}`) & Dòng Thời Gian Đơn Điệu Tầng B (P0):**
   - Trong Thân Truyện Độc Lập (Tầng A), có bất kỳ vật dụng, công nghệ, tiền tệ, ánh sáng, cách sinh hoạt hay thuật ngữ nào đi trước thời đại của Hồ Sơ đó không? (Vd: năm 1991/1994 mà có đèn LED trắng hiện đại, điện thoại thông minh, mã QR, nhựa công nghiệp hiện đại lạc thời…).
   - Trong `## Continuity Delta`, mốc ngày/giờ PHẢI là ngày của **Tầng B** và tăng tiến đơn điệu so với chương trước ở Mục 2 & Mục 3; mọi số đếm Hồ Sơ / Di Chứng Thực phải cộng–trừ chuẩn xác 100%.
2. **Tính Độc Lập, Kỷ Luật *Mystery Folklore* & Chống Lời Nguyền Nặng Nề (P0–P1):**
   - Vai trò khung chương này là `{framing['mode']}` (`needs_intro={framing['needs_intro']}`, `needs_outro={framing['needs_outro']}`). Thân truyện độc lập có bị Người Lưu Trữ Tầng B nhảy ngang cắt nhịp không? Nếu là hồ sơ 1 chương (`standalone`), câu chuyện có trọn vẹn cao trào–nhân quả–dư âm không?
   - Có đoạn nào sa đà **giảng giải cơ chế siêu nhiên thành bảng luật**, lộ mùi âm mưu trùm cuối/tận thế, hay rò rỉ **Lore Loại 2** không?
   - Nếu Lời Bạt có *Plot Twist Cameo* nhá hàng: có giữ gọn lạnh, bỏ ngỏ tự nhiên (1–3 câu) thay vì chất đống lời nguyền nặng nề lên Người Lưu Trữ không?
3. **Cách Ly POV, Hình Học Không Gian & Tính Thực Tế Vật Chứng (P0 — Zero Knowledge Leak & Zero Idiot-Ball):**
   - Nhân chứng Tầng A CHỈ biết những gì chính họ trực tiếp thấy/nghe/trải qua trong câu chuyện (tuyệt đối không biết chuyện của năm 2024 hay thông tin của Hồ Sơ khác).
   - Hình học không gian (cầu gỗ, dòng nước, bến rạch, đèn pin, độ trơn, vị trí túi tiền/vật chứng, khoảng cách…) và phản ứng tâm lý nhân vật có hợp lý thực tế không, có ai bị hạ trí bất hợp lý không?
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
   - Khớp đúng vai trò khung `{framing['mode']}` (`needs_intro={framing['needs_intro']}`, `needs_outro={framing['needs_outro']}`): Lời Dẫn dùng `> ...`, ngăn cách bằng `* * *`, Lời Bạt viết văn xuôi thường không bọc `*...*`.
   - Sạch 100% cú pháp thoại thuần Việt (`“...”`, CẤM `,”`), CẤM in nghiêng tên riêng, CẤM `(tháng ...)` trong thoại, CẤM dấu `/` hay `...` ASCII, CẤM từ láy trùng âm đôi vấp TTS (`đều đều`, `rào rào`…) hoặc lặp từ cận kề.
2. **Phân Hóa Giọng Tầng B / Tầng A & Khóa Trượt Đại Từ (P0–P1):**
   - Giọng Tầng B (người lưu trữ điềm tĩnh, chừng mực) có tách bạch rõ với giọng Tầng A (khẩu khí địa phương/nhân chứng riêng của Hồ Sơ này) không?
   - {pronoun_rule} Soi CỰC KỸ từng đoạn hội thoại để bắt lỗi **trượt đại từ giữa chừng** (vd đang xưng `cháu – chú` bỗng trượt sang `tôi – chú`, hay đổi `mày – tao` sang `ông – tôi` vô cớ trong cùng cảnh)!
   - Kiểm tra lại trái/phải vết sẹo, nốt ruồi, vết bớt theo Mục 3.
3. **Chất Văn Dân Gian, Không Khí & Chống Sáo Ngữ AI / Jumpscare Rẻ Tiền (P1):**
   - Không khí rờn rợn/bi thương/tội lỗi có được dựng từ giác quan đời thực (mùi, tiếng, ánh sáng, thói quen nghề nghiệp) thay vì jumpscare la hét rẻ tiền không?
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

    # Step 3: Merge ALL findings into ONE unified repair call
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

        # Step 4: 0-token post-repair 14-gate verification (bounded fallback)
        audit_passed = False
        for re_attempt in range(max_fix_rounds + 1):
            audit_info = run_audit_once(paths, ch_filename, ch_abs_path, ch_num, framing)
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
                        f"Ch.{ch_num} còn cảnh báo nhỏ sau hết vòng hậu kiểm, 0 lỗi cứng → tiếp tục đồng bộ."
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
    }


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
    mode_tag = "skip-build (chờ chốt cuối batch)" if skip_build else "full sync + sync-check"
    log(
        f"Hoàn tất đồng bộ Chương {ch_num} ({mode_tag}): {prog.get('words', '?')} chữ · "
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


# ======================================================================
# Entry point (Open-Ended Anthology Zero-Quality-Loss Pipelined Engine)
# ======================================================================
project_arg = str(args.get("project", ""))
count = max(1, int(args.get("count", 1)))
next_chapter_arg = args.get("next_chapter", None)
if next_chapter_arg is not None:
    next_chapter_arg = int(next_chapter_arg)
framing_arg = str(args.get("framing_mode", "auto"))
extra_notes_arg = str(args.get("extra_notes", ""))
fix_warnings_arg = bool(args.get("fix_warnings", True))
max_fix_rounds_arg = max(0, int(args.get("max_fix_rounds", 2)))
pipeline_enabled = bool(args.get("pipeline", True))

paths = resolve_paths(project_arg)
hot_card_text = paths["hot_card"].read_text(encoding="utf-8")

results: list[dict] = []
batch_state = {"needs_fallback_refresh": False}

try:
    phase("Pha 0 · Nạp gói ngữ cảnh Anthology O(1)")
    cur_override = next_chapter_arg
    cur_pack = fetch_context_pack(paths, cur_override)
    cur_num, cur_title, cur_rel = parse_target_from_pack(cur_pack)
    cur_framing = detect_dossier_framing(cur_pack, framing_arg)
    cur_abs = (paths["proj_dir"] / cur_rel).resolve()
    cur_fname = cur_abs.name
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

    for idx in range(count):
        is_last = idx == (count - 1)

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

        next_override = (next_chapter_arg + idx + 1) if next_chapter_arg is not None else (cur_num + 1)

        if pipeline_enabled:
            next_pack_pre = fetch_context_pack(paths, next_override)
            next_num, next_title, next_rel = parse_target_from_pack(next_pack_pre)
            next_framing = detect_dossier_framing(next_pack_pre, "auto")
            next_abs = (paths["proj_dir"] / next_rel).resolve()
            next_fname = next_abs.name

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

            phase(f"Pha 0 · Nạp gói ngữ cảnh Anthology O(1) Chương {next_override}")
            cur_pack = fetch_context_pack(paths, next_override)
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

print(json.dumps({"completed": results}, ensure_ascii=False, indent=2))
