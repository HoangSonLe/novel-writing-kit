"""
O(1) Novel Chapter Writing Workflow v2.0 (Zero-Quality-Loss Pipeline) for Antigravity (`run_workflow`).

Kiến trúc Vùng Xanh — Tăng tốc ~35–45%, GIỮ NGUYÊN 100% chất lượng văn & logic:
  - Pha 0 (0-token Python): Sinh `--context-pack` phẫu thuật & nạp Bản lõi nóng.
  - Pha 1 (Writer · model="inherit"): Viết chương hoàn chỉnh + Continuity Delta.
  - Pha 2 + 2B Hợp Nhất (1 lần audit JSON + 2 Critic chạy song song + 1 lượt sửa gộp):
      • 0-token 14 cổng (`audit-novel-chapter.py --json`, gọi 1 lần duy nhất) + Local Lint.
      • Chạy song song (`parallel`):
          - `Critic-Logic` (model="inherit" — GIỮ NGUYÊN model mạnh): soi POV/Tri thức (P0),
            Hình học/Thời gian/Zero Freeze-Time (P0), Số học tồn kho (P0), Zero Idiot-Ball & Delta.
          - `Critic-Craft` (model="inherit" — 0 flash): soi từ hiện đại lạc thời đại, thoại/xưng hô/ngoại hình,
            độ dài, One-Time Exposition, Anti-Stat-Block & điểm dừng cứng.
      • Gom toàn bộ lỗi (14 cổng + Local Lint + Critic-Logic + Critic-Craft) vào ĐÚNG 1 lượt sửa
        duy nhất của chính Writer, sau đó hậu kiểm 0-token 14 cổng (tối đa `max_fix_rounds`).
  - Pha 3 (Clerk · model="inherit" + Sync 0-token) & Pipelining Gối Đầu khi `count > 1`:
      • Ngay khi Ch. N chốt bản cuối trên đĩa, chạy song song (`parallel`):
          - Nhánh A: Pha 3 của Ch. N (Clerk cập nhật Sổ Cái + `sync-novel-chapter.py --skip-build`)
          - Nhánh B: Pha 1 của Ch. N+1 (Writer nhận 320 chữ đuôi thật + Continuity Delta thật của Ch. N)
      • Sau khi cả hai xong, tự làm mới Mục 3 (Sổ Cái hậu-Ch. N) & Mục 7 (Dashboard hậu-Ch. N) cho
        Ch. N+1 trước khi chạy Pha 2+2B (Critic & Audit luôn đối chiếu trên Sổ Cái mới nhất 100%).
      • Build Dashboard tùy chọn (nếu bộ có cấu hình) + `--sync-check` chạy 1 lần chốt
        ở chương cuối batch (và có `finally` bảo vệ nếu dừng giữa chừng).

Args (tất cả tùy chọn):
  - project (str): Tên thư mục bộ truyện trong `novels/` hoặc đường dẫn. Nếu bỏ trống và `novels/` chỉ có 1 bộ → tự chọn.
  - `count` (int): Số chương viết liên tiếp trong 1 lần chạy. Mặc định: 1
  - `next_chapter` (int | None): Ép số chương bắt đầu. Mặc định: chương mới nhất + 1
  - `extra_notes` (str): Ghi chú bổ sung của tác giả. Mặc định: ""
  - `fix_warnings` (bool): Tự sửa luôn cảnh báo 14 cổng. Mặc định: True
  - `max_fix_rounds` (int): Số vòng hậu kiểm sửa thêm tối đa sau lượt sửa gộp. Mặc định: 2
  - `pipeline` (bool): Bật gối đầu Pha 3 (Ch. N) || Pha 1 (Ch. N+1) khi count > 1. Mặc định: True
  - `skip_dialogue_polish` (bool): Bật True để tắt Pha PA1 (Claude Opus chuốt riêng thoại `“...”` + Gemini High Diff-Guard). Mặc định: False
  - `skip_dialogue_guard` (bool): Bật True để bỏ qua Diff-Guard Gemini High. Mặc định: False
  - `dialogue_backend` (list/str): Chuỗi backend cho Opus chuốt thoại. Mặc định: `["claude", "antigravity"]` (hoặc `["antigravity"]` khi `no_cli=True`)
  - `dialogue_claude_model` / `dialogue_claude_effort`: mặc định `"opus"` / `"high"`
  - `dialogue_opus_ag_model`: mặc định `"Claude Opus 5.5 (High)"`
  - `dialogue_guard_model`: mặc định `"Gemini Neon (High)"`
  - `no_cli` (bool): Bật True để không gọi `claude` CLI ngoài. Mặc định: False
"""

import asyncio
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


MODERN_EXEMPT_PRESETS = {"do-thi-viet-nam", "sci-fi"}


def resolve_paths(project_arg: str) -> dict:
    ws_root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
    novels_root = ws_root / "novels"

    if project_arg.strip():
        cand = Path(project_arg)
        if cand.is_absolute() and cand.is_dir():
            proj_dir = cand
        elif (ws_root / project_arg).is_dir():
            proj_dir = (ws_root / project_arg).resolve()
        elif (novels_root / project_arg).is_dir():
            proj_dir = (novels_root / project_arg).resolve()
        else:
            raise FileNotFoundError(
                f"Không tìm thấy thư mục dự án tiểu thuyết '{project_arg}' trong {novels_root}"
            )
    else:
        found = [
            p.resolve()
            for p in sorted(novels_root.iterdir())
            if p.is_dir() and not p.name.startswith(".") and (
                (p / "novel-audit.config.json").exists() or (p / "chuong").is_dir()
            )
        ] if novels_root.is_dir() else []
        if len(found) == 1:
            proj_dir = found[0]
        elif not found:
            raise FileNotFoundError(
                f"Chưa có bộ truyện nào trong {novels_root}. Hãy chạy --init-config --scaffold trước."
            )
        else:
            names = ", ".join(p.name for p in found)
            raise ValueError(
                f"Có {len(found)} bộ truyện trong {novels_root} ({names}). Hãy truyền rõ tham số `project`."
            )

    cfg_path = proj_dir / "novel-audit.config.json"
    cfg: dict = {}
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}

    ledger_name = cfg.get("paths", {}).get("ledgerFile", "so-cai-nhat-quan.md")

    return {
        "ws_root": ws_root,
        "proj_dir": proj_dir,
        "cfg": cfg,
        "audit_script": ws_root / "tools" / "audit-novel-chapter.py",
        "sync_script": ws_root / "tools" / "sync-novel-chapter.py",
        "dialogue_polish_script": ws_root / "tools" / "polish-dialogue-hybrid.py",
        "hot_card": ws_root / "skills" / "ban-loi-nong-o1.md",
        "ledger": proj_dir / ledger_name,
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
    """Replace an H2 numbered section (## N. ...) cleanly without touching other sections."""
    if not new_section.strip():
        return pack_text
    pattern = rf"(^##\s+{section_num}\.\s+[\s\S]*?)(?=^##\s+\d+\.\s+|\Z)"
    replacement = new_section.strip() + "\n\n"
    if re.search(pattern, pack_text, flags=re.MULTILINE):
        return re.sub(pattern, lambda _: replacement, pack_text, count=1, flags=re.MULTILINE)
    return pack_text.rstrip() + "\n\n" + new_section.strip() + "\n"


def splice_fresh_ledger_and_meta(pack_pre: str, fresh_pack: str) -> str:
    """Keep Mục 1/2/4/5/6 from pre-write pack (exact Ch. N-1 tail & Delta), refresh Mục 3 & 7 post-sync."""
    updated = pack_pre
    fresh_sec3 = extract_h2_section(fresh_pack, 3)
    fresh_sec7 = extract_h2_section(fresh_pack, 7)
    if fresh_sec3:
        updated = replace_h2_section(updated, 3, fresh_sec3)
    if fresh_sec7:
        updated = replace_h2_section(updated, 7, fresh_sec7)
    return updated


def inject_pipeline_notice(pack_text: str, prev_ch_num: int) -> str:
    """Add an explicit notice before Mục 3 when Writer runs in parallel with Clerk of Ch. N-1."""
    notice = (
        f"> ⚠️ **LƯU Ý PIPELINE GỐI ĐẦU:** Ảnh chụp Sổ Cái ở Mục 3 dưới đây được lấy ngay trước "
        f"Chương {prev_ch_num} trong lúc Clerk đang đồng bộ nền. **Mọi biến động mới nhất của "
        f"Chương {prev_ch_num} (mốc ngày/giờ, vị trí, thương tích, số dư tồn kho, tri thức nhân vật) "
        f"đều đã chốt 100% trong `Continuity Delta` ở Mục 2 phía trên và LUÔN có quyền ưu tiên cao nhất.**\n\n"
    )
    m = re.search(r"^##\s+3\.", pack_text, flags=re.MULTILINE)
    if m:
        return pack_text[: m.start()] + notice + pack_text[m.start() :]
    return notice + pack_text


def get_length_bounds(cfg: dict) -> tuple[int, int]:
    len_cfg = cfg.get("length", {}) if isinstance(cfg, dict) else {}
    min_w = int(len_cfg.get("minWords") or 2000)
    soft_max_w = int(len_cfg.get("softMaxWords") or len_cfg.get("maxWords") or 3500)
    return min_w, soft_max_w


def is_milestone_chapter(cfg: dict, ch_num: int) -> bool:
    oa_cfg = cfg.get("outlineAudit", {}) if isinstance(cfg, dict) else {}
    m_list = oa_cfg.get("milestoneChapters") or []
    if m_list:
        return ch_num in m_list
    return ch_num > 0 and (ch_num % 8 == 0)


def extra_local_lint(chapter_text: str, words_with_h1: int, cfg: dict) -> list[str]:
    """Zero-token local checks enforcing strict quality lessons."""
    body = re.split(r"\n##\s*Continuity Delta", chapter_text, maxsplit=1)[0]
    min_w, soft_max_w = get_length_bounds(cfg)
    preset = str(cfg.get("genrePreset", "dark-fantasy-quy-bi")).lower()
    findings: list[str] = []

    if words_with_h1 > soft_max_w:
        findings.append(
            f"[LOCAL · Độ dài] Chương dài {words_with_h1} chữ (vượt trần mềm {soft_max_w} chữ — "
            f"hãy cắt gọn mượt về {min_w}–{soft_max_w - 20} chữ)."
        )
    # 1. Parenthetical (tháng ...) inside spoken dialogue
    for m in re.finditer(r"“[^”\n]*\(tháng\s+[^)]+\)[^”\n]*”", body):
        findings.append(
            f"[LOCAL · Thoại có chú thích tháng] Không đặt '(tháng ...)' trong lời thoại: {m.group(0)[:90]}"
        )
    # 2. Modern science/industrial loanwords out of era (skip for modern/sci-fi genres)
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
    # 3. Heavy textbook/engineering-report jargon (ALL presets, including sci-fi)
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
    # 4. Over-slicing fractional seconds like a lab log (allow 1-2 mentions of a named move)
    frac_sec_matches = re.findall(
        r"(?i)(?:(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín)\s+phần\s+(?:mười|trăm)\s+giây|\b0,[1-9]\s*(?:giây|s)\b)",
        body,
    )
    if len(frac_sec_matches) >= 3:
        findings.append(
            f"[LOCAL · Chẻ nhỏ thời gian quá mức] Phát hiện {len(frac_sec_matches)} lần chia phần mười/trăm giây "
            f"({', '.join(frac_sec_matches[:5])}) — cấm chẻ khoảnh khắc kiểu phép cộng 0,4s + 0,4s + 0,3s; "
            f"chỉ giữ tối đa 1–2 lần nếu là tên tuyệt kỹ cố định, còn lại đổi sang 'một nhịp tim / nửa hơi thở / chớp mắt'."
        )
    return findings


def run_audit_once(paths: dict, ch_filename: str, ch_abs_path: Path, ch_num: int) -> dict:
    """Run audit-novel-chapter.py --json ONCE (zero redundant calls) + local lint."""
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
    local_issues = extra_local_lint(chapter_text, words_h1, paths["cfg"])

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
    """Safety net: rebuild custom Dashboard (nếu bộ có cấu hình) nếu dừng giữa batch sau --skip-build."""
    cfg = paths["cfg"]
    dash_cfg = (cfg.get("paths") or {}).get("dashboardScript")
    if not dash_cfg:
        return
    cand = Path(str(dash_cfg))
    dash_script = cand if cand.is_absolute() else (paths["ws_root"] / cand)
    if not dash_script.exists():
        dash_script = paths["proj_dir"] / cand
    if dash_script.exists():
        run_py(dash_script, [], paths["ws_root"])


WRITER_SCHEMA = {
    "type": "object",
    "properties": {
        "chapter_path": {"type": "string"},
        "chapter_title": {"type": "string"},
        "summary": {"type": "string"},
        "callbacks_checked": {"type": "array", "items": {"type": "string"}},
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
    },
    "required": ["giaiDoan", "mocNienBieu", "logSummary", "ledger_updated"],
}


async def write_chapter_phase1(
    paths: dict,
    hot_card_text: str,
    pack_out: str,
    ch_num: int,
    ch_title: str,
    ch_abs_path: Path,
    extra_notes: str,
    pipelined_prev_ch: int | None = None,
) -> tuple:
    """Phase 1: Writer (inherit) writes full chapter + Continuity Delta cleanly."""
    min_w, soft_max_w = get_length_bounds(paths["cfg"])
    preset = str(paths["cfg"].get("genrePreset", "dark-fantasy-quy-bi")).lower()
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

    era_rule = (
        "3. **Cấm tuyệt đối từ khoa học/công nghiệp hiện đại lạc thời đại:** KHÔNG dùng `ô-xít`, "
        "`đối lưu`, `địa chất`, `tần số`, `bazan`, `bavia`, `ê-tô`, `đặc vụ`, `phản ứng hóa học`, "
        "`áp suất khí quyển`, `vật lý`, `tâm lý học`, `dữ liệu`, `hệ thống mạng`... Luôn diễn đạt "
        "bằng từ ngữ nghề thợ/bản địa đúng thời đại.\n"
        if preset not in MODERN_EXEMPT_PRESETS
        else (
            "3. **Ngôn ngữ trực quan & Tảng Băng Trôi (Cấm văn báo cáo kỹ thuật):** Giữ đúng hệ từ vựng bối cảnh "
            "nhưng TUYỆT ĐỐI KHÔNG viết như sách giáo khoa điện học/vật lý/giải phẫu (`trở kháng`, `lõi ferit`, "
            "`điện dung`, `trục trống đảo pha`, `trường định pha`, `đốt sống ngực thứ ba/tư`...), KHÔNG chẻ nhỏ "
            "khoảnh khắc thành phép cộng `0,4s + 0,4s + 0,3s` (chỉ gọi tên chiêu cố định tối đa 1–2 lần nếu cần, "
            "còn lại tả bằng `một nhịp tim / nửa hơi thở / chớp mắt`), và khóa **tối đa 1 thuật ngữ riêng của truyện "
            "trong cùng 1 câu**.\n"
        )
    )

    writer_standing = (
        "Bạn là tác giả tiểu thuyết chuyên nghiệp tuân thủ nghiêm ngặt chế độ O(1) "
        "của Novel Writing Kit. CẤM đọc toàn bộ `tien-do.json`, `story-bible.md`, "
        "`so-cai-nhat-quan.md`, `dan-khung-*.md`, hay toàn bộ chương cũ "
        "(chỉ dùng tìm kiếm/grep chọn lọc nếu thực sự cần xác minh một "
        "chi tiết callback cụ thể). Trả lời mọi ghi chú bằng tiếng Việt."
    )

    writer_prompt = f"""Viết hoàn chỉnh **Chương {ch_num}: {ch_title}** và ghi trực tiếp ra file `{ch_abs_path}`.

### Luật thực thi bắt buộc (Bản lõi nóng)
{hot_card_text}

### Gói ngữ cảnh phẫu thuật O(1) (`--context-pack`)
{pack_for_writer}
{notes_block}

### Yêu cầu kỹ thuật bắt buộc trước khi gọi `finish`
1. Độ dài thân chương + H1: khóa chặt trong khoảng **{min_w}–{soft_max_w - 20} chữ** (tuyệt đối KHÔNG vượt quá {soft_max_w} chữ; không viết lan man, không tóm tắt tua nhanh dàn ý, dừng chính xác ở ĐIỂM DỪNG CỨNG — cấm lấn sang chương sau).
2. Thoại thuần Việt 100% dùng ngoặc kép cong `“...”`, dấu ba chấm `…`, KHÔNG dùng dấu `/` trong thân chương, **CẤM TUYỆT ĐỐI mọi dấu `*` trong thân chương** (cấm `*in nghiêng*`, `**bold**`, `* * *` để TTS không đọc thành "sao" — chuyển cảnh chỉ dùng dòng trống + câu neo thời gian/không gian), KHÔNG dùng `---` giữa thân chương hay `` `code` `` trong thân chương.
{era_rule}4. **Cấm tuyệt đối `(tháng ...)` trong lời thoại `“...”`:** Trong thoại chỉ nói tự nhiên (`tháng một`, `tháng tư`, `hồi đầu năm`, `mấy hôm trước`), CHỈ mở ngoặc chú thích `(tháng ...)` ở văn kể khi dùng tên tháng dân gian.
5. **Cách ly POV & Tri thức tuyệt đối (Zero Knowledge Leak):** Soát từng chi tiết trong suy nghĩ và lời thoại của từng nhân vật — một nhân vật CHỈ được nhắc những gì chính người đó trực tiếp thấy hoặc được báo cáo trong canon (tuyệt đối không để nhân vật A vô tình biết vật phẩm/vết tích/bí mật chỉ nhân vật B biết).
6. **Hình học không gian, thời gian & hành động thực tế (Zero Freeze-Time):** Cấm để địch "đứng hình chờ Main nhặt đồ"; mọi lối vào/ra, vị trí dây thừng/cửa/vật cản, thương tích, nhịp thời gian khớp 100% giữa các chương liền kề.
7. Sạch 100% Danh sách Đen (cấm `không chỉ... mà còn`, `một cách `, `tựa hồ`, `nhất thời`, `không khỏi`, `bất giác`, `thầm nghĩ`, `bỗng dưng`, `quả nhiên`, `đồng tử co rút mạnh`, từ họ hàng Việt `bác`/`chú` kể cả trong `bác bỏ`, từ láy trùng âm đôi vấp TTS như `ngà ngà`/`là là`/`keng keng`).
8. Khóa ngày–giờ 3 tầng: `0` ngày lịch trong thoại, ưu tiên `0` ngày lịch/giờ phút lẻ trong thân chương; tuyệt đối `0` rò rỉ Lore Loại 2 của Quyển.
9. **Rõ Nhân–Quả Trực Quan, Quy Tắc Số 3 & Chống Điểm Danh Đồ (*Mental-Movie Clarity · Zero Inline Inventory*):** Với lần đầu thực hiện quy trình cốt lõi (pha thuốc, tẩy tạp, phá bẫy lớn, kích cơ chế mới), đi rõ 3 nhịp trực quan đọc 1 lần thấy ngay (*làm gì → tương tác/chọi nhau ra sao → sai thì hỏng ở đâu*, cấm nhảy cóc kiểu "bỏ đồ vào tự tan" và cũng cấm kê hóa đơn ốc vít/giá lẻ); từ lần thứ hai trở đi (tái khắc, tái chế phôi cũ, nạp đồ, lọc thuốc định kỳ) **nén gọn 1–2 câu**. Trong 1 cảnh chỉ giữ tối đa **2–3 vật chứng/giấy tờ** hoặc **2–3 mốc không gian nhìn thấy bằng mắt** (phép tính >2 bước chỉ nêu số tròn kết quả trong thân văn/thoại, cộng–trừ chi li chốt ở `## Continuity Delta`; cấm rải la bàn 6–7 hướng); **1 đoạn = 1 khoảnh khắc liền mạch** (cấm dồn 4–6 mốc thời gian vào 1 đoạn); cấm đặt nhiều biệt danh/tín vật trùng gốc hình ảnh trong cùng 1 Hồi. **Đồ vật, số dư tài nguyên, vết sẹo/thương tích cũ KHÔNG trực tiếp dùng trong cảnh thì CẤM nhắc lặp trong thân chương.** Giữ đoạn văn thoáng mắt 3–4 câu, đối thoại tự nhiên & sắc bén.
10. Cuối file có đúng khối `---` và `## Continuity Delta` đầy đủ 4 mục chuẩn.
11. Tự rà ngầm đủ 11 điểm Pha B trước khi kết thúc, sau đó gọi `finish` trả về JSON tóm tắt.
"""

    writer = agent(
        prompt=writer_standing,
        role=f"Writer · Chương {ch_num}",
        model="inherit",
    )
    w_res = await writer(writer_prompt, WRITER_SCHEMA)
    if not ch_abs_path.exists():
        raise RuntimeError(f"Writer kết thúc nhưng không thấy file chương tại {ch_abs_path}")
    log(f"Writer hoàn tất Chương {ch_num}: {w_res.get('chapter_title', ch_title)}")
    return writer, w_res


async def review_and_repair_chapter(
    paths: dict,
    writer,
    pack_fresh: str,
    ch_num: int,
    ch_rel_path: str,
    ch_abs_path: Path,
    ch_filename: str,
    fix_warnings: bool,
    max_fix_rounds: int,
    dp_cfg: dict,
) -> dict:
    """Phase 2 + 2B Unified: 0-token 14-gate audit + Parallel Dual Critics (100% inherit) -> 1 unified repair."""
    phase(f"Pha 2+2B · Kiểm định 14 cổng & Phản biện song song Chương {ch_num}")

    novel_title = str(paths["cfg"].get("novelTitle") or paths["proj_dir"].name)
    min_w, soft_max_w = get_length_bounds(paths["cfg"])
    preset = str(paths["cfg"].get("genrePreset", "dark-fantasy-quy-bi")).lower()

    # Step 1: 0-token 14-gate audit (1 single JSON call) + local lint
    audit_info = run_audit_once(paths, ch_filename, ch_abs_path, ch_num)
    forward_audit_due = audit_info["forward_audit_due"]
    log(
        f"Audit sơ bộ Ch.{ch_num}: exit={audit_info['exit_code']}, chữ={audit_info['words_h1']}, "
        f"lỗi={len(audit_info['errors'])}, cảnh báo={len(audit_info['warnings'])}, "
        f"local={len(audit_info['local_issues'])}"
    )

    # Step 2: Parallel Dual Critics — both Logic and Craft run on `inherit` (0 flash)
    chapter_text = ch_abs_path.read_text(encoding="utf-8")

    logic_prompt = f"""Bạn là Biên Tập Viên Phản Biện Logic & Canon (Adversarial Continuity Critic) cực kỳ khắt khe cho bộ 《{novel_title}》. Nhiệm vụ của bạn là BẮT LỖI thật sâu, KHÔNG khen xã giao, KHÔNG bỏ qua lỗ hổng nhỏ.

Bỏ qua lỗi từ hiện đại/dấu câu/độ dài (đã có Critic Văn Phong xử lý song song) — hãy dồn 100% tập trung vào **4 trục sát thủ về Logic & Canon**:
1. **Rò rỉ POV, Tri thức & Truy Nguồn Phát Ngôn (P0 — Zero Knowledge Leak & Source-Attribution):** Có nhân vật nào biết/nói/nghĩ về vật phẩm, vết tích, tên/họ, số năm, vị trí hay bí mật mà chính họ CHƯA từng thấy hoặc được báo trong canon không? Với mọi **lời khai, công văn, báo cáo, cảnh cắt song song**, kiểm chặt đúng nguồn tin của từng nhân vật (cấm nhồi nhầm thông tin của nhân vật B / thư khố vào lời khai nhân vật A, cấm cấp trên "tiên tri" dị vật chưa từng có trong công văn)!
2. **Hình học không gian, Đồng hồ Cắt cảnh & Vật lý thực tế (P0 — Zero Freeze-Time & Cut-Scene Clock):** Lối vào/ra, khoảng cách, hướng đông/tây/nam/bắc, vị trí dây thừng/cửa/đồ vật, thương tích, mốc giờ/ngày có mâu thuẫn với chương trước hoặc tự mâu thuẫn không? Khi cắt cảnh sang phe khác, kiểm rõ mốc thời gian (cùng đêm hay hồi cố hôm trước) để mọi báo cáo → lệnh phê chuẩn → dấu vết tuần tra khớp 100% chiều nhân quả (cấm lính mở rộng tuần tra trước khi sếp vừa ký duyệt), kiểm đúng đại từ ngôi kể cố định của từng nhân vật (`Main = hắn`, `Rival = anh`...), và cấm để địch "đứng hình chờ Main hành động"!
3. **Số học tồn kho, Đạn dược, Tiền tệ, Thuốc, Vật tư (P0 — No-Asspull):** Đối chiếu chặt Mục 2 & Mục 3 — có món đồ nào xuất hiện từ hư không hoặc cộng/trừ sai số dư không? *(Lưu ý kỷ luật *Off-Screen Maintenance* & *Đồ dùng mới nhắc*: chấp nhận hoàn toàn việc tái khắc, tái chế phôi, nạp đồ hay lọc thuốc định kỳ được nén gọn 1–3 câu VÀ việc KHÔNG nhắc lặp đồ vật, số dư hay vết thương cũ không dùng tới trong thân chương miễn số học cộng–trừ trong `## Continuity Delta` khớp 100% — CẤM ép Writer điểm danh tồn kho ra văn xuôi!)*
4. **Zero Idiot-Ball, Trigger Phe Phái Đa Phe (*No Paper-Tiger Setup*), Ngưỡng Tin Thế Giới Quan (*Anti-Truman-Show*) & Khớp `## Continuity Delta` (P0/P1):**
   - **Kiểm định Trigger Đa Phe (P0 nếu có `### 3B. Bảng Trigger Phe Phái Đang Mở`):** Đối chiếu từng mã `OPEN` trong Mục 3 với diễn biến thực tế. Có bẫy/chốt chặn nào **đã chạm điều kiện nổ** mà phe đó bị "tàng hình" hoặc bị khai gian là `CHƯA CHẠM TRIGGER` không? Main có né bẫy/thoát vây nhờ một lối thoát phụ chưa từng gieo (*convenient escape hatch*), may mắn ngẫu nhiên phi lý, hoặc thoát sạch không phải trả cái giá/ma sát nào dù đã chạm bẫy không?
   - Có nhân vật nào bị hạ trí bất hợp lý không?
   - **Ngưỡng tin thế giới quan & chống buff tiện tay:** Có chi tiết nào mang mùi *"thế giới tự dọn sẵn cơ duyên / vật liệu / đối thủ đúng cấp / đột phá tiện tay"* ngay lúc Main gặp khó (khiến thế giới có mùi game cày cấp thay vì vận hành độc lập), hoặc tự biến cảnh thường thành nhịp lặp `gặp khó → rèn/buff → vượt ải` một cách gượng ép không? *(Lưu ý: vẫn tôn trọng beat dàn khung đã khóa ở Mục 1; chỉ bắt lỗi khi thân chương xử lý sự trùng hợp/cơ duyên/đột phá thiếu cái giá, thiếu nhân quả từ các phe khác hoặc lộ mùi sắp đặt của tác giả!)*
   - Khối `## Continuity Delta` cuối chương có khớp 100% từng hành động, thương tích, số dư, mốc giờ trong thân chương không?

### Gói ngữ cảnh O(1) mới nhất (`--context-pack`)
{pack_fresh}

### Toàn văn Chương {ch_num} cần soi lỗ hổng (`{ch_abs_path}`)
{chapter_text}

CHỈ trả về `passed: true` khi thực sự sạch 0 lỗi P0 và 0 lỗi P1 đáng kể. Nếu phát hiện lỗi, liệt kê chi tiết kèm trích dẫn và cách vá cụ thể rồi gọi `finish`.
"""

    era_craft_axis = (
        "1. **Từ khoa học / công nghiệp hiện đại lạc thời đại (P1):** Bắt sạch mọi từ lạc tông "
        "bối cảnh cổ điển (`ô-xít`, `đối lưu`, `địa chất`, `tần số`, `bazan`, `bavia`, `ê-tô`, "
        "`đặc vụ`, `hóa học`, `vật lý`, `tâm lý`, `dữ liệu`, `kỹ thuật`, `phản ứng dây chuyền`...)."
        if preset not in MODERN_EXEMPT_PRESETS
        else (
            "1. **Nhất quán hệ từ vựng & Chống văn báo cáo kỹ thuật (P1):** Bắt các từ lạc tông/văn dịch "
            "VÀ bắt sạch các cụm sách giáo khoa kỹ thuật–giải phẫu nặng nề (`trở kháng`, `lõi ferit`, `điện dung`, "
            "`trục trống đảo pha`, `trường định pha`, `đốt sống ngực thứ ba/tư`...), lỗi nhồi `>= 3` thuật ngữ "
            "riêng của truyện trong cùng 1 câu khiến người đọc mệt mắt, và lỗi chẻ nhỏ thời gian kiểu bảng đo "
            "(`0,4s + 0,4s + 0,3s`)."
        )
    )

    craft_prompt = f"""Bạn là Biên Tập Viên Văn Phong & Nhất Quán Bề Mặt (Craft & Era Critic) cực kỳ khắt khe cho bộ 《{novel_title}》. Nhiệm vụ của bạn là BẮT LỖI chính xác, KHÔNG khen xã giao.

Bỏ qua phân tích logic đa tầng (đã có Critic Logic xử lý song song) — hãy dồn 100% tập trung vào **5 trục Văn Phong, Thời Đại, Độ Dễ Hiểu – Dễ Hình Dung & Nhịp Độ**:
{era_craft_axis}
2. **Thoại, Xưng hô & Ngoại hình bất biến (P1):**
   - Kiểm tra tuyệt đối KHÔNG có `(tháng ...)` bên trong lời thoại `“...”`.
   - Đối chiếu bảng xưng hô ở Mục 4 cho từng cặp nhân vật, đúng trái/phải vết sẹo/mắt/tay bất biến trong Sổ Cái Mục 3.
3. **Độ dài, One-Time Exposition, One-Time Craft (Chống Sổ Kế Toán), Anti-Stat-Block & Điểm dừng cứng (P1):**
   - Thân chương + H1 có vượt trần mềm {soft_max_w} chữ không (hiện tại ~{audit_info['words_h1']} chữ)?
   - Có định nghĩa lại khái niệm Loại 1 đã đánh dấu `✅` ở Bảng 5 (*One-Time Exposition*) không?
   - **Chống sổ kế toán chế đồ (*Craft Repetition / Inventory Bloat*):** Thân chương có đoạn nào kéo dài quá 3–4 câu tường thuật lặp lại thao tác chế vũ khí, tái khắc, lọc thuốc cũ hoặc kê hóa đơn linh kiện/ốc vít/giá lẻ không? Nếu có, BẮT LỖI P1 yêu cầu nén gọn 1–2 câu và giữ số học ở `## Continuity Delta`!
   - Có lặp mô tả ngoại hình tĩnh thừa thãi (*Anti-Stat-Block*) hay viết lấn sang beat chương sau (vượt ĐIỂM DỪNG CỨNG ở Mục 1) không?
4. **Chống điểm danh đồ thừa & Tường chữ khó đọc (P1 — Tảng Băng Trôi):**
   - Thân chương có nhắc lặp các món đồ, số dư tài nguyên (`còn phần tư lọ…`, `bảy viên…`), vết sẹo hoặc vết thương cũ KHÔNG trực tiếp tham gia vào hành động của cảnh đó không? Nếu có, BẮT LỖI P1 yêu cầu xóa khỏi thân văn (chỉ giữ ở `## Continuity Delta`).
5. **Cổng Dễ Hiểu – Dễ Nhớ – Dễ Hình Dung (*Mental-Movie Clarity Gate* · P1 — Đóng vai độc giả đọc/nghe lần đầu):**
   - **Nhảy cóc cơ chế:** Có đoạn pha thuốc, tẩy tạp, phá bẫy hay dùng kỹ năng lần đầu nào bị cắt quá cụt thành kiểu "bỏ đồ vào tự tan / gạt khóa tự mở" khiến người đọc không hình dung được cái gì tương tác với cái gì hoặc rủi ro nằm ở đâu không?
   - **Quá tải số học & thủ tục giấy tờ:** Có đoạn nào đọc chuỗi cộng–trừ kế toán quá 2 bước (vd liệt kê 4–6 con số tiền/lãi liên tiếp) hoặc nhồi `> 3` loại giấy tờ/con dấu rối mắt trong 1 cảnh không? Yêu cầu gom thành số tròn kết quả + tối đa 2–3 vật chứng cốt lõi (số học chi li giữ ở `Continuity Delta`).
   - **Mù bản đồ & dồn mốc thời gian:** Có cảnh di chuyển/rình rập nào rải `> 3` hướng địa lý đông–tây–nam–bắc làm mù hình khối không gian, hoặc có đoạn văn nào nhồi `>= 4` mốc thời gian (*đêm qua → sáng nay → chiều nay → tối nay*) trong cùng 1 đoạn không?
   - **Trùng gốc biệt danh/tín vật:** Có chỗ nào người đọc dễ lẫn giữa nhiều mặt nạ/thẻ/xu/chìa na ná nhau do thiếu 1 móc hình ảnh tách biệt rõ không?

### Gói ngữ cảnh O(1) mới nhất (`--context-pack`)
{pack_fresh}

### Toàn văn Chương {ch_num} cần rà soát (`{ch_abs_path}`)
{chapter_text}

CHỈ trả về `passed: true` khi thực sự sạch lỗi đáng kể ở 5 trục trên. Nếu phát hiện lỗi, liệt kê chi tiết kèm trích dẫn và cách vá cụ thể rồi gọi `finish`.
"""

    critic_jobs = [
        ("logic", f"Critic-Logic · Chương {ch_num}", "inherit", logic_prompt),
        ("craft", f"Critic-Craft · Chương {ch_num}", "inherit", craft_prompt),
    ]
    logic_res, craft_res = await parallel(
        critic_jobs,
        lambda job: agent(prompt=job[3], schema=CRITIC_SCHEMA, role=job[1], model=job[2]),
    )

    logic_issues = logic_res.get("issues") or []
    craft_issues = craft_res.get("issues") or []
    log(
        f"Phản biện song song Ch.{ch_num}: "
        f"Logic(inherit) passed={logic_res.get('passed')} ({len(logic_issues)} lỗi) · "
        f"Craft(inherit) passed={craft_res.get('passed')} ({len(craft_issues)} lỗi)"
    )

    # Step 3: Merge ALL findings (14-gate + Local + Logic + Craft) into ONE unified repair call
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
        unified_fix_prompt = f"""Báo cáo hợp nhất từ Kiểm định 14 cổng, Critic Logic và Critic Văn Phong cho `{ch_abs_path}`:

{merged_findings}

Hãy dùng `edit_file` xử lý dứt điểm TOÀN BỘ các mục trên trong **1 lượt sửa gọn sạch**:
- Vá sạch 100% lỗi Logic/POV/Tồn kho/Hình học và cập nhật khớp khối `## Continuity Delta` nếu có thay đổi tình tiết, số dư hoặc thương tích.
- Sửa sạch lỗi 14 cổng, từ lạc thời đại, thoại/xưng hô, lặp exposition.
- Khóa tổng độ dài thân chương + H1 gọn trong khoảng **{min_w}–{soft_max_w - 20} chữ** (không vượt {soft_max_w} chữ), không làm gãy nhịp hay phát sinh lỗi audit mới.
Sửa xong gọi `finish`.
"""
        await writer(unified_fix_prompt, WRITER_SCHEMA)

    # Step 3.5: PA1 Dialogue Polish (Claude Opus span-locked `“...”` + Gemini High Diff-Guard)
    dp_res = await run_pa1_dialogue_polish(paths, ch_abs_path, ch_num, dp_cfg)
    dp_changed = dp_res.get("status") == "completed" and int(dp_res.get("applied", 0)) > 0
    if dp_res.get("status") == "completed":
        log(
            f"PA1 Chuốt Thoại Ch.{ch_num} ({dp_res.get('opusBackend')} + {dp_res.get('guardBackend')}): "
            f"{dp_res.get('applied', 0)}/{dp_res.get('totalDialogues', 0)} thoại "
            f"(Opus={dp_res.get('keptClaude', 0)}, Lai={dp_res.get('merged', 0)}, Gốc={dp_res.get('keptOld', 0)})"
        )
    elif dp_res.get("status") == "fallback_skipped":
        log(f"PA1 Chuốt Thoại Ch.{ch_num} bỏ qua an toàn: {dp_res.get('error')}")

    if combined_sections or dp_changed:
        # Step 4: 0-token post-repair 14-gate verification (with bounded targeted fallback)
        audit_passed = False
        for re_attempt in range(max_fix_rounds + 1):
            audit_info = run_audit_once(paths, ch_filename, ch_abs_path, ch_num)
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
        "dialogue_polish": {k: v for k, v in dp_res.items() if k not in ("changes", "rejectedDetails")},
    }


async def run_pa1_dialogue_polish(paths: dict, ch_abs_path: Path, ch_num: int, dp_cfg: dict) -> dict:
    """PA1: Khóa span `“...”` cho Claude Opus chuốt riêng thoại + Gemini High Diff-Guard (0% trộn giọng kể)."""
    if dp_cfg.get("skip"):
        return {"status": "skipped", "reason": "skip_dialogue_polish"}
    script_path: Path = paths["dialogue_polish_script"]
    if not script_path.is_file():
        return {"status": "skipped", "reason": "module_not_found"}
    spec = importlib.util.spec_from_file_location("polish_dialogue_hybrid_kit", str(script_path))
    dp_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dp_mod)

    chain = dp_cfg["backend_chain"]
    cl_model = dp_cfg["claude_model"]
    cl_effort = dp_cfg["claude_effort"]
    opus_ag = dp_cfg["opus_ag_model"]
    guard_model = dp_cfg["guard_model"]
    timeout_s = dp_cfg["timeout_s"]
    skip_guard = dp_cfg["skip_guard"]

    async def _opus_runner(prompt_text: str) -> tuple[str, str]:
        errs: list[str] = []
        for be in chain:
            try:
                if be in ("claude", "claude-code", "claude_code"):
                    out = await asyncio.to_thread(
                        dp_mod._call_claude_cli_sync,
                        prompt_text,
                        model=cl_model,
                        effort=cl_effort,
                        timeout_s=timeout_s,
                    )
                    return out, f"claude:{cl_model}({cl_effort})"
                if be in ("antigravity", "agy", "native"):
                    out = str(await agent(
                        prompt_text,
                        schema={"type": "string"},
                        role=f"Opus Dialogue Polish Ch.{ch_num} ({opus_ag})",
                        model=opus_ag,
                    ))
                    return out, f"antigravity:{opus_ag}"
            except Exception as exc:
                errs.append(f"{be}: {str(exc)[:140]}")
        raise RuntimeError("; ".join(errs) or "Không có backend Opus hợp lệ.")

    async def _guard_runner(prompt_text: str) -> tuple[str, str]:
        out = str(await agent(
            prompt_text,
            schema={"type": "string"},
            role=f"Dialogue Diff-Guard Ch.{ch_num} ({guard_model})",
            model=guard_model,
        ))
        return out, f"antigravity:{guard_model}"

    try:
        return await dp_mod.polish_chapter_dialogue_async(
            chapter_path=ch_abs_path,
            proj_dir=paths["proj_dir"],
            dry_run=False,
            skip_guard=skip_guard,
            opus_runner=_opus_runner,
            guard_runner=None if skip_guard else _guard_runner,
        )
    except Exception as exc:
        return {"status": "fallback_skipped", "error": str(exc)[:220]}


async def sync_chapter_phase3(
    paths: dict,
    ch_num: int,
    ch_title: str,
    ch_rel_path: str,
    ch_abs_path: Path,
    ch_filename: str,
    pack_fresh: str,
    forward_audit_due: bool,
    summary: str,
    skip_build: bool,
) -> dict:
    """Phase 3: Clerk (inherit) updates Sổ Cái + 0-token sync-novel-chapter.py."""
    chapter_text = ch_abs_path.read_text(encoding="utf-8")
    delta_block = extract_delta_block(chapter_text)
    pack_sec3 = extract_h2_section(pack_fresh, 3)
    pack_sec7 = extract_h2_section(pack_fresh, 7)

    clerk_prompt = f"""Cập nhật Sổ Cái Nhất Quán và tạo metadata đồng bộ cho **Chương {ch_num}: {ch_title}** (`{ch_rel_path}`).

### Đường dẫn Sổ Cái cần cập nhật
`{paths["ledger"]}`

### Continuity Delta của Chương {ch_num} (nguồn sự thật duy nhất vừa viết)
{delta_block}

### Ảnh chụp Sổ Cái trước chương này
{pack_sec3}

### Trạng thái Dashboard trước chương này (Mục 7 của gói)
{pack_sec7}

### Nhiệm vụ
1. Đọc đúng các vùng cần sửa trong `{paths["ledger"]}` và dùng `edit_file` cập nhật chính xác:
   - Tiêu đề & trạng thái nhân vật liên quan ở Bảng 1;
   - Bảng Sổ Tồn Kho (số đạn, vũ khí, vật tư, tiền, thuốc, chiến lợi phẩm mới — khớp 100% Continuity Delta);
   - Bảng Sổ Giao Kèo & Đồng Hồ Đang Mở;
   - **Bảng Trigger Phe Phái Đang Mở (`### 3B`)** nếu tồn tại trong Sổ Cái: thêm mã mới (`TR-xx`, trạng thái `OPEN`) khi chương vừa dựng bẫy/chốt chặn mới của phe ngoài POV; đổi sang `CLOSED` hoặc xóa gọn mã đã nổ xong/hủy (giữ bảng `<= 5` dòng);
   - Nối thêm đúng 1 gạch đầu dòng `- **Ch. {ch_num} (...):** ...` vào cuối mục Dòng Thời Gian Hồi hiện tại;
   - Cập nhật mục 1 & 2 của Bảng 6 Watchlist (và Bảng 4 Phục Bút nếu có phục bút đổi trạng thái).
   - Giữ tổng số dòng Sổ Cái `< 260` dòng.
2. KHÔNG sửa `tien-do.json` hay `dan-khung-*.md` (script Python phía sau sẽ tự làm 0-token).
3. Gọi `finish` trả về JSON gồm:
   - `giaiDoan`: viết lại từ Mục 7 theo đúng văn phong, cập nhật khoảng chương tới `Ch. {ch_num}` và tóm tắt sự kiện mới (giữ cụm `Tổng {ch_num} chương · 0 chữ` để script tự đếm lại chính xác);
   - `mocNienBieu`: phần mô tả mốc ngày/giờ + sự kiện Chương {ch_num} (không cần lặp tiền tố kỷ nguyên vì script tự giữ);
   - `logSummary`: 1–2 câu gọn bằng tiếng Việt tóm tắt chương vừa hoàn thành;
   - `ledger_updated`: `true`.
"""

    clerk_res = await agent(
        prompt=clerk_prompt,
        schema=CLERK_SCHEMA,
        role=f"Clerk · Chương {ch_num}",
        model="inherit",
    )

    meta_payload = {
        "giaiDoan": clerk_res["giaiDoan"],
        "mocNienBieu": clerk_res["mocNienBieu"],
        "logSummary": clerk_res["logSummary"],
    }
    for opt_k in ("canhGioiMain", "danhTinhDangDung"):
        val = (clerk_res.get(opt_k) or "").strip()
        if val:
            meta_payload[opt_k] = val

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=f"-c{ch_num}.json", encoding="utf-8", delete=False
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
        "file": str(ch_abs_path),
        "words": prog.get("words"),
        "totalChapters": prog.get("totalChapters"),
        "totalWords": prog.get("totalWords"),
        "forwardAuditDue": forward_audit_due,
        "outlineAudit": outline_audit_msg,
        "summary": summary,
    }


# ======================================================================
# Entry point (Zero-Quality-Loss Pipelined Batch Engine)
# ======================================================================
project_arg = str(args.get("project", ""))
count = max(1, int(args.get("count", 1)))
next_chapter_arg = args.get("next_chapter", None)
if next_chapter_arg is not None:
    next_chapter_arg = int(next_chapter_arg)
extra_notes_arg = str(args.get("extra_notes", ""))
fix_warnings_arg = bool(args.get("fix_warnings", True))
max_fix_rounds_arg = max(0, int(args.get("max_fix_rounds", 2)))
pipeline_enabled = bool(args.get("pipeline", True))
_no_cli = bool(args.get("no_cli", False))
_raw_dlg_be = args.get("dialogue_backend")
if isinstance(_raw_dlg_be, (list, tuple)) and _raw_dlg_be:
    _dlg_chain = [str(x).strip().lower() for x in _raw_dlg_be if str(x).strip()]
elif isinstance(_raw_dlg_be, str) and _raw_dlg_be.strip():
    _dlg_chain = [x.strip().lower() for x in _raw_dlg_be.replace(",", " ").split() if x.strip()]
else:
    _dlg_chain = ["antigravity"] if _no_cli else ["claude", "antigravity"]
if _no_cli:
    _dlg_chain = [b for b in _dlg_chain if b != "claude"] or ["antigravity"]
dp_cfg = {
    "skip": bool(args.get("skip_dialogue_polish", False)),
    "skip_guard": bool(args.get("skip_dialogue_guard", False)),
    "backend_chain": _dlg_chain,
    "claude_model": str(args.get("dialogue_claude_model") or "opus").strip(),
    "claude_effort": str(args.get("dialogue_claude_effort") or "high").strip(),
    "opus_ag_model": str(args.get("dialogue_opus_ag_model") or "Claude Opus 5.5 (High)").strip(),
    "guard_model": str(args.get("dialogue_guard_model") or "Gemini Neon (High)").strip(),
    "timeout_s": max(60, int(args.get("dialogue_timeout_seconds", 420))),
}

paths = resolve_paths(project_arg)
hot_card_text = paths["hot_card"].read_text(encoding="utf-8")

results: list[dict] = []
batch_state = {"needs_fallback_refresh": False}

try:
    # ------------------------------------------------------------------
    # Bootstrap first chapter (Pha 0 + Pha 1)
    # ------------------------------------------------------------------
    phase("Pha 0 · Nạp gói ngữ cảnh O(1)")
    cur_override = next_chapter_arg
    cur_pack = fetch_context_pack(paths, cur_override)
    cur_num, cur_title, cur_rel = parse_target_from_pack(cur_pack)
    cur_abs = (paths["proj_dir"] / cur_rel).resolve()
    cur_fname = cur_abs.name
    log(f"Mục tiêu đầu tiên: Chương {cur_num}: {cur_title} → {cur_rel}")

    phase(f"Pha 1 · Viết Chương {cur_num}: {cur_title}")
    cur_writer, cur_w_res = await write_chapter_phase1(
        paths=paths,
        hot_card_text=hot_card_text,
        pack_out=cur_pack,
        ch_num=cur_num,
        ch_title=cur_title,
        ch_abs_path=cur_abs,
        extra_notes=extra_notes_arg,
        pipelined_prev_ch=None,
    )

    for idx in range(count):
        is_last = idx == (count - 1)

        # Pha 2 + 2B Unified Review & Single Repair (always on 100% fresh Sổ Cái)
        rev = await review_and_repair_chapter(
            paths=paths,
            writer=cur_writer,
            pack_fresh=cur_pack,
            ch_num=cur_num,
            ch_rel_path=cur_rel,
            ch_abs_path=cur_abs,
            ch_filename=cur_fname,
            fix_warnings=fix_warnings_arg,
            max_fix_rounds=max_fix_rounds_arg,
            dp_cfg=dp_cfg,
        )

        if is_last:
            # Final chapter: run full Phase 3 (Sync + optional Dashboard + --sync-check)
            phase(f"Pha 3 · Clerk & Đồng bộ chốt Chương {cur_num}")
            res = await sync_chapter_phase3(
                paths=paths,
                ch_num=cur_num,
                ch_title=cur_title,
                ch_rel_path=cur_rel,
                ch_abs_path=cur_abs,
                ch_filename=cur_fname,
                pack_fresh=cur_pack,
                forward_audit_due=rev["forward_audit_due"],
                summary=cur_w_res.get("summary", ""),
                skip_build=False,
            )
            results.append(res)
            batch_state["needs_fallback_refresh"] = False
            break

        next_override = (next_chapter_arg + idx + 1) if next_chapter_arg is not None else (cur_num + 1)

        if pipeline_enabled:
            # ----------------------------------------------------------
            # ZERO-LOSS PIPELINE OVERLAP:
            #   Branch A: Phase 3 (Clerk + Sync --skip-build) of Ch. N
            #   Branch B: Phase 1 (Writer inherit) of Ch. N+1
            # ----------------------------------------------------------
            # Build Ch. N+1 pre-pack synchronously BEFORE Clerk edits Sổ Cái or Writer creates Ch. N+1
            next_pack_pre = fetch_context_pack(paths, next_override)
            next_num, next_title, next_rel = parse_target_from_pack(next_pack_pre)
            next_abs = (paths["proj_dir"] / next_rel).resolve()
            next_fname = next_abs.name

            phase(f"Pha Gối Đầu · Đồng bộ Ch.{cur_num} || Viết Ch.{next_num}: {next_title}")
            log(f"Gối đầu song song: Clerk+Sync Ch.{cur_num} || Writer Ch.{next_num} → {next_rel}")

            async def _run_prev_sync(
                _num=cur_num,
                _title=cur_title,
                _rel=cur_rel,
                _abs=cur_abs,
                _fname=cur_fname,
                _pack=cur_pack,
                _fwd=rev["forward_audit_due"],
                _sum=cur_w_res.get("summary", ""),
            ):
                sync_res = await sync_chapter_phase3(
                    paths=paths,
                    ch_num=_num,
                    ch_title=_title,
                    ch_rel_path=_rel,
                    ch_abs_path=_abs,
                    ch_filename=_fname,
                    pack_fresh=_pack,
                    forward_audit_due=_fwd,
                    summary=_sum,
                    skip_build=True,
                )
                batch_state["needs_fallback_refresh"] = True
                return sync_res

            async def _run_next_write(
                _pack=next_pack_pre,
                _num=next_num,
                _title=next_title,
                _abs=next_abs,
                _prev=cur_num,
            ):
                return await write_chapter_phase1(
                    paths=paths,
                    hot_card_text=hot_card_text,
                    pack_out=_pack,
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

            # Splice FRESH post-Ch.N Mục 3 (Sổ Cái) & Mục 7 (Dashboard) into next_pack_pre
            # while preserving Mục 2 (true Ch.N 320-word tail + Delta) for Critic & Clerk of Ch.N+1!
            fresh_snapshot = fetch_context_pack(paths, next_num)
            cur_pack = splice_fresh_ledger_and_meta(next_pack_pre, fresh_snapshot)
            cur_num, cur_title, cur_rel, cur_abs, cur_fname = (
                next_num,
                next_title,
                next_rel,
                next_abs,
                next_fname,
            )
            cur_writer, cur_w_res = next_writer, next_w_res
        else:
            # Strict sequential mode (pipeline=False)
            phase(f"Pha 3 · Clerk & Đồng bộ Chương {cur_num}")
            prev_res = await sync_chapter_phase3(
                paths=paths,
                ch_num=cur_num,
                ch_title=cur_title,
                ch_rel_path=cur_rel,
                ch_abs_path=cur_abs,
                ch_filename=cur_fname,
                pack_fresh=cur_pack,
                forward_audit_due=rev["forward_audit_due"],
                summary=cur_w_res.get("summary", ""),
                skip_build=True,
            )
            batch_state["needs_fallback_refresh"] = True
            results.append(prev_res)

            phase(f"Pha 0 · Nạp gói ngữ cảnh O(1) Chương {next_override}")
            cur_pack = fetch_context_pack(paths, next_override)
            cur_num, cur_title, cur_rel = parse_target_from_pack(cur_pack)
            cur_abs = (paths["proj_dir"] / cur_rel).resolve()
            cur_fname = cur_abs.name

            phase(f"Pha 1 · Viết Chương {cur_num}: {cur_title}")
            cur_writer, cur_w_res = await write_chapter_phase1(
                paths=paths,
                hot_card_text=hot_card_text,
                pack_out=cur_pack,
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
