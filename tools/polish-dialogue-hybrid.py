#!/usr/bin/env python3
r"""Hybrid Dialogue Polish Engine (PA1: Claude Opus chuốt thoại `“...”` + Gemini High Diff-Guard).

Kiến trúc Span-Locked 0% trộn giọng văn kể (chạy được cả dạng thư viện import từ
`write_chapter_workflow.py` / `rewrite_chapter_workflow.py` lẫn CLI độc lập cho
`runbook-v33-claude-code.md` và chạy batch hàng loạt):

  1) [Python · 0 token] Quét đúng các lời thoại thực sự nằm trong ngoặc kép cong `“...”`
     trên phần thân chương (bỏ qua dòng tiêu đề `# ...` và toàn bộ khối `## Continuity Delta`),
     đánh số `D01..Dnn` kèm ngữ cảnh hẹp trước/sau và tự lọc Thẻ Giọng Nhân Vật từ
     `ho-so-nhan-vat.md` + khóa xưng hô Mục 5 `story-bible.md`.
  2) [Claude Opus · mặc định `claude -p --model opus --effort high` trong thư mục tạm trống,
     khóa 100% tool] Chỉ trả về JSON `{"edits":[{"id":"D01","new":"..."}]}` cho các câu thoại
     thực sự cần chuốt tự nhiên hơn. Python Guard 0-token lọc sạch lỗi TTS / từ cấm / lore leak.
  3) [Gemini High Diff-Guard · ~2–3K token] Chỉ đọc bảng diff `old → claude` (KHÔNG đọc full
     chương hay Sổ Cái), bị cấm chấm "hay/dở" — chỉ được `KEEP_OLD` hoặc `MERGE` khi phát hiện
     1 trong 3 lỗi cứng: (a) mất chi tiết giác quan/số liệu/tên riêng/manh mối, (b) lệch tuổi/
     độ lạnh/tính cách nhân vật, (c) sai xưng hô/nghĩa gốc/lộ POV. Ngoài 3 lỗi này mặc định
     `KEEP_CLAUDE`.
  4) [Python · 0 token] Thay ngược theo span `(start, end)` từ cuối lên đầu → bảo đảm vật lý
     100% văn kể (narration), xuống dòng (CRLF/LF) và `## Continuity Delta` không dịch chuyển
     1 byte nào.

Ví dụ chạy CLI (từ gốc repo `novel-writing-kit`):
  # Chạy thử 1 chương (dry-run, chỉ xem diff, KHÔNG sửa file)
  py -3 "tools/polish-dialogue-hybrid.py" --chapter "chuong/q1-c01.md" --dry-run

  # Chạy thẳng vào file bản V3 (dùng trong runbook V3.3)
  py -3 "tools/polish-dialogue-hybrid.py" --project "novels/01-ten-bo" --chapter "chuong/_thu-nghiem/test-q1-c14-v3.md" --report-json "thoai-c14.json"

  # Chạy hàng loạt dải chương
  py -3 "tools/polish-dialogue-hybrid.py" --chapters "1-5" --dry-run
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

SCRIPT_DIR = Path(__file__).resolve().parent
PARENT_DIR = SCRIPT_DIR.parent
REPO_ROOT = PARENT_DIR
AUDIT_PY = SCRIPT_DIR / "audit-novel-chapter.py"

# Hỗ trợ tự dò thư mục bộ truyện trong `novels/`
NOVELS_ROOT = PARENT_DIR / "novels"

DEFAULT_CLAUDE_MODEL = "opus"
DEFAULT_CLAUDE_EFFORT = "high"
DEFAULT_GEMINI_CLI_MODEL = "gemini-4-neon-high"
DEFAULT_GEMINI_AG_MODEL = "Gemini Neon (High)"
DEFAULT_OPUS_AG_MODEL = "Claude Opus 5.5 (High)"
MAX_PROMPT_CHARS_OPUS = 26000
MAX_PROMPT_CHARS_AGY = 24000

_GENRE_LABELS: dict[str, str] = {
    "dark-fantasy-quy-bi": "Dark Fantasy Gothic – Hơi nước – Kinh dị ẩn (tông trầm, lạnh, thực dụng; không dùng từ lóng hiện đại/mạng xã hội)",
    "co-dai-tien-hiep": "Cổ đại / Tiên hiệp / Kiếm hiệp (khẩu khí cổ phong tự nhiên, tránh văn convert máy và từ hiện đại)",
    "trinh-tham-kinh-di": "Trinh thám / Kinh dị (tông căng, gọn, đời thực, giàu subtext)",
    "do-thi-viet-nam": "Đô thị Việt Nam hiện đại (khẩu ngữ đời thường tự nhiên đúng độ tuổi/nghề nghiệp)",
    "sci-fi": "Khoa học viễn tưởng (gọn, sắc, kỹ thuật vừa đủ không thuyết minh)",
    "chung": "Tiểu thuyết nguyên sang tiếng Việt (giữ đúng màu bối cảnh và tông cảm xúc bản gốc)",
}

_DIALOGUE_SPAN_RE = re.compile(r"“([^“”\r\n]+)”")
_SPEECH_END_RE = re.compile(r"[.?!…]$")
_FORBIDDEN_TTS_IN_DIALOGUE_RE = re.compile(r"[—*/“”'\r\n]|(?:\.\.\.)")


@dataclass
class DialogueSpan:
    id: str
    start: int  # offset nội dung sau dấu “
    end: int    # offset nội dung trước dấu ”
    old: str
    before: str
    after: str
    line_no: int


def _strip_accents(s: str) -> str:
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn").replace("đ", "d").replace("Đ", "D")


def _load_audit_mod():
    if not AUDIT_PY.is_file():
        return None
    spec = importlib.util.spec_from_file_location("audit_mod_polish_hybrid", str(AUDIT_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def resolve_project(proj_arg: str = "") -> Path:
    """Tự xác định thư mục bộ truyện trong `novels/` hoặc đường dẫn chỉ định."""
    candidates_roots = [p for p in (NOVELS_ROOT,) if p.is_dir()]
    if proj_arg.strip():
        cand = Path(proj_arg)
        if cand.is_absolute() and cand.is_dir():
            return cand.resolve()
        for base in (Path.cwd(), REPO_ROOT, PARENT_DIR, *candidates_roots):
            p = base / proj_arg
            if p.is_dir():
                return p.resolve()
        needle = _strip_accents(proj_arg).lower().strip()
        for root in candidates_roots:
            matches = [
                p.resolve()
                for p in sorted(root.iterdir())
                if p.is_dir() and not p.name.startswith("00") and needle in _strip_accents(p.name).lower()
            ]
            if len(matches) == 1:
                return matches[0]
        raise FileNotFoundError(f"Không tìm thấy thư mục dự án truyện '{proj_arg}'.")

    # Mặc định: ưu tiên bộ duy nhất, hoặc bộ đầu tiên có `novel-audit.config.json`
    for root in candidates_roots:
        found = [
            p.resolve()
            for p in sorted(root.iterdir())
            if p.is_dir()
            and not p.name.startswith(("00", "."))
            and ((p / "novel-audit.config.json").exists() or (p / "chuong").is_dir())
        ]
        if len(found) == 1:
            return found[0]
        if found:
            return found[0]
    raise FileNotFoundError("Không tìm thấy thư mục bộ truyện mặc định; hãy truyền `--project <path>`.")


def split_body_delta(raw: str) -> tuple[str, str]:
    m = re.search(r"(?m)^---\s*\r?\n+(?=##\s*Continuity\s+Delta)", raw)
    if not m:
        return raw.rstrip(), ""
    return raw[: m.start()].rstrip(), raw[m.start() :].strip()


def _detect_newline(raw_bytes: bytes) -> str:
    return "\r\n" if b"\r\n" in raw_bytes else "\n"


def _strip_code_fences(text: str) -> str:
    s = text.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\r?\n(.*?)\r?\n```\s*$", s, flags=re.S)
    return m.group(1).strip() if m else s


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = _strip_code_fences(raw_text)
    s_idx = cleaned.find("{")
    e_idx = cleaned.rfind("}")
    if s_idx == -1 or e_idx == -1 or e_idx <= s_idx:
        raise ValueError(f"Không tìm thấy khối JSON hợp lệ trong đầu ra: {cleaned[:240]!r}")
    return json.loads(cleaned[s_idx : e_idx + 1])


def extract_dialogue_spans(body: str) -> list[DialogueSpan]:
    """Trích đúng các câu thoại thực sự trong `“...”` (bỏ dòng tiêu đề `#` và trích dẫn cụm ngắn giữa câu kể)."""
    spans: list[DialogueSpan] = []
    # Bỏ qua dòng tiêu đề đầu tiên `# ...`
    first_nl = body.find("\n")
    scan_start = (first_nl + 1) if body.lstrip().startswith("# ") and first_nl != -1 else 0

    idx = 0
    for m in _DIALOGUE_SPAN_RE.finditer(body, pos=scan_start):
        inner = m.group(1).strip()
        if not inner:
            continue
        inner_start = m.start(1)
        inner_end = m.end(1)

        # Lấy dòng chứa span để phân biệt thoại thật với cụm trích dẫn thuật ngữ ngắn giữa câu kể
        ln_start = body.rfind("\n", 0, m.start()) + 1
        ln_end = body.find("\n", m.end())
        if ln_end == -1:
            ln_end = len(body)
        line_text = body[ln_start:ln_end].strip()
        prefix_in_line = body[ln_start : m.start()].rstrip()

        words = inner.split()
        is_standalone_line = line_text == m.group(0)
        has_speech_end = bool(_SPEECH_END_RE.search(inner))
        follows_colon_or_start = (not prefix_in_line) or prefix_in_line.endswith((":", ".", "?", "!", "…", "”"))

        # Giữ nếu là lời thoại thực sự; bỏ qua các cụm ngắn không dấu kết câu nằm giữa câu kể
        # (vd: tấm bảng ghi “Kho Phụ Số Bốn”, thứ gọi là “thuốc trấn tâm”)
        if not (is_standalone_line or (has_speech_end and (len(words) >= 2 or follows_colon_or_start))):
            continue

        # Trích ngữ cảnh hẹp trước & sau (~160 ký tự trước, ~120 ký tự sau)
        raw_before = body[max(scan_start, m.start() - 180) : m.start()]
        # Giữ tối đa 2 dòng gần nhất phía trước
        b_lines = [ln.strip() for ln in raw_before.splitlines() if ln.strip()]
        before_ctx = " / ".join(b_lines[-2:])[-170:]

        raw_after = body[m.end() : min(len(body), m.end() + 140)]
        a_lines = [ln.strip() for ln in raw_after.splitlines() if ln.strip()]
        after_ctx = " / ".join(a_lines[:2])[:130]

        line_no = body.count("\n", 0, m.start()) + 1
        idx += 1
        spans.append(
            DialogueSpan(
                id=f"D{idx:02d}",
                start=inner_start,
                end=inner_end,
                old=m.group(1),
                before=before_ctx,
                after=after_ctx,
                line_no=line_no,
            )
        )
    return spans


def extract_voice_profiles(proj_dir: Path, chapter_body: str, max_chars: int = 10) -> str:
    """Trích 0-token thẻ giọng siêu gọn (<= 220 ký tự/nhân vật) cho đúng các nhân vật xuất hiện trong chương."""
    out_lines: list[str] = []
    seen_names: set[str] = set()

    # 1) Từ `ho-so-nhan-vat.md`
    profile_path = proj_dir / "ho-so-nhan-vat.md"
    if profile_path.is_file():
        text = profile_path.read_text(encoding="utf-8")
        sections = re.split(r"(?m)^###\s+", text)[1:]
        scored: list[tuple[int, str, str]] = []
        for sec in sections:
            lines = sec.splitlines()
            if not lines:
                continue
            head = re.sub(r"^\d+\.\s*", "", lines[0]).strip()
            name_clean = re.sub(r"[*`]", "", head).split("(")[0].strip()
            if not name_clean or len(name_clean) < 2:
                continue
            toks = [t for t in re.split(r"[\s/·()“”\"']+", name_clean) if len(t) >= 3]
            if not toks:
                continue
            hits = sum(len(re.findall(rf"(?i)\b{re.escape(t)}\b", chapter_body)) for t in toks)
            if hits == 0:
                continue

            voice_line = ""
            trait_line = ""
            for ln in lines[1:]:
                s = ln.strip()
                if re.match(r"^-\s+\*\*Giọng thoại", s, flags=re.I):
                    voice_line = re.sub(r"^-\s+\*\*[^*]+\*\*\s*", "", s).strip()
                elif re.match(r"^-\s+\*\*Tính cách", s, flags=re.I):
                    trait_line = re.sub(r"^-\s+\*\*[^*]+\*\*\s*", "", s).strip()
            if not voice_line and not trait_line:
                continue
            # Rút gọn 1 câu đầu tính cách + phần giọng thoại để giữ đầu model nhẹ
            trait_short = re.split(r"(?<=[.!?])\s+", trait_line)[0][:110] if trait_line else ""
            voice_short = voice_line[:180] if voice_line else ""
            parts = [p for p in (voice_short, f"Tính cách: {trait_short}" if trait_short else "") if p]
            scored.append((hits, name_clean, f"- **{name_clean}**: " + " | ".join(parts)))

        scored.sort(key=lambda x: x[0], reverse=True)
        for _, nm, line in scored[:max_chars]:
            out_lines.append(line)
            seen_names.add(nm.lower())

    # 2) Bổ sung bảng khóa đại từ/xưng hô từ `story-bible.md` (Mục 5)
    sb_path = proj_dir / "story-bible.md"
    lock_rows: list[str] = []
    if sb_path.is_file():
        in_sec = False
        for ln in sb_path.read_text(encoding="utf-8").splitlines():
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
            if any(re.search(rf"(?i)\b{re.escape(t)}\b", chapter_body) for t in toks):
                lock_rows.append(ln)

    blocks: list[str] = []
    if out_lines:
        blocks.append("THẺ GIỌNG NHÂN VẬT XUẤT HIỆN TRONG CHƯƠNG:\n" + "\n".join(out_lines))
    if lock_rows:
        blocks.append(
            "BẢNG KHÓA XƯNG HÔ & ĐẠI TỪ:\n"
            "| Nhân vật | Vai trò / Đặc điểm | Khóa xưng hô & đại từ |\n"
            "| :--- | :--- | :--- |\n"
            + "\n".join(lock_rows[:12])
        )
    return "\n\n".join(blocks)


def _load_project_meta(proj_dir: Path, chapter_path: Path) -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    cfg_path = proj_dir / "novel-audit.config.json"
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    vol = 1
    audit_mod = _load_audit_mod()
    if audit_mod and cfg:
        try:
            vol = int(audit_mod.detect_volume(chapter_path.name, cfg))
        except Exception:
            vol = 1
    else:
        m_vol = re.search(r"q(\d+)-", chapter_path.name, flags=re.I)
        if m_vol:
            vol = int(m_vol.group(1))

    lore_raw = cfg.get("loreLeaksByVolume", {}).get(str(vol), [])
    lore_terms = [(x["term"] if isinstance(x, dict) else str(x)) for x in lore_raw if x]
    banned_raw = cfg.get("globalBannedTerms", [])
    banned_terms = [(x["term"] if isinstance(x, dict) else str(x)) for x in banned_raw if x]
    genre_preset = str(cfg.get("genrePreset") or "chung").strip()
    return {
        "cfg": cfg,
        "novelTitle": str(cfg.get("novelTitle") or proj_dir.name),
        "genrePreset": genre_preset,
        "genreLabel": _GENRE_LABELS.get(genre_preset, _GENRE_LABELS["chung"]),
        "volume": vol,
        "loreTerms": lore_terms[:35],
        "bannedTerms": banned_terms[:25],
        "forbidModernSlang": genre_preset not in {"do-thi-viet-nam", "sci-fi"},
    }


def _chunk_spans_for_prompt(
    spans: list[DialogueSpan],
    header_len: int,
    max_chars: int,
    format_item: Callable[[DialogueSpan], str],
) -> list[list[DialogueSpan]]:
    batches: list[list[DialogueSpan]] = []
    cur: list[DialogueSpan] = []
    cur_len = header_len
    for sp in spans:
        item_s = format_item(sp)
        if cur and (cur_len + len(item_s) > max_chars):
            batches.append(cur)
            cur = [sp]
            cur_len = header_len + len(item_s)
        else:
            cur.append(sp)
            cur_len += len(item_s)
    if cur:
        batches.append(cur)
    return batches


def build_opus_dialogue_prompt(
    spans: list[DialogueSpan],
    meta: dict[str, Any],
    voice_block: str,
) -> str:
    modern_rule = (
        "cấm dùng từ lóng hiện đại/mạng xã hội và từ xưng hô làng quê lệch tông; cấm tự đổi sang `tôi – ngươi`."
        if meta.get("forbidModernSlang", True)
        else "giữ đúng ngôn ngữ đời sống phù hợp độ tuổi, tầng lớp và bối cảnh."
    )
    banned_all = list(dict.fromkeys([*(meta.get("loreTerms") or []), *(meta.get("bannedTerms") or [])]))
    banned_line = (
        f"\n- **Tuyệt đối không tự thêm các từ bị khóa ở Quyển {meta['volume']}:** "
        + ", ".join(f"`{t}`" for t in banned_all[:35])
        if banned_all
        else ""
    )

    lines_blk = []
    for sp in spans:
        lines_blk.append(
            f"[{sp.id}]\n"
            f"  Trước: {sp.before or '(đầu đoạn)'}\n"
            f"  Thoại: “{sp.old}”\n"
            f"  Sau  : {sp.after or '(hết đoạn)'}"
        )

    return f"""Bạn đóng vai Biên tập viên đối thoại tiếng Việt cho bộ 《{meta['novelTitle']}》.
Bối cảnh & tông truyện: {meta['genreLabel']}.

NHIỆM VỤ DUY NHẤT:
- Đọc các câu thoại [D01..Dnn] bên dưới (kèm 1–2 dòng ngữ cảnh trước/sau để nắm đúng người nói và nhịp cảnh).
- Chuốt lại những câu thoại nghe còn cứng, mang mùi văn dịch, nặng giới từ hoặc thuyết minh hộ độc giả sang khẩu ngữ tiếng Việt tự nhiên, sống động, có nhịp thở đời thực.
- Giữa người thân/người quen sống chung: lược bớt tên gọi đầy đủ hoặc quy trình giải thích thừa (vd đã biết đang nói chuyện thuốc gì thì gọi gọn "thuốc", không nhắc lại nguyên cụm danh từ dài).
- Ưu tiên nhịp nói thật: đáp thẳng câu hỏi trước rồi mới buông lý do sau; câu nào đã tự nhiên, đắt giá hoặc là câu kinh/mật thư/câu chửi đã đạt chuẩn thì BỎ QUA, không đưa vào `edits`.

5 RÀO CHẮN CỨNG (KHÔNG ĐƯỢC PHÁ):
1. **Giữ 100% chi tiết giác quan & dữ kiện gốc:** TUYỆT ĐỐI không rút gọn mùi vị, vật liệu, màu sắc, âm thanh đặc trưng, con số, mốc thời gian, vật phẩm, tên riêng hay manh mối phục bút thành chữ chung chung (vd KHÔNG đổi "ngái mùi rễ cỏ cháy" thành "mùi khác").
2. **Giữ đúng tính cách, tuổi và độ lạnh từng nhân vật:** bám chặt thẻ giọng bên dưới; không tự thêm thán từ mềm/hoạt bát ("À,", "nhỉ", "ơi", "nhé"...) cho nhân vật trầm lặng, chai cảm xúc hay lạnh lùng.
3. **Khóa xưng hô & màu thế giới:** giữ đúng cặp xưng hô của bản gốc; {modern_rule}
4. **Chuẩn sạch TTS:** trong chuỗi `new` KHÔNG bọc ngoặc kép `“...”` ở hai đầu, KHÔNG dùng `—`, `*`, `/`, `'`, ngoặc đơn `(...)`, không dùng `...` (dùng `…`), không xuống dòng; giữ dấu kết câu (`.`, `?`, `!`, `…`) phù hợp với ngữ cảnh nối sang phần `Sau`.
5. **Không tự bịa lore, sự kiện hay tri thức ngoài góc nhìn (POV)** của người nói.{banned_line}

{voice_block or '(Bám đúng cặp xưng hô và giọng nhân vật thể hiện qua ngữ cảnh từng câu thoại.)'}

ĐỊNH DẠNG ĐẦU RA (BẮT BUỘC — chỉ trả duy nhất 1 khối JSON, không lời mở đầu, không giải thích, không code fence):
{{"edits":[{{"id":"D01","new":"<lời thoại mới sạch TTS, không gồm ngoặc kép hai đầu>"}}]}}
(Nếu mọi câu đã đạt chuẩn, trả `{{"edits":[]}}`.)

DANH SÁCH CÂU THOẠI CẦN XEM:
""" + "\n\n".join(lines_blk)


def build_gemini_guard_prompt(
    candidates: list[dict[str, str]],
    meta: dict[str, Any],
    voice_block: str,
) -> str:
    items_txt = []
    for c in candidates:
        items_txt.append(
            f"[{c['id']}] Ngữ cảnh trước: {c['before'] or '(đầu đoạn)'}\n"
            f"  OLD   : “{c['old']}”\n"
            f"  CLAUDE: “{c['claude']}”\n"
            f"  Sau   : {c['after'] or '(hết đoạn)'}"
        )

    return f"""Bạn là Trọng Tài Kiểm Soát Diff Thoại (Diff-Guard) cho bộ 《{meta['novelTitle']}》 ({meta['genreLabel']}).

Một biên tập viên (Claude Opus) vừa chuốt lại các câu thoại bên dưới cho tự nhiên hơn. Bạn CHỈ soi bảng diff `OLD → CLAUDE` và quyết định từng mục.

NGUYÊN TẮC TỐI THƯỢNG (CHỐNG THIÊN VỊ CÂU CŨ):
- **TUYỆT ĐỐI KHÔNG chấm "hay / dở" và KHÔNG bác bỏ câu của Claude chỉ vì thích cách diễn đạt cũ hơn.**
- **Mặc định chọn `KEEP_CLAUDE`** trừ khi câu `CLAUDE` vi phạm rõ ràng ÍT NHẤT 1 trong đúng **3 LỖI CỨNG** sau:
  1. **Mất dữ kiện / chi tiết giác quan:** xóa hoặc làm mờ chi tiết giác quan cụ thể (mùi vị, vật liệu, âm thanh, màu sắc), vật phẩm, con số, mốc thời gian, tên riêng hoặc manh mối phục bút vốn có trong `OLD` (vd rút "ngái mùi rễ cỏ cháy" thành "mùi khác"). *(Ngoại lệ KHÔNG bắt lỗi: giữa người thân/quen sống chung gọi tắt vật phẩm đã rõ trong ngữ cảnh, vd "thuốc" thay cho "thuốc trấn tâm", miễn không làm mất thông tin lần đầu cần độc giả biết.)*
  2. **Lệch tính cách / tuổi / độ lạnh:** làm nhân vật trầm lặng, lạnh, sang chấn hoặc cao vị trở nên quá hoạt bát, sến, mềm nhũn hoặc thêm thán từ lạc tông ("À,", "ơi", "nhỉ"...) trái với thẻ giọng nhân vật.
  3. **Sai xưng hô / sai nghĩa / lộ POV / gãy mạch hành động:** đổi sai cặp xưng hô gốc, đổi nghĩa cốt lõi, lộ thông tin nhân vật không biết, hoặc làm đứt nhịp nối với phần `Trước / Sau`.

3 QUYẾT ĐỊNH HỢP LỆ CHO TỪNG MỤC:
- `KEEP_CLAUDE`: không phạm 3 lỗi cứng trên → giữ nguyên bản `CLAUDE`.
- `MERGE`: bản `CLAUDE` mượt miệng hơn nhưng phạm một phần Lỗi 1 hoặc Lỗi 2 → viết trường `final` **lai hai bản** (giữ chi tiết/độ lạnh bắt buộc của `OLD`, giữ phần khẩu khí tự nhiên của `CLAUDE`; sạch TTS: không `—`, `*`, `/`, `'`, `...`, không ngoặc kép hai đầu).
- `KEEP_OLD`: bản `CLAUDE` phạm nặng Lỗi 1/2/3 mà không lai gọn được → giữ nguyên `OLD`.

{voice_block or '(Bám sát ngữ cảnh và cặp xưng hô trong từng mục.)'}

ĐỊNH DẠNG ĐẦU RA (BẮT BUỘC — chỉ trả duy nhất 1 khối JSON, không lời dẫn, không code fence; KHÔNG gọi bất kỳ công cụ nào):
{{"decisions":[{{"id":"D01","action":"KEEP_CLAUDE","final":"","reason":""}}]}}
(Bắt buộc đủ mọi ID trong danh sách; chỉ điền `final` khi `action == "MERGE"`; ghi `reason` <= 18 chữ khi `MERGE` hoặc `KEEP_OLD`.)

BẢNG DIFF CẦN SOÁT:
""" + "\n\n".join(items_txt)


def _sanitize_dialogue_candidate(
    raw_new: str,
    old_text: str,
    banned_terms: list[str],
) -> tuple[str | None, str]:
    """Python Guard 0-token lọc lỗi TTS & từ cấm trên chuỗi thoại ứng viên."""
    s = raw_new.strip()
    if len(s) >= 2 and ((s[0] == "“" and s[-1] == "”") or (s[0] == '"' and s[-1] == '"')):
        s = s[1:-1].strip()
    s = re.sub(r"\.\.\.", "…", s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    if not s:
        return None, "empty"
    if s == old_text.strip():
        return None, "unchanged"
    if _FORBIDDEN_TTS_IN_DIALOGUE_RE.search(s) or '"' in s:
        return None, "tts_forbidden_char"
    # Cấm mở ngoặc đơn chú thích hậu trường
    if "(" in s or ")" in s:
        # Cho phép nếu đúng cụm ngoặc số tháng đã tồn tại trong old_text
        if "(" not in old_text:
            return None, "paren_added"
    # Chặn từ cấm / Lore Loại 2 mới phát sinh (vốn không có trong old_text)
    old_low = old_text.lower()
    s_low = s.lower()
    for term in banned_terms:
        t_low = term.lower().strip()
        if t_low and len(t_low) >= 3 and (t_low in s_low) and (t_low not in old_low):
            return None, f"banned_term:{term}"
    # Giữ dấu kết câu nếu old_text có dấu kết câu cuối
    if _SPEECH_END_RE.search(old_text.strip()) and not _SPEECH_END_RE.search(s):
        s = s + "."
    return s, "ok"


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


def _resolve_agy_bin(custom_bin: str = "") -> str | None:
    if custom_bin:
        p = Path(custom_bin)
        if p.is_file():
            return str(p.resolve())
    cands = [
        Path.home() / ".gemini" / "bin" / "agy.exe",
        Path.home() / ".gemini" / "bin" / "agy",
    ]
    for c in cands:
        if c.is_file():
            return str(c)
    return shutil.which("agy")


def _call_claude_cli_sync(
    prompt: str,
    *,
    model: str = DEFAULT_CLAUDE_MODEL,
    effort: str = DEFAULT_CLAUDE_EFFORT,
    claude_bin: str = "claude",
    timeout_s: int = 420,
) -> str:
    bin_path = _resolve_cli_bin(claude_bin)
    if not bin_path:
        raise FileNotFoundError(f"Không tìm thấy CLI `{claude_bin}` trên máy hiện tại.")
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    with tempfile.TemporaryDirectory(prefix="agy-dialogue-opus-") as td:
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
        if model:
            cmd += ["--model", model]
        if effort:
            cmd += ["--effort", effort]
        proc = subprocess.run(
            cmd,
            input=prompt,
            cwd=td,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            env=env,
        )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[:300].replace("\n", " ")
        raise RuntimeError(f"claude CLI exit={proc.returncode}: {detail}")
    return (proc.stdout or "").strip()


def _call_agy_cli_sync(
    prompt: str,
    *,
    model: str = DEFAULT_GEMINI_CLI_MODEL,
    agy_bin: str = "",
    timeout_s: int = 360,
) -> str:
    bin_path = _resolve_agy_bin(agy_bin)
    if not bin_path:
        raise FileNotFoundError("Không tìm thấy `~/.gemini/bin/agy.exe` (hoặc `agy` trong PATH).")
    if len(prompt) > 30000:
        raise ValueError(f"Prompt gửi agy dài {len(prompt)} ký tự (> 30.000 giới hạn CLI Windows).")

    cmd = [
        bin_path,
        "--model",
        model,
        "--disable-slash-commands",
        "--print-timeout",
        f"{max(60, timeout_s - 40)}s",
        "--output-format",
        "stream-json",
        "-p",
        prompt,
    ]
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"

    last_err = ""
    for attempt in (1, 2):
        with tempfile.TemporaryDirectory(prefix="agy-dialogue-guard-") as td:
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=td,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_s,
                    env=env,
                )
            except subprocess.TimeoutExpired:
                last_err = f"timeout {timeout_s}s"
                continue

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
            ev_kind = str(ev.get("event") or ev.get("type") or "")
            if ev_kind == "step_update":
                su = ev.get("step_update") if isinstance(ev.get("step_update"), dict) else ev
                if su.get("tool_name"):
                    used_tools.append(str(su.get("tool_name")))
            if ev_kind == "result":
                res_obj = ev.get("result") if isinstance(ev.get("result"), dict) else ev
                final_status = str(res_obj.get("status") or "")
                final_resp = str(res_obj.get("response") or "")

        if used_tools:
            last_err = f"called forbidden tools: {', '.join(sorted(set(used_tools)))}"
            continue
        if final_status == "SUCCESS" and final_resp.strip():
            return final_resp.strip()
        last_err = (proc.stderr or "").strip()[:240] or f"rc={proc.returncode}, status={final_status!r}"
    raise RuntimeError(f"Gọi agy ({model}) thất bại sau 2 lượt: {last_err}")


async def polish_chapter_dialogue_async(
    *,
    chapter_path: Path,
    proj_dir: Path,
    dry_run: bool = False,
    skip_guard: bool = False,
    claude_model: str = DEFAULT_CLAUDE_MODEL,
    claude_effort: str = DEFAULT_CLAUDE_EFFORT,
    claude_bin: str = "claude",
    gemini_cli_model: str = DEFAULT_GEMINI_CLI_MODEL,
    agy_bin: str = "",
    timeout_s: int = 420,
    backup_dir: Path | None = None,
    opus_runner: Callable[[str], Awaitable[tuple[str, str]]] | None = None,
    guard_runner: Callable[[str], Awaitable[tuple[str, str]]] | None = None,
) -> dict[str, Any]:
    """Chạy PA1 (Opus chuốt thoại `“...”`) + Diff-Guard (Gemini High) trên 1 file chương."""
    t0 = time.monotonic()
    chapter_path = chapter_path.resolve()
    raw_bytes = chapter_path.read_bytes()
    nl = _detect_newline(raw_bytes)
    raw_text = raw_bytes.decode("utf-8").replace("\r\n", "\n")
    body, delta = split_body_delta(raw_text)

    spans = extract_dialogue_spans(body)
    meta = _load_project_meta(proj_dir, chapter_path)
    if not spans:
        return {
            "status": "skipped",
            "reason": "no_dialogue_spans",
            "chapterFile": chapter_path.name,
            "totalDialogues": 0,
            "opusEdited": 0,
            "applied": 0,
            "keptClaude": 0,
            "merged": 0,
            "keptOld": 0,
            "rejectedByPythonGuard": 0,
            "opusBackend": "skipped",
            "guardBackend": "skipped",
            "elapsedSeconds": round(time.monotonic() - t0, 1),
            "changes": [],
        }

    voice_block = extract_voice_profiles(proj_dir, body)
    banned_all = list(dict.fromkeys([*(meta.get("loreTerms") or []), *(meta.get("bannedTerms") or [])]))
    span_by_id = {sp.id: sp for sp in spans}

    # --- Bước 1: Claude Opus chuốt thoại (tự chia lô nếu chương rất dài) ---
    sample_header = build_opus_dialogue_prompt([], meta, voice_block)
    opus_batches = _chunk_spans_for_prompt(
        spans,
        len(sample_header) + 200,
        MAX_PROMPT_CHARS_OPUS,
        lambda sp: f"[{sp.id}]\n  Trước: {sp.before}\n  Thoại: “{sp.old}”\n  Sau  : {sp.after}\n\n",
    )

    opus_backend_used = ""
    raw_edits: dict[str, str] = {}
    for batch_spans in opus_batches:
        prompt_opus = build_opus_dialogue_prompt(batch_spans, meta, voice_block)
        if opus_runner is not None:
            resp_text, opus_backend_used = await opus_runner(prompt_opus)
        else:
            resp_text = await asyncio.to_thread(
                _call_claude_cli_sync,
                prompt_opus,
                model=claude_model,
                effort=claude_effort,
                claude_bin=claude_bin,
                timeout_s=timeout_s,
            )
            opus_backend_used = f"claude:{claude_model}({claude_effort})"

        parsed = _extract_json_object(resp_text)
        for item in parsed.get("edits") or []:
            if not isinstance(item, dict):
                continue
            did = str(item.get("id") or "").strip().upper()
            new_val = str(item.get("new") or "")
            if did in span_by_id and new_val.strip():
                raw_edits[did] = new_val

    # Python Guard 0-token
    candidates: list[dict[str, str]] = []
    rejected_guard: list[dict[str, str]] = []
    for sp in spans:
        if sp.id not in raw_edits:
            continue
        sanitized, reason = _sanitize_dialogue_candidate(raw_edits[sp.id], sp.old, banned_all)
        if sanitized is None:
            if reason != "unchanged":
                rejected_guard.append({"id": sp.id, "old": sp.old, "raw": raw_edits[sp.id], "reason": reason})
            continue
        candidates.append(
            {
                "id": sp.id,
                "before": sp.before,
                "after": sp.after,
                "old": sp.old,
                "claude": sanitized,
            }
        )

    if not candidates:
        return {
            "status": "completed",
            "chapterFile": chapter_path.name,
            "totalDialogues": len(spans),
            "opusEdited": len(raw_edits),
            "applied": 0,
            "keptClaude": 0,
            "merged": 0,
            "keptOld": 0,
            "rejectedByPythonGuard": len(rejected_guard),
            "opusBackend": opus_backend_used,
            "guardBackend": "skipped(no_candidates)",
            "elapsedSeconds": round(time.monotonic() - t0, 1),
            "changes": [],
            "rejectedDetails": rejected_guard,
        }

    # --- Bước 2: Gemini High Diff-Guard (chỉ soát bảng diff `old → claude`) ---
    decisions_map: dict[str, dict[str, str]] = {}
    guard_backend_used = "skipped"
    if not skip_guard:
        guard_header = build_gemini_guard_prompt([], meta, voice_block)
        guard_batches: list[list[dict[str, str]]] = []
        cur_g: list[dict[str, str]] = []
        cur_len = len(guard_header) + 200
        for c in candidates:
            piece_len = len(c["before"]) + len(c["old"]) + len(c["claude"]) + len(c["after"]) + 80
            if cur_g and (cur_len + piece_len > MAX_PROMPT_CHARS_AGY):
                guard_batches.append(cur_g)
                cur_g = [c]
                cur_len = len(guard_header) + 200 + piece_len
            else:
                cur_g.append(c)
                cur_len += piece_len
        if cur_g:
            guard_batches.append(cur_g)

        for g_batch in guard_batches:
            prompt_guard = build_gemini_guard_prompt(g_batch, meta, voice_block)
            if guard_runner is not None:
                g_resp, guard_backend_used = await guard_runner(prompt_guard)
            else:
                g_resp = await asyncio.to_thread(
                    _call_agy_cli_sync,
                    prompt_guard,
                    model=gemini_cli_model,
                    agy_bin=agy_bin,
                    timeout_s=timeout_s,
                )
                guard_backend_used = f"agy:{gemini_cli_model}"

            g_parsed = _extract_json_object(g_resp)
            for d in g_parsed.get("decisions") or []:
                if not isinstance(d, dict):
                    continue
                did = str(d.get("id") or "").strip().upper()
                act = str(d.get("action") or "KEEP_CLAUDE").strip().upper()
                if act not in ("KEEP_CLAUDE", "MERGE", "KEEP_OLD"):
                    act = "KEEP_CLAUDE"
                decisions_map[did] = {
                    "action": act,
                    "final": str(d.get("final") or "").strip(),
                    "reason": str(d.get("reason") or "").strip(),
                }

    # --- Bước 3: Hợp nhất quyết định & áp ngược theo span (start, end) ---
    kept_claude = 0
    merged = 0
    kept_old = 0
    final_replacements: list[tuple[DialogueSpan, str]] = []
    change_records: list[dict[str, str]] = []

    for c in candidates:
        did = c["id"]
        sp = span_by_id[did]
        dec = decisions_map.get(did, {"action": "KEEP_CLAUDE", "final": "", "reason": ""})
        act = dec["action"]
        reason = dec["reason"]

        if act == "KEEP_OLD":
            kept_old += 1
            change_records.append(
                {
                    "id": did,
                    "action": "KEEP_OLD",
                    "old": sp.old,
                    "claude": c["claude"],
                    "final": sp.old,
                    "reason": reason,
                }
            )
            continue

        if act == "MERGE":
            merged_clean, m_reason = _sanitize_dialogue_candidate(dec.get("final", ""), sp.old, banned_all)
            if merged_clean is None:
                # Nếu câu MERGE bị lỗi TTS hoặc giống hệt gốc -> rơi về KEEP_OLD an toàn
                kept_old += 1
                change_records.append(
                    {
                        "id": did,
                        "action": "KEEP_OLD",
                        "old": sp.old,
                        "claude": c["claude"],
                        "final": sp.old,
                        "reason": f"merge_fallback({m_reason}): {reason}",
                    }
                )
                continue
            merged += 1
            final_replacements.append((sp, merged_clean))
            change_records.append(
                {
                    "id": did,
                    "action": "MERGE",
                    "old": sp.old,
                    "claude": c["claude"],
                    "final": merged_clean,
                    "reason": reason,
                }
            )
            continue

        # KEEP_CLAUDE
        kept_claude += 1
        final_replacements.append((sp, c["claude"]))
        change_records.append(
            {
                "id": did,
                "action": "KEEP_CLAUDE",
                "old": sp.old,
                "claude": c["claude"],
                "final": c["claude"],
                "reason": reason,
            }
        )

    new_body = body
    for sp, new_text in sorted(final_replacements, key=lambda x: x[0].start, reverse=True):
        assert new_body[sp.start : sp.end] == sp.old, f"Span mismatch at {sp.id}"
        new_body = new_body[: sp.start] + new_text + new_body[sp.end :]

    final_full = (new_body.rstrip() + "\n\n" + delta.strip() + "\n") if delta else (new_body.rstrip() + "\n")

    if not dry_run and final_replacements:
        if backup_dir is not None:
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            bk_file = backup_dir / f"{chapter_path.stem}.truoc-thoai.{stamp}{chapter_path.suffix}"
            bk_file.write_bytes(raw_bytes)
        out_bytes = final_full.replace("\n", nl).encode("utf-8")
        assert b"\r\r" not in out_bytes, "Phát hiện lỗi xuống dòng \\r\\r khi ghi file!"
        chapter_path.write_bytes(out_bytes)

    return {
        "status": "completed",
        "dryRun": dry_run,
        "chapterFile": chapter_path.name,
        "totalDialogues": len(spans),
        "opusEdited": len(candidates),
        "applied": len(final_replacements),
        "keptClaude": kept_claude,
        "merged": merged,
        "keptOld": kept_old,
        "rejectedByPythonGuard": len(rejected_guard),
        "opusBackend": opus_backend_used,
        "guardBackend": guard_backend_used,
        "elapsedSeconds": round(time.monotonic() - t0, 1),
        "changes": change_records,
        "rejectedDetails": rejected_guard,
    }


def _parse_chapter_spec(spec: str) -> list[int]:
    out: list[int] = []
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part:
            continue
        if "-" in part:
            a_s, b_s = part.split("-", 1)
            a, b = int(a_s), int(b_s)
            out.extend(range(min(a, b), max(a, b) + 1))
        else:
            out.append(int(part))
    return list(dict.fromkeys(out))


def _resolve_target_files(proj_dir: Path, chapter_arg: str, chapters_spec: str) -> list[Path]:
    if chapter_arg:
        p = Path(chapter_arg)
        if p.is_file():
            return [p.resolve()]
        for base in (Path.cwd(), proj_dir, proj_dir / "chuong", REPO_ROOT):
            cand = base / chapter_arg
            if cand.is_file():
                return [cand.resolve()]
        raise FileNotFoundError(f"Không tìm thấy file chương: {chapter_arg}")

    if not chapters_spec:
        raise ValueError("Cần truyền `--chapter <file>` hoặc `--chapters <vd: 1-5 hoặc 1,3,7>`.")

    nums = _parse_chapter_spec(chapters_spec)
    audit_mod = _load_audit_mod()
    cfg = {}
    cfg_path = proj_dir / "novel-audit.config.json"
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    ch_dir = proj_dir / cfg.get("paths", {}).get("chaptersDir", "chuong")
    glob_pat = cfg.get("paths", {}).get("chapterGlob", "q*-c*.md")
    all_disk = sorted(ch_dir.glob(glob_pat))
    by_num: dict[int, Path] = {}
    for p in all_disk:
        if audit_mod and cfg:
            by_num[int(audit_mod.detect_chapter_num(p.name, cfg))] = p.resolve()
        else:
            m = re.search(r"-c(\d+)\.md$", p.name, flags=re.I)
            if m:
                by_num[int(m.group(1))] = p.resolve()
    files: list[Path] = []
    for n in nums:
        if n not in by_num:
            raise FileNotFoundError(f"Không tìm thấy chương {n} trong {ch_dir}")
        files.append(by_num[n])
    return files


def _print_markdown_summary(res: dict[str, Any]) -> None:
    print(
        f"=== {res['chapterFile']} | Thoại: {res['totalDialogues']} | Opus đề xuất: {res['opusEdited']} | "
        f"Áp dụng: {res['applied']} (Giữ Opus: {res['keptClaude']}, Lai MERGE: {res['merged']}, "
        f"Giữ gốc: {res['keptOld']}, Loại TTS Guard: {res['rejectedByPythonGuard']}) | "
        f"Opus={res['opusBackend']} · Guard={res['guardBackend']} · {res['elapsedSeconds']}s ==="
    )
    for ch in res.get("changes") or []:
        tag = ch["action"]
        rsn = f" ({ch['reason']})" if ch.get("reason") else ""
        print(f"  [{ch['id']}] {tag}{rsn}")
        print(f"    OLD   : “{ch['old']}”")
        if ch["claude"] != ch["final"]:
            print(f"    CLAUDE: “{ch['claude']}”")
        print(f"    FINAL : “{ch['final']}”")


def main() -> int:
    ap = argparse.ArgumentParser(description="PA1 Hybrid Dialogue Polish (Claude Opus + Gemini High Diff-Guard)")
    ap.add_argument("--project", default="", help="Thư mục bộ truyện (mặc định tự nhận diện)")
    ap.add_argument("--chapter", default="", help="Đường dẫn 1 file chương cụ thể (.md)")
    ap.add_argument("--chapters", default="", help="Dải số chương (vd: '1-3' hoặc '1,5,8')")
    ap.add_argument("--dry-run", action="store_true", help="Chỉ chạy và in bảng diff, KHÔNG ghi đè file")
    ap.add_argument("--skip-guard", action="store_true", help="Bỏ qua Gemini High Diff-Guard (không khuyến nghị)")
    ap.add_argument("--claude-model", default=DEFAULT_CLAUDE_MODEL, help="Model cho claude CLI (mặc định: opus)")
    ap.add_argument("--claude-effort", default=DEFAULT_CLAUDE_EFFORT, help="Effort cho claude CLI (mặc định: high)")
    ap.add_argument("--claude-bin", default="claude", help="Tên/đường dẫn lệnh claude CLI")
    ap.add_argument("--gemini-model", default=DEFAULT_GEMINI_CLI_MODEL, help="Model cho agy CLI (mặc định: gemini-4-neon-high)")
    ap.add_argument("--agy-bin", default="", help="Đường dẫn tùy chọn tới agy.exe")
    ap.add_argument("--timeout", type=int, default=420, help="Timeout mỗi lượt gọi CLI (giây)")
    ap.add_argument("--backup-dir", default="", help="Thư mục sao lưu bản gốc trước khi ghi đè")
    ap.add_argument("--report-json", default="", help="Lưu toàn bộ kết quả JSON ra file")
    ap.add_argument("--json", action="store_true", help="In JSON ra stdout thay vì bảng tóm tắt")
    args = ap.parse_args()

    proj_dir = resolve_project(args.project)
    targets = _resolve_target_files(proj_dir, args.chapter, args.chapters)
    bk_dir = Path(args.backup_dir).resolve() if args.backup_dir.strip() else None

    results: list[dict[str, Any]] = []
    for fpath in targets:
        res = asyncio.run(
            polish_chapter_dialogue_async(
                chapter_path=fpath,
                proj_dir=proj_dir,
                dry_run=args.dry_run,
                skip_guard=args.skip_guard,
                claude_model=args.claude_model,
                claude_effort=args.claude_effort,
                claude_bin=args.claude_bin,
                gemini_cli_model=args.gemini_model,
                agy_bin=args.agy_bin,
                timeout_s=args.timeout,
                backup_dir=bk_dir,
            )
        )
        results.append(res)
        if not args.json:
            _print_markdown_summary(res)

    payload = results[0] if len(results) == 1 else {"status": "completed", "count": len(results), "results": results}
    if args.report_json.strip():
        rp = Path(args.report_json)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
