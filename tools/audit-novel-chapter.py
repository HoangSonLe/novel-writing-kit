#!/usr/bin/env python3
"""Universal Novel Quality & O(1) Continuity Engine v2.0 (0 token LLM).

Công cụ kiểm định tự động đa thể loại dùng chung cho mọi bộ tiểu thuyết tiếng Việt
thông qua tệp cấu hình `novel-audit.config.json` nằm trong từng thư mục dự án.

14 cổng kiểm định 0-token (< 0,5 giây):
  1.  Độ dài chuẩn & quy chuẩn tiêu đề chương (không spoil/ghép '&')
  2.  Vệ sinh TTS, dấu câu & Markdown (hỗ trợ cả hệ thoại “...” và gạch đầu dòng —)
  3.  Kiểm tra in nghiêng *...* (chống bọc nhầm tên riêng)
  4.  Danh sách đen AI slop, sáo ngữ đa thể loại & câu kết triết lý kiểu AI
  5.  Hệ xưng hô theo Preset thể loại (chống cặp lỗi 'tôi – ngươi', từ lạc tông)
  6.  Chống rò rỉ Lore Loại 2 theo Quyển + Danh sách tên cũ/cấm toàn cục
  7.  Tiền tệ, lịch bản địa (hỗ trợ lịch 30 ngày / 31 ngày) & đơn vị
  8.  Lỗi đánh máy & lặp từ vấp TTS (nhận diện chuẩn từ láy tiếng Việt)
  9.  Khóa Bất Biến Nhân Vật (trái–phải mắt/tay/sẹo) & Chống trùng âm TTS
  10. Quy luật bối cảnh (giới nghiêm, ràng buộc chặng) & Đơn điệu Dòng Thời Gian
  11. Kiểm định Tồn Kho Tài Nguyên liên chương (Ch. N-1 → N trong Continuity Delta)
  12. Nhịp văn học & Chống lặp nạng từ (tường chữ, mở đoạn lặp, tần suất cụm quen)
  13. Continuity Delta, Trần Sổ Cái Nóng O(1) & Đối chiếu đồng bộ liên tệp (Sync Check)
  14. Kiểm toán dàn khung tương lai (dan-khung-*.md & lo-trinh-cac-arc.md) — chạy riêng bằng --audit-outline

Các chế độ CLI tiện ích:
  --latest / --chapter <file> / --all   Chạy kiểm định 1 chương hoặc toàn kho
  --project <dir>                       Chọn thư mục bộ truyện (vd: novels/01-ten-bo).
                                        Nếu thư mục novels/ chỉ có đúng 1 bộ thì tự động chọn.
                                        Luật & file mẫu dùng chung nằm ở 'cam-nang/'.
  --sync-check                          Đối chiếu đồng bộ chuong/*.md ↔ tien-do.json ↔ Sổ Cái
  --context-pack                        Xuất gói Ngữ Cảnh Nóng O(1) cho chương tiếp theo (0 token)
  --stats                               Thống kê mật độ thoại, độ dài, nạng từ toàn truyện
  --json                                Xuất kết quả dạng JSON chuẩn cho tự động hóa
  --audit-outline                       Cổng 14: kiểm toán dàn khung tương lai
  --init-config --preset <preset>       Khởi tạo novel-audit.config.json cho bộ truyện mới (+ --scaffold, --title)
                                        Presets: dark-fantasy-quy-bi | co-trang-tien-hiep |
                                                 do-thi-viet-nam | trinh-tham-kinh-di | sci-fi | generic

Ví dụ:
  Windows:
    py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --init-config --scaffold --preset co-trang-tien-hiep --title "Tên Truyện"
    py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --context-pack
    py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --latest
    py -3 tools/audit-novel-chapter.py --project novels/01-ten-bo --all --sync-check --stats
  macOS / Linux:
    python3 tools/audit-novel-chapter.py --project novels/01-ten-bo --latest
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parent.parent
NOVELS_ROOT = REPO_ROOT / "novels"
TEMPLATES_DIR = REPO_ROOT / "cam-nang" / "mau"
CONFIG_FILENAME = "novel-audit.config.json"


def discover_novel_projects() -> list[Path]:
    """Liệt kê các thư mục bộ truyện hợp lệ trong novels/."""
    if not NOVELS_ROOT.is_dir():
        return []
    found: list[Path] = []
    for p in sorted(NOVELS_ROOT.iterdir()):
        if not p.is_dir() or p.name.startswith("."):
            continue
        if (p / CONFIG_FILENAME).exists() or (p / "chuong").is_dir() or (p / "story-bible.md").exists():
            found.append(p.resolve())
    return found


def resolve_project_dir(project_arg: Path | None, for_init: bool = False) -> Path:
    """Giải đường dẫn bộ truyện; nếu bỏ --project và chỉ có 1 bộ trong novels/ thì tự chọn."""
    if project_arg is not None:
        if project_arg.is_absolute():
            return project_arg
        if project_arg.exists() or for_init:
            # Nếu là tên ngắn không có dấu phân cách thư mục và chưa tồn tại ở cwd → đặt trong novels/
            if for_init and len(project_arg.parts) == 1 and not project_arg.exists():
                return (NOVELS_ROOT / project_arg).resolve()
            if project_arg.exists():
                return project_arg.resolve()
        cand_novels = NOVELS_ROOT / project_arg
        if cand_novels.exists():
            return cand_novels.resolve()
        cand_repo = REPO_ROOT / project_arg
        if cand_repo.exists() or for_init:
            return cand_repo.resolve()
        return project_arg.resolve()

    if for_init:
        raise SystemExit(
            "ERROR: Khi dùng --init-config, hãy truyền --project novels/01-ten-bo"
        )

    projects = discover_novel_projects()
    if len(projects) == 1:
        return projects[0]
    if not projects:
        raise SystemExit(
            "ERROR: Chưa có bộ truyện nào trong novels/. Hãy khởi tạo trước:\n"
            '  python tools/audit-novel-chapter.py --project novels/01-ten-bo --init-config --scaffold --preset generic --title "Tên Truyện"'
        )
    names = ", ".join(p.name for p in projects)
    raise SystemExit(
        f"ERROR: Có {len(projects)} bộ truyện trong novels/ ({names}). Hãy truyền rõ --project novels/<ten-bo>."
    )

VALID_TTS_ENDINGS = (".", "?", "!", "…", "”", "’", ":", '"')

REDUPLICATIVES_OK = {
    "một", "hai", "ba", "cốc", "bụp", "tích", "cạch", "xì", "khụ", "rầm",
    "coong", "boong", "đều", "chầm", "lần", "từng", "nhè", "ngay", "rất",
    "xa", "gần", "khẽ", "dần", "lờ", "nhẹ", "mờ", "nhỏ", "lặng", "tối",
    "im", "trầm", "lạnh", "lập", "rơi", "chậm", "thật", "đặc", "sâu",
    "cứng", "nhanh", "đỏ", "trắng", "đen", "xám", "vàng", "sát", "lỏng",
    "rõ", "vừa", "hơn", "nữa", "là", "chằm", "khàn", "run", "ồm", "từ",
    "bùi", "phù", "song", "xèo", "trừng", "két", "tạch", "ầm", "năm",
    "lạch", "lách", "lộp", "rào", "vài", "đêm", "ngày", "cộc",
    "khà", "quen", "chung", "khư", "hầm", "lừ", "ròng", "lăm", "chăm",
    "phăm", "đùng", "lùm", "bần", "nườm", "hừng", "phừng", "lững", "vội",
    "xanh", "nóng", "khô", "ướt", "sáng", "cao", "thấp", "dài", "ngắn",
    "rưng", "râm", "rì", "lơ", "sừng", "sững", "bừng", "lấp", "chập",
    "đằng", "phăng", "văng", "thầm", "thấm", "hơi", "bập", "mập", "chập",
}

COMMON_SLOP_PHRASES = [
    "một cách ",
    "chạy dọc sống lưng",
    "lạnh sống lưng",
    "tựa hồ",
    "nhất thời",
    "không khỏi",
    "bất giác",
    "thầm nghĩ",
    "trong lòng thầm",
    "bỗng dưng",
    "quả nhiên",
    "đáng sợ là",
    "khóe miệng nhếch",
    "không thể tin nổi",
    "hít sâu một ngụm khí lạnh",
    "lạnh hừ một tiếng",
    "đồng tử co rút mạnh",
    "trắng bệch đốt ngón tay",
]

COMMON_ENDING_MORALIZE = [
    r"(?i)mọi thứ chỉ mới bắt đầu",
    r"(?i)sâu thẳm trong tim",
    r"(?i)một cơn bão lớn đang",
    r"(?i)đêm buông xuống mang theo",
    r"(?i)(?:hắn|cô|anh|y)\s+hiểu rằng từ (?:đêm|ngày|hôm) nay",
]

BASE_GENERIC_CONFIG: dict[str, Any] = {
    "schemaVersion": 2,
    "novelTitle": "Tiểu Thuyết Mới",
    "genrePreset": "generic",
    "paths": {
        "chaptersDir": "chuong",
        "chapterGlob": "q*-c*.md",
        "volumeRegex": r"^q(\d+)-",
        "chapterNumRegex": r"-c(\d+)\.md$",
        "ledgerFile": "so-cai-nhat-quan.md",
        "progressJson": "tien-do.json",
    },
    "length": {
        "minWords": 2000,
        "maxWords": 3500,
        "exemptFiles": [],
        "titleMinWords": 2,
        "titleMaxWords": 7,
        "forbidTitleChars": ["&", "/"],
    },
    "ledger": {
        "maxLines": 260,
    },
    "tts": {
        "dialogueStyle": "quotes",
        "forbidStraightQuotes": True,
        "forbidEnglishCommaQuote": True,
        "forbidSlash": True,
        "forbidMiddleDot": True,
        "forbidEnglishSfx": True,
        "forbidAsciiEllipsis": True,
        "forbidAsterisk": True,
        "checkSpacing": True,
        "checkProperNounItalics": True,
        "allowedItalics": [],
    },
    "pronouns": {
        "preset": "generic",
        "forbidNguoiUpToVolume": 0,
        "forbidMixedToiNguoi": True,
        "forbidRuralKinship": False,
        "customForbiddenRegex": [],
    },
    "loreLeaksByVolume": {},
    "globalBannedTerms": [],
    "worldRules": {
        "maxDayPerMonth": 31,
        "anachronismsRegex": "",
        "staleCurrencyRegex": "",
        "typosRegex": r"(?i)dầy cứng|sử lý",
        "curfewGuards": [],
    },
    "immutableTraits": [],
    "homophonePairs": [],
    "trackedResources": [],
    "style": {
        "maxParagraphWords": 240,
        "maxConsecutiveSameStart": 4,
        "maxTimestampOpeners": -1,
        "maxExactMinuteClocks": -1,
        "maxDialogueCalendarDates": -1,
        "maxBodyCalendarDates": -1,
        "minDialogueRatioPct": 10,
        "dialogueCheckFromChapter": 1,
        "maxStepDistanceMentions": 6,
        "stepCheckFromChapter": 1,
        "crutchCaps": {"thưa ngài": 3},
        "endingMoralizePatterns": list(COMMON_ENDING_MORALIZE),
    },
    "slop": {
        "hardPairs": [["không chỉ", "mà còn"]],
        "phrases": list(COMMON_SLOP_PHRASES),
        "regex": [
            {
                "label": "tia/ánh hàn mang hoặc tinh mang",
                "pattern": r"(?i)(?:lòe|lóe|ánh|tia)\s+(?:hàn|tinh)\s+mang\b",
            }
        ],
    },
    "continuityDelta": {
        "required": True,
        "requiredSections": ["Thời gian", "Trạng thái"],
        "anyOfSections": ["Điểm dừng", "Thông tin", "Phục bút", "Nhân vật", "Diễn biến"],
        "checkDateMonotonicity": True,
        "maxDayJumpWarning": 30,
    },
    "outlineAudit": {
        "outlineGlobs": ["dan-khung-*.md", "lo-trinh-cac-arc.md"],
        "milestoneChapters": [],
        "lockedFacts": [],
    },
}


def build_preset_config(preset: str, novel_title: str = "Tiểu Thuyết Mới") -> dict[str, Any]:
    """Tạo bộ cấu hình khởi đầu tối ưu theo từng thể loại tiểu thuyết."""
    cfg = copy.deepcopy(BASE_GENERIC_CONFIG)
    cfg["novelTitle"] = novel_title
    cfg["genrePreset"] = preset
    cfg["pronouns"]["preset"] = preset

    if preset == "dark-fantasy-quy-bi":
        cfg["length"]["minWords"] = 2000
        cfg["length"]["maxWords"] = 3500
        cfg["pronouns"]["forbidNguoiUpToVolume"] = 3
        cfg["pronouns"]["forbidRuralKinship"] = True
        cfg["worldRules"]["maxDayPerMonth"] = 30
        cfg["style"]["maxTimestampOpeners"] = 1
        cfg["style"]["maxExactMinuteClocks"] = 1
        cfg["style"]["maxDialogueCalendarDates"] = 0
        cfg["style"]["maxBodyCalendarDates"] = 1
        cfg["worldRules"]["anachronismsRegex"] = (
            r"(?i)\b(?:bệnh viện|bác sĩ|trên huyện|công an|cảnh sát|camera|radar|robot|laser|radio|điện thoại|nhựa dẻo|nilon|xăng|milimet|xentimet|centimet|kilomet|kilogam)\b"
        )
    elif preset == "co-trang-tien-hiep":
        cfg["length"]["minWords"] = 2000
        cfg["length"]["maxWords"] = 3500
        cfg["pronouns"]["forbidNguoiUpToVolume"] = 0
        cfg["pronouns"]["forbidRuralKinship"] = False
        cfg["worldRules"]["maxDayPerMonth"] = 30
        cfg["worldRules"]["anachronismsRegex"] = (
            r"(?i)\b(?:ok|logic|phần trăm|tâm lý|phản xạ|nhún vai|bệnh viện|bác sĩ|công an|cảnh sát|điện thoại|camera|xăng|nhựa|nilon|milimet|xentimet|centimet|kilomet|kilogam)\b"
        )
    elif preset == "do-thi-viet-nam":
        cfg["length"]["minWords"] = 2000
        cfg["length"]["maxWords"] = 3200
        cfg["pronouns"]["forbidNguoiUpToVolume"] = 99
        cfg["pronouns"]["forbidRuralKinship"] = False
        cfg["worldRules"]["maxDayPerMonth"] = 31
        cfg["worldRules"]["anachronismsRegex"] = (
            r"(?i)\b(?:tại hạ|bổn tọa|đạo hữu|tiền bối|chết tiệt|đồ khốn kiếp|anh bạn đùa)\b"
        )
    elif preset == "trinh-tham-kinh-di":
        cfg["length"]["minWords"] = 2000
        cfg["length"]["maxWords"] = 3200
        cfg["pronouns"]["forbidNguoiUpToVolume"] = 99
        cfg["style"]["maxParagraphWords"] = 200
        cfg["worldRules"]["maxDayPerMonth"] = 31
    elif preset == "sci-fi":
        cfg["length"]["minWords"] = 2000
        cfg["length"]["maxWords"] = 3500
        cfg["pronouns"]["forbidNguoiUpToVolume"] = 99
        cfg["worldRules"]["maxDayPerMonth"] = 31
        cfg["worldRules"]["anachronismsRegex"] = (
            r"(?i)\b(?:đan điền|linh khí|đạo hữu|thiên kiếp|bổn tọa|tại hạ)\b"
        )
    return cfg


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    res = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(res.get(k), dict):
            res[k] = deep_merge(res[k], v)
        else:
            res[k] = copy.deepcopy(v)
    return res


def load_config(project_dir: Path) -> tuple[dict[str, Any], Path | None]:
    cfg_path = project_dir / CONFIG_FILENAME
    if cfg_path.exists():
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        preset = raw.get("genrePreset", "generic")
        base = build_preset_config(preset, raw.get("novelTitle", project_dir.name))
        return deep_merge(base, raw), cfg_path
    return build_preset_config("generic", project_dir.name), None


def detect_volume(filename: str, cfg: dict[str, Any]) -> int:
    rx = cfg["paths"].get("volumeRegex", r"^q(\d+)-")
    m = re.search(rx, filename.lower())
    return int(m.group(1)) if m else 1


def detect_chapter_num(filename: str, cfg: dict[str, Any]) -> int:
    rx = cfg["paths"].get("chapterNumRegex", r"-c(\d+)\.md$")
    m = re.search(rx, filename.lower())
    if m:
        return int(m.group(1))
    nums = re.findall(r"\d+", filename)
    return int(nums[-1]) if nums else 0


def chapter_sort_key(path: Path, cfg: dict[str, Any]) -> tuple[int, int, str]:
    """Sắp xếp số tự nhiên theo (Quyển, Chương) — chống lỗi c100 đứng trước c11."""
    return (detect_volume(path.name, cfg), detect_chapter_num(path.name, cfg), path.name.lower())


def split_chapter(raw: str) -> tuple[str, str, str]:
    parts = re.split(r"\r?\n---\s*(?:\r?\n)+##\s+Continuity Delta", raw, maxsplit=1, flags=re.I)
    head_body = parts[0]
    delta = parts[1] if len(parts) > 1 else ""
    lines = head_body.splitlines()
    title = lines[0].lstrip("# ").strip() if lines and lines[0].startswith("#") else "(không tiêu đề)"
    body = "\n".join(lines[1:]).strip() if lines and lines[0].startswith("#") else head_body.strip()
    return title, body, delta


def extract_delta_date(delta: str, max_day: int, fallback_year: int = 400) -> tuple[int, int, int, int] | None:
    """Trích ngày kết chương từ dòng Thời gian trong Continuity Delta -> (year, month, day, serial)."""
    if not delta:
        return None
    time_line = ""
    for line in delta.splitlines():
        if "thời gian" in line.lower() or "niên biểu" in line.lower():
            time_line = line
            break
    target = time_line or delta[:300]
    matches = list(re.finditer(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,5}))?\b", target))
    if not matches:
        return None
    # Lấy mốc cuối cùng trên dòng Thời gian (mốc kết chương nếu có khoảng "từ ... đến ...")
    m = matches[-1]
    day = int(m.group(1))
    month = int(m.group(2))
    year = int(m.group(3)) if m.group(3) else fallback_year
    if not (1 <= month <= 12 and 1 <= day <= max(31, max_day)):
        return None
    serial = year * (12 * max_day) + (month - 1) * max_day + day
    return (year, month, day, serial)


def extract_delta_resource(delta: str, pattern: str) -> int | None:
    """Trích giá trị số tài nguyên từ dòng Trạng thái trong Continuity Delta."""
    if not delta or not pattern:
        return None
    state_line = ""
    for line in delta.splitlines():
        if "trạng thái" in line.lower() or "vật phẩm" in line.lower() or "tài nguyên" in line.lower():
            state_line += " " + line
    target = state_line.strip() or delta
    m = re.search(pattern, target, flags=re.I)
    if not m:
        return None
    try:
        return int(m.group(1))
    except (ValueError, IndexError):
        return None


def compute_chapter_stats(body: str, cfg: dict[str, Any]) -> dict[str, Any]:
    paragraphs = [
        p.strip()
        for p in re.split(r"\r?\n\s*\r?\n", body)
        if p.strip() and p.strip() not in ("---", "***", "* * *") and not p.strip().startswith("#")
    ]
    para_words = [len(p.split()) for p in paragraphs]
    dialogue_quotes = re.findall(r"“[^”]+”", body)
    if not dialogue_quotes and cfg["tts"].get("dialogueStyle") == "emdash":
        dialogue_quotes = [ln.strip() for ln in body.splitlines() if ln.strip().startswith("—")]
    dialogue_words = sum(len(q.split()) for q in dialogue_quotes)
    total_body_words = len(body.split()) or 1
    crutch_hits: dict[str, int] = {}
    body_low = body.lower()
    for phrase in cfg.get("style", {}).get("crutchCaps", {}):
        cnt = body_low.count(phrase.lower())
        if cnt:
            crutch_hits[phrase] = cnt
    return {
        "paragraphs": len(paragraphs),
        "maxParagraphWords": max(para_words) if para_words else 0,
        "avgParagraphWords": round(sum(para_words) / len(para_words), 1) if para_words else 0.0,
        "dialogueRatioPct": round(100.0 * dialogue_words / total_body_words, 1),
        "crutchHits": crutch_hits,
    }


def audit_chapter(
    path: Path,
    cfg: dict[str, Any],
    volume: int | None = None,
    allow_high_tier: bool = False,
    check_length: bool = True,
    prev_delta: str | None = None,
    prev_date: tuple[int, int, int, int] | None = None,
    active_triggers: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Chạy trọn 13 cổng kiểm định 0-token lên 1 chương."""
    raw = path.read_text(encoding="utf-8")
    vol = volume if volume is not None else detect_volume(path.name, cfg)
    ch_num = detect_chapter_num(path.name, cfg)
    title, body, delta = split_chapter(raw)
    head_body = re.split(r"\r?\n---\s*(?:\r?\n)+##\s+Continuity Delta", raw, maxsplit=1, flags=re.I)[0]
    words_with_h1 = len(head_body.split())
    words_body = len(body.split())

    errors: list[str] = []
    warnings: list[str] = []

    # --- GATE 1: Word count & Title conventions ---
    len_cfg = cfg["length"]
    min_w = int(len_cfg.get("minWords", 2400))
    max_w = int(len_cfg.get("maxWords", 3500))
    if check_length and not (min_w <= words_body <= max_w):
        warnings.append(f"[G1 · Độ dài] {words_body} chữ nội dung (chấp nhận: {min_w}–{max_w} chữ)")

    if ":" in title:
        short_title = title.split(":", 1)[1].strip()
        tw = len(short_title.split())
        tmin = int(len_cfg.get("titleMinWords", 2))
        tmax = int(len_cfg.get("titleMaxWords", 7))
        if tw < tmin or tw > tmax:
            warnings.append(f"[G1 · Tên chương] '{short_title}' dài {tw} chữ (chuẩn: {tmin}–{tmax} chữ)")
        for ch in len_cfg.get("forbidTitleChars", []):
            if ch in short_title:
                warnings.append(f"[G1 · Tên chương] Chứa ký tự cấm '{ch}' trong '{short_title}'")

    # --- GATE 2: TTS, Punctuation & Markdown hygiene ---
    tts_cfg = cfg["tts"]
    dialogue_style = tts_cfg.get("dialogueStyle", "quotes")
    body_lines = body.splitlines()
    for line_no, raw_line in enumerate(body_lines, start=2):
        s = raw_line.strip()
        if s == "---":
            errors.append(
                f"[G2 · Ngắt cảnh · L{line_no}] Dùng '---' giữa thân chương — hãy bỏ dòng ký tự, chỉ dùng dòng trống + câu neo thời gian/không gian (vạch '---' chỉ dành ngăn khối Continuity Delta)"
            )
            continue
        if s in ("***", "* * *"):
            if tts_cfg.get("forbidAsterisk", True):
                errors.append(
                    f"[G2 · Ngắt cảnh · L{line_no}] Dùng '{s}' chứa dấu '*' trong thân chương (TTS sẽ đọc thành 'sao') — hãy bỏ dòng ký tự, chỉ dùng dòng trống + câu neo thời gian/không gian"
                )
            continue
        if not s or s.startswith("#"):
            continue
        check_s = s[1:].strip() if s.startswith(">") else s
        if not check_s:
            continue
        if dialogue_style == "quotes" and check_s.startswith("—"):
            errors.append(f"[G2 · TTS · L{line_no}] Dòng bắt đầu bằng gạch đầu dòng '—' (dự án dùng ngoặc kép “...”)")
        if check_s.count("“") != check_s.count("”"):
            errors.append(f"[G2 · TTS · L{line_no}] Lệch ngoặc kép '“' ({check_s.count('“')}) vs '”' ({check_s.count('”')})")
        if "**" in check_s:
            errors.append(f"[G2 · Markdown · L{line_no}] Còn in đậm '**' trong văn xuôi")
        if "`" in check_s:
            errors.append(f"[G2 · Markdown · L{line_no}] Còn backtick '`' trong văn xuôi")
        if tts_cfg.get("forbidSlash", True) and "/" in check_s:
            errors.append(f"[G2 · TTS · L{line_no}] Còn dấu '/' trong văn xuôi: {check_s[:90]}")
        if tts_cfg.get("forbidMiddleDot", True) and "·" in check_s:
            errors.append(f"[G2 · TTS · L{line_no}] Còn dấu chấm giữa '·' kiểu bảng ghi chú hậu trường: {check_s[:90]}")
        if tts_cfg.get("forbidStraightQuotes", True) and '"' in check_s:
            errors.append(f"[G2 · TTS · L{line_no}] Còn ngoặc kép thẳng '\"' thay vì “...”")
        if tts_cfg.get("forbidSingleQuotes", False) and re.search(r"['‘][^'’\n]{3,80}['’]", check_s):
            errors.append(f"[G2 · TTS · L{line_no}] Còn cụm bọc dấu nháy đơn trong thân chương: {check_s[:90]}")
        if tts_cfg.get("forbidParentheses", False):
            m_par = re.search(r"\([^)\n]{2,160}\)", check_s)
            if m_par:
                errors.append(f"[G2 · Ghi chú ngoặc đơn · L{line_no}] Còn chú thích ngoặc đơn '{m_par.group(0)[:70]}' trong thân truyện")
        if tts_cfg.get("forbidEnglishSfx", True):
            m_sfx = re.search(r"\b(?:WEE-OOO|BANG|BOOM|CLICK|BEEP|BUZZ|ZAP)\b", check_s)
            if m_sfx:
                errors.append(f"[G2 · Tượng thanh ngoại · L{line_no}] Tượng thanh tiếng Anh '{m_sfx.group(0)}' trong văn tiếng Việt")
        if dialogue_style == "quotes" and tts_cfg.get("forbidEnglishCommaQuote", True) and ",”" in check_s:
            warnings.append(
                f"[G2 · TTS · L{line_no}] Dấu phẩy đóng ngoặc kép kiểu dịch tiếng Anh ',”' — hãy kết câu bằng dấu chấm/hỏi/than rồi tách Action Beat thuần Việt"
            )
        if tts_cfg.get("forbidAsciiEllipsis", True) and "..." in check_s:
            warnings.append(f"[G2 · TTS · L{line_no}] Dùng ba chấm ASCII '...' thay vì dấu ba chấm chuẩn '…'")
        if tts_cfg.get("checkSpacing", True):
            if "  " in check_s:
                warnings.append(f"[G2 · Spacing · L{line_no}] Có khoảng trắng kép thừa")
            if re.search(r"“\s+|\s+”", check_s):
                warnings.append(f"[G2 · Spacing · L{line_no}] Khoảng trắng thừa sát trong ngoặc kép “...”")
            if re.search(r"\s+[,.;?!]", check_s):
                warnings.append(f"[G2 · Spacing · L{line_no}] Khoảng trắng thừa trước dấu câu")
        if tts_cfg.get("forbidAsterisk", True):
            if "*" in check_s and "**" not in check_s:
                errors.append(f"[G2 · TTS · L{line_no}] Còn dấu '*' trong thân chương (TTS sẽ đọc thành 'sao'): {check_s[:90]}")
        else:
            stripped_italics = re.sub(r"\*[^*]+\*", "", check_s)
            if "*" in stripped_italics:
                errors.append(f"[G2 · Markdown · L{line_no}] Còn dấu '*' lẻ chưa đóng: {check_s[:90]}")
        plain = re.sub(r"[*_`]+$", "", check_s).rstrip()
        if plain and not plain.endswith(VALID_TTS_ENDINGS):
            errors.append(f"[G2 · TTS · L{line_no}] Thiếu dấu ngắt câu cuối dòng (kết bằng {plain[-12:]!r})")

    # --- GATE 3: Suspicious proper-noun italics check (only when forbidAsterisk is False) ---
    if not tts_cfg.get("forbidAsterisk", True) and tts_cfg.get("checkProperNounItalics", True):
        allowed_it = {x.lower() for x in tts_cfg.get("allowedItalics", [])}
        body_nb = re.sub(r"^\* \* \*$", "", body, flags=re.M)
        for m in re.finditer(r"\*([^*]+)\*", body_nb):
            it = m.group(1).strip()
            if it.lower() in allowed_it:
                continue
            words_it = it.split()
            if (
                2 <= len(words_it) <= 5
                and all(w[0].isupper() for w in words_it if w[0].isalpha())
                and not any(c in it for c in ".?!…,“”")
            ):
                warnings.append(f"[G3 · In nghiêng?] Kiểm tra xem '*{it}*' có phải tên riêng bị bọc '*' không")

    # --- GATE 4: AI slop blacklist & Ending Moralize check ---
    slop_cfg = cfg["slop"]
    for line_no, line in enumerate(body_lines, start=2):
        low = line.lower()
        for p1, p2 in slop_cfg.get("hardPairs", []):
            if p1.lower() in low and p2.lower() in low:
                errors.append(f"[G4 · AI Slop · L{line_no}] Cấu trúc '{p1}... {p2}': {line.strip()[:100]}")
        for phrase in slop_cfg.get("phrases", []):
            if phrase.lower() in low:
                warnings.append(f"[G4 · AI Slop · L{line_no}] Cụm '{phrase.strip()}': {line.strip()[:100]}")
        for item in slop_cfg.get("regex", []):
            if re.search(item["pattern"], line):
                warnings.append(f"[G4 · AI Slop · L{line_no}] Cụm '{item['label']}': {line.strip()[:100]}")

    non_empty_paras = [ln.strip() for ln in body_lines if ln.strip() and ln.strip() not in ("---", "***", "* * *")]
    tail_text = "\n".join(non_empty_paras[-2:]) if non_empty_paras else ""
    for pat in cfg.get("style", {}).get("endingMoralizePatterns", []):
        m_end = re.search(pat, tail_text)
        if m_end:
            warnings.append(f"[G4 · Kết AI?] Đoạn kết dính sáo ngữ tổng kết '{m_end.group(0)}'")

    # --- GATE 5: Pronouns & Genre Anachronisms ---
    pro_cfg = cfg["pronouns"]
    forbid_nguoi_vol = int(pro_cfg.get("forbidNguoiUpToVolume", 0))
    ana_rx_str = cfg["worldRules"].get("anachronismsRegex", "")
    ana_rx = re.compile(ana_rx_str) if ana_rx_str else None

    for line_no, line in enumerate(body_lines, start=2):
        if pro_cfg.get("forbidMixedToiNguoi", True):
            if re.search(r"(?i)(?:\btôi\b[^“”.?!]{0,35}(?<!con\s)\bngươi\b|(?<!con\s)\bngươi\b[^“”.?!]{0,35}\btôi\b)", line):
                errors.append(f"[G5 · Xưng hô · L{line_no}] Lỗi cấm kỵ trộn cặp 'tôi – ngươi': {line.strip()[:100]}")
        if not allow_high_tier and forbid_nguoi_vol > 0 and vol <= forbid_nguoi_vol:
            if re.search(r"(?i)(?<!con\s)\bngươi\b", line):
                errors.append(f"[G5 · Xưng hô · L{line_no}] Dùng 'ngươi' ở tầng phàm nhân / Q{vol}: {line.strip()[:100]}")
        if pro_cfg.get("forbidRuralKinship", False):
            if re.search(r"(?i)\bbác\b", line):
                errors.append(f"[G5 · Xưng hô · L{line_no}] Từ họ hàng Việt 'bác': {line.strip()[:100]}")
            if re.search(r"(?i)(?<!ghi )(?<!bùa )(?<!gây )\bchú\b(?!\s*(?:ý|thích|trọng|mục|tâm))", line):
                errors.append(f"[G5 · Xưng hô · L{line_no}] Từ họ hàng Việt 'chú': {line.strip()[:100]}")
        for item in pro_cfg.get("customForbiddenRegex", []):
            if re.search(item["pattern"], line):
                errors.append(f"[G5 · Xưng hô · L{line_no}] {item.get('label', 'Cấm')}: {line.strip()[:100]}")
        if ana_rx:
            m_ana = ana_rx.search(line)
            if m_ana:
                errors.append(f"[G5 · Từ lạc tông · L{line_no}] Từ '{m_ana.group(0)}': {line.strip()[:100]}")

    # --- GATE 6: Lore Loại 2 leaks, 4th-Wall breaks & Global Banned/Renamed terms ---
    forbidden_lore = cfg.get("loreLeaksByVolume", {}).get(str(vol), [])
    global_banned = cfg.get("globalBannedTerms", [])
    fourth_wall_rx = re.compile(
        r"(?i)\b(?:"
        r"Quyển\s+(?:Một|Hai|Ba|Bốn|Năm|Sáu|trước|sau|\d+)"
        r"|Chương\s+(?:đường|trước|sau|này|kia|một|hai|ba|bốn|năm|\d+)"
        r"|Continuity\s+Delta|Stat-Block"
        r")\b"
    )
    custom_fw_rules = cfg.get("tts", {}).get("customFourthWallRegex", [])
    compiled_custom_fw = []
    for item in custom_fw_rules:
        if isinstance(item, dict) and item.get("pattern"):
            if ch_num >= int(item.get("fromChapter", 1)):
                compiled_custom_fw.append((
                    item.get("label", "lộ giọng tác giả"),
                    re.compile(item["pattern"]),
                ))
        elif isinstance(item, str) and item:
            compiled_custom_fw.append(("lộ giọng tác giả", re.compile(item)))
    for line_no, line in enumerate(body_lines, start=2):
        if cfg.get("tts", {}).get("forbidFourthWall", True):
            m_fw = fourth_wall_rx.search(line)
            if m_fw:
                errors.append(f"[G6 · Phá tường thứ 4 · L{line_no}] Gọi '{m_fw.group(0)}' ngay trong thân truyện: {line.strip()[:100]}")
            for fw_label, fw_rx in compiled_custom_fw:
                m_cfw = fw_rx.search(line)
                if m_cfw:
                    errors.append(f"[G6 · Phá tường thứ 4 ({fw_label}) · L{line_no}] '{m_cfw.group(0)}' trong: {line.strip()[:100]}")
        for term in forbidden_lore:
            if re.search(rf"(?i)\b{re.escape(term)}\b", line):
                errors.append(f"[G6 · Lore Loại 2 (Q{vol}) · L{line_no}] Lọt thuật ngữ cấm '{term}': {line.strip()[:100]}")
        for item in global_banned:
            term = item["term"] if isinstance(item, dict) else str(item)
            reason = item.get("reason", "Tên/thuật ngữ đã loại bỏ") if isinstance(item, dict) else ""
            if re.search(rf"(?i)\b{re.escape(term)}\b", line):
                errors.append(f"[G6 · Thuật ngữ cấm · L{line_no}] Còn sót '{term}' ({reason})")

    # --- GATE 7: Currency & Calendar rules ---
    wr_cfg = cfg["worldRules"]
    stale_cur_rx = re.compile(wr_cfg["staleCurrencyRegex"]) if wr_cfg.get("staleCurrencyRegex") else None
    max_day = int(wr_cfg.get("maxDayPerMonth", 31))
    illegal_date_rx = re.compile(r"(?i)ba mươi mốt tháng|31/") if max_day <= 30 else None

    for line_no, line in enumerate(body_lines, start=2):
        if stale_cur_rx:
            m_cur = stale_cur_rx.search(line)
            if m_cur:
                errors.append(f"[G7 · Tiền tệ · L{line_no}] Cụm cũ '{m_cur.group(0)}'")
        if illegal_date_rx:
            m_dt = illegal_date_rx.search(line)
            if m_dt:
                errors.append(f"[G7 · Lịch {max_day} ngày · L{line_no}] Ngày bất hợp lệ '{m_dt.group(0)}'")

    # --- GATE 8: Typos & Accidental duplicate words ---
    typo_rx = re.compile(wr_cfg["typosRegex"]) if wr_cfg.get("typosRegex") else None
    for line_no, line in enumerate(body_lines, start=2):
        if typo_rx:
            m_ty = typo_rx.search(line)
            if m_ty:
                errors.append(f"[G8 · Lỗi chữ · L{line_no}] Cụm '{m_ty.group(0)}': {line.strip()[:100]}")
        for m in re.finditer(r"\b([a-zà-ỹ]{2,})\s+\1\b", line, re.I):
            if m.group(1).lower() not in REDUPLICATIVES_OK:
                warnings.append(
                    f"[G8 · Lặp chữ? · L{line_no}] '{m.group(0)}' trong: {line[max(0, m.start()-20):m.end()+20].strip()}"
                )
        # Chống lặp cụm 2 chữ giữa tên riêng/biệt danh (viết Hoa) và từ thường ngay sát nhau trong cùng 1 vế câu
        narr_line = re.sub(r"“[^”]*”", " . ", line)
        for clause in re.split(r"[,.;?!…—:()]+", narr_line):
            raw_ws = re.findall(r"[A-Za-zÀ-ỹ]+", clause)
            if len(raw_ws) < 4:
                continue
            low_ws = [w.lower() for w in raw_ws]
            seen_bg: set[str] = set()
            for idx_i in range(len(raw_ws) - 1):
                bg_low = f"{low_ws[idx_i]} {low_ws[idx_i + 1]}"
                if bg_low in seen_bg or len(low_ws[idx_i]) < 2 or len(low_ws[idx_i + 1]) < 2:
                    continue
                is_cap_i = raw_ws[idx_i][0].isupper() and raw_ws[idx_i + 1][0].isupper()
                for idx_j in range(idx_i + 2, min(len(raw_ws) - 1, idx_i + 7)):
                    if low_ws[idx_j] == low_ws[idx_i] and low_ws[idx_j + 1] == low_ws[idx_i + 1]:
                        is_cap_j = raw_ws[idx_j][0].isupper() and raw_ws[idx_j + 1][0].isupper()
                        if is_cap_i != is_cap_j:
                            seen_bg.add(bg_low)
                            warnings.append(
                                f"[G8 · Lặp tên/từ sát vế · L{line_no}] '{raw_ws[idx_i]} {raw_ws[idx_i + 1]}' đụng '{raw_ws[idx_j]} {raw_ws[idx_j + 1]}' trong: {clause.strip()[:90]}"
                            )
                            break

    # --- GATE 9: Immutable Character Traits, Knowledge Isolation & TTS Homophone Guards ---
    for line_no, line in enumerate(body_lines, start=2):
        for tr in cfg.get("immutableTraits", []):
            if re.search(tr["characterRegex"], line):
                m_bad = re.search(tr["forbiddenNearbyRegex"], line)
                if m_bad:
                    errors.append(
                        f"[G9 · Bất biến ngoại hình · L{line_no}] {tr['character']} khớp '{m_bad.group(0)}' — {tr['reason']}"
                    )
        for kg in cfg.get("knowledgeGuards", []):
            cmin = int(kg.get("chapterMin", 1))
            cmax = int(kg.get("chapterMax", 999999))
            if not (cmin <= ch_num <= cmax):
                continue
            excl = kg.get("excludeLineRegex", "")
            if excl and re.search(excl, line):
                continue
            if re.search(kg["contextRegex"], line):
                m_forb = re.search(kg["forbiddenRegex"], line)
                if m_forb:
                    errors.append(
                        f"[G9 · Cách ly tri thức ({kg['label']}) · L{line_no}] Lọt '{m_forb.group(0)}' — {kg.get('reason', '')}"
                    )

    for hp in cfg.get("homophonePairs", []):
        name_a, name_b = hp["a"], hp["b"]
        has_a = bool(re.search(rf"\b{re.escape(name_a)}\b", body))
        has_b = bool(re.search(rf"\b{re.escape(name_b)}\b", body))
        if has_a and has_b:
            dist_a = hp.get("requireDistinguisherA", [])
            for line_no, line in enumerate(body_lines, start=2):
                if re.search(rf"\b{re.escape(name_a)}\b", line):
                    if dist_a and not any(re.search(rf"\b{re.escape(d)}\s+{re.escape(name_a)}\b", line) for d in dist_a):
                        warnings.append(
                            f"[G9 · Trùng âm TTS · L{line_no}] Gọi trơ '{name_a}' trong chương có '{name_b}' ({hp.get('reason', '')})"
                        )

    # --- GATE 10: World Constraint Guards (Curfew, etc.) & Timeline Monotonicity ---
    for cg in wr_cfg.get("curfewGuards", []):
        cmin = int(cg.get("chapterMin", 1))
        cmax = int(cg.get("chapterMax", 999999))
        if cmin <= ch_num <= cmax:
            ack_rx = re.compile(cg["acknowledgeRegex"]) if cg.get("acknowledgeRegex") else None
            has_chapter_ack = bool(ack_rx.search(body)) if ack_rx else False
            for line_no, line in enumerate(body_lines, start=2):
                m_trig = re.search(cg["triggerRegex"], line)
                if m_trig and not has_chapter_ack:
                    warnings.append(
                        f"[G10 · Luật bối cảnh ({cg['name']}) · L{line_no}] Nhắc '{m_trig.group(0)}' nhưng thiếu neo bối cảnh giới nghiêm — {cg.get('reason', '')}"
                    )
                    break

    curr_date = extract_delta_date(delta, max_day=max_day, fallback_year=prev_date[0] if prev_date else 400)
    if cfg["continuityDelta"].get("checkDateMonotonicity", True) and prev_date and curr_date:
        is_flashback = bool(re.search(r"(?i)hồi tưởng|flashback|ký ức cũ", delta))
        if not is_flashback:
            diff_days = curr_date[3] - prev_date[3]
            if diff_days < 0:
                errors.append(
                    f"[G10 · Timeline] Ngày kết chương ({curr_date[2]:02d}/{curr_date[1]:02d}/{curr_date[0]}) "
                    f"LÙI trước chương liền trước ({prev_date[2]:02d}/{prev_date[1]:02d}/{prev_date[0]})!"
                )
            elif diff_days > int(cfg["continuityDelta"].get("maxDayJumpWarning", 30)):
                warnings.append(
                    f"[G10 · Timeline] Nhảy {diff_days} ngày từ {prev_date[2]:02d}/{prev_date[1]:02d} → {curr_date[2]:02d}/{curr_date[1]:02d} (xác nhận nếu là time-skip)"
                )

    # --- GATE 11: Inter-chapter Resource Sanity (Ch. N-1 -> N) ---
    if prev_delta and delta:
        for res in cfg.get("trackedResources", []):
            prev_val = extract_delta_resource(prev_delta, res["deltaRegex"])
            curr_val = extract_delta_resource(delta, res["deltaRegex"])
            if prev_val is not None and curr_val is not None and curr_val > prev_val:
                kws = res.get("allowIncreaseKeywords", [])
                if not any(kw.lower() in delta.lower() for kw in kws):
                    errors.append(
                        f"[G11 · Tồn kho '{res['name']}'] Tăng bất thường từ {prev_val} → {curr_val} "
                        "mà không có ghi chú thu thêm/mua/đổi trong Continuity Delta!"
                    )

    # --- GATE 12: Prose Rhythm, Paragraph Walls & Crutch-Word Caps ---
    style_cfg = cfg.get("style", {})
    max_para_w = int(style_cfg.get("maxParagraphWords", 240))
    max_same_start = int(style_cfg.get("maxConsecutiveSameStart", 4))
    crutch_caps = style_cfg.get("crutchCaps", {})

    consecutive_word = ""
    consecutive_count = 0
    for line_no, line in enumerate(body_lines, start=2):
        s = line.strip()
        if not s:
            continue
        if s.startswith("#") or s in ("---", "***", "* * *"):
            consecutive_word = ""
            consecutive_count = 0
            continue
        pw = len(s.split())
        if pw > max_para_w:
            warnings.append(f"[G12 · Tường chữ · L{line_no}] Đoạn dài {pw} chữ (> {max_para_w} chữ — nên tách nhịp đọc/TTS)")
        if not s.startswith(("“", "—")):
            first_w = re.sub(r"^[^a-zA-ZÀ-ỹ]+", "", s.split()[0]).lower()
            if first_w and first_w == consecutive_word:
                consecutive_count += 1
                if consecutive_count == max_same_start:
                    warnings.append(
                        f"[G12 · Lặp mở đoạn · L{line_no}] {max_same_start} đoạn liên tiếp mở đầu bằng từ '{first_w}'"
                    )
            else:
                consecutive_word = first_w
                consecutive_count = 1
        else:
            consecutive_word = ""
            consecutive_count = 0

    body_low = body.lower()
    for phrase, cap_spec in crutch_caps.items():
        if isinstance(cap_spec, dict):
            cap_val = int(cap_spec.get("max", 999))
            from_ch = int(cap_spec.get("fromChapter", 1))
        else:
            cap_val = int(cap_spec)
            from_ch = 1
        if ch_num >= from_ch:
            cnt = body_low.count(phrase.lower())
            if cnt > cap_val:
                warnings.append(f"[G12 · Nạng từ] Cụm '{phrase}' lặp {cnt} lần trong chương (ngưỡng: <= {cap_val})")

    ex_from_ch = int(style_cfg.get("exclamationCheckFromChapter", 1))
    max_ex = int(style_cfg.get("maxExclamations", -1))
    max_dex = int(style_cfg.get("maxDoubleExclamations", -1))
    if ch_num >= ex_from_ch:
        if max_ex >= 0:
            ex_cnt = body.count("!")
            if ex_cnt > max_ex:
                warnings.append(f"[G12 · Bội thực dấu !] Chương dùng {ex_cnt} dấu '!' (ngưỡng <= {max_ex} — hạ nhiệt giữ độ trầm lạnh)")
        if max_dex >= 0:
            dex_cnt = body.count("!!")
            if dex_cnt > max_dex:
                warnings.append(f"[G12 · Bội thực dấu !!] Chương dùng {dex_cnt} cụm '!!' (ngưỡng <= {max_dex})")

    oc_from_ch = int(style_cfg.get("overCapitalizedFromChapter", 1))
    oc_patterns = style_cfg.get("overCapitalizedPatterns", [])
    if ch_num >= oc_from_ch and oc_patterns:
        for line_no, line in enumerate(body_lines, start=2):
            s_ln = line.strip()
            if not s_ln or s_ln.startswith("#") or s_ln in ("---", "***", "* * *"):
                continue
            for oc_pat in oc_patterns:
                m_oc = re.search(oc_pat, s_ln)
                if m_oc:
                    warnings.append(
                        f"[G8 · Viết hoa tùy tiện · L{line_no}] Cụm '{m_oc.group(0)}' nên viết thường chuẩn tiếng Việt (chỉ viết hoa danh từ riêng)"
                    )

    day_num_pat = (
        r"(?:hai\s+mươi\s+(?:mốt|hai|ba|bốn|tư|năm|lăm|sáu|bảy|tám|chín)|hai\s+mươi|ba\s+mươi|"
        r"mười\s+(?:một|hai|ba|bốn|tư|năm|lăm|sáu|bảy|tám|chín)|mười|"
        r"mùng\s+(?:một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười)|"
        r"mồng\s+(?:một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười)|\d{1,2})"
    )
    month_tail_pat = r"(?:\s+tháng\s+(?:mười\s+(?:một|hai)|mười|chạp|giêng|một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|\d{1,2}))?"
    cal_date_rx = re.compile(
        rf"(?i)(?:"
        rf"\b(?:ngày|đêm|sáng|trưa|chiều|tối|rạng sáng|hôm|khuya|nửa đêm|đêm nay|đêm mai|sáng mai|chiều nay|tối nay|chiều mai|tối mai)\s+(?:ngày\s+)?{day_num_pat}{month_tail_pat}"
        rf"|\b(?:mùng|mồng)\s+(?:một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười|\d{{1,2}}){month_tail_pat}"
        rf"|\b(?:ngày|đêm|sáng|trưa|chiều|tối|hôm)\s+(?:một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín)\s+tháng\s+(?:mười\s+(?:một|hai)|mười|chạp|giêng|một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|\d{{1,2}})"
        rf")"
    )
    cal_fp_after = re.compile(
        r"^\s*(?:tiếng|giờ|người|gã|tên|đứa|cái|chiếc|lần|chuyến|bước|thước|xu|đồng|viên|mũi|"
        r"phút|giây|khắc|đốt|vò|bao|cây|hạt|lá|con|thùng|ống|gói|nửa|phần|đoạn|mảnh|vệt|tầng|"
        r"hồi|cửa|nòng|nhịp|hàng|dãy|vòng|bóng|chấm|luồng|lớp|ngọn|mặt|bàn|phía|hướng|đầu|bên|"
        r"đồng\s+hồ|xương|lính|kỵ|tuổi|năm|bạc|kim|bữa|nén|chén|lượt|hộp|tờ|bản|chục|trăm|nghìn)",
        re.I,
    )

    max_ts_open = int(style_cfg.get("maxTimestampOpeners", -1))
    if max_ts_open >= 0:
        custom_cal_terms = [re.escape(str(x)) for x in style_cfg.get("customCalendarMarkers", []) if str(x).strip()]
        extra_cal_alt = ("|" + "|".join(custom_cal_terms)) if custom_cal_terms else ""
        ts_open_rx = re.compile(
            r"^(?:(?:Sáng|Trưa|Chiều|Tối|Đêm|Rạng sáng|Quá trưa|Nửa đêm|Ngày)\s+"
            rf"(?:ngày\s+|mùng\s+|mồng\s+|hai mươi|ba mươi|mười|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|\d{{1,2}}{extra_cal_alt})"
            r"|(?:Đúng|Khoảng|Gần|Hơn)\s+(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|mười một|mười hai|\d{1,2})\s+giờ"
            r"|(?:Một|Hai|Ba|Bốn|Năm|Sáu|Bảy|Tám|Chín|Mười|Mười một|Mười hai|\d{1,2})\s+giờ\b)",
            re.I,
        )
        ts_hits = []
        for line_no, line in enumerate(body_lines, start=2):
            s = line.strip()
            if not s or s.startswith(("#", "“", "—", ">")) or s in ("---", "***", "* * *"):
                continue
            m_ts = ts_open_rx.search(s)
            if m_ts:
                after_ts = s[m_ts.end():m_ts.end() + 25]
                if cal_fp_after.match(after_ts) and not re.search(rf"giờ|tháng|mùng|mồng{extra_cal_alt}", m_ts.group(0), re.I):
                    continue
                ts_hits.append(f"L{line_no}")
        if len(ts_hits) > max_ts_open:
            warnings.append(
                f"[G12 · Nhật ký ngày-giờ] Có {len(ts_hits)} đoạn mở bằng mốc ngày/giờ ({', '.join(ts_hits[:5])}) — ngưỡng <= {max_ts_open} để tránh mùi AI biên bản"
            )

    max_min_clk = int(style_cfg.get("maxExactMinuteClocks", -1))
    if max_min_clk >= 0:
        min_clk_rx = re.compile(
            r"\b(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|mười một|mười hai)\s+giờ\s+"
            r"(?:kém\s+(?:năm|mười|mười lăm|hai mươi|hai lăm)|năm|sáu|bảy|tám|chín|mười|mười lăm|hai mươi|hai lăm|ba mươi|ba lăm|bốn mươi|bốn lăm|năm mươi|năm lăm|rưỡi)\s*(?:phút)?\b",
            re.I,
        )
        min_hits = min_clk_rx.findall(body)
        if len(min_hits) > max_min_clk:
            warnings.append(
                f"[G12 · Giờ lẻ phút] Lặp {len(min_hits)} mốc giờ lẻ từng phút trong thân chương (ngưỡng <= {max_min_clk} — ưu tiên nhịp chuông/ánh sáng)"
            )

    max_dlg_dates = int(style_cfg.get("maxDialogueCalendarDates", -1))
    max_body_dates = int(style_cfg.get("maxBodyCalendarDates", -1))
    strict_body_from = int(style_cfg.get("strictBodyCalendarFromChapter", 0))
    if strict_body_from > 0 and ch_num >= strict_body_from:
        max_body_dates = int(style_cfg.get("strictMaxBodyCalendarDates", 0))
    if max_dlg_dates >= 0 or max_body_dates >= 0:
        official_doc_rx = re.compile(
            r"(?i)(?:biên bản|công văn|sắc lệnh|cáo thị|bảng gỗ|niêm yết|lệnh đóng băng|thông báo chính thức|hồ sơ|kể từ ngày|lễ mở cổng|mùng một đầu năm|mùng một tháng giêng)"
        )
        dlg_hits: list[str] = []
        dlg_exempt = 0
        body_date_hits: list[str] = []
        for line_no, line in enumerate(body_lines, start=2):
            s = line.strip()
            if not s or s.startswith("#") or s in ("---", "***", "* * *"):
                continue
            for m_d in cal_date_rx.finditer(s):
                matched = m_d.group(0)
                after_d = s[m_d.end():m_d.end() + 25]
                if cal_fp_after.match(after_d) and not re.search(r"tháng|mùng|mồng", matched, re.I):
                    continue
                before_d = s[:m_d.start()]
                in_quote = (before_d.count("“") > before_d.count("”"))
                if in_quote:
                    if official_doc_rx.search(s) and dlg_exempt < 2:
                        dlg_exempt += 1
                    else:
                        dlg_hits.append(f"L{line_no}:'{matched}'")
                else:
                    body_date_hits.append(f"L{line_no}:'{matched}'")
        if max_dlg_dates >= 0 and len(dlg_hits) > max_dlg_dates:
            warnings.append(
                f"[G12 · Ngày lịch trong thoại] Có {len(dlg_hits)} lời thoại đọc đích danh số ngày ({', '.join(dlg_hits[:6])}) — ngưỡng <= {max_dlg_dates} (dùng thời gian tương đối/biến cố thay vì đọc lịch)"
            )
        if max_body_dates >= 0 and len(body_date_hits) > max_body_dates:
            warnings.append(
                f"[G12 · Ngày lịch trong văn kể] Có {len(body_date_hits)} mốc số ngày cụ thể trong văn kể ({', '.join(body_date_hits[:6])}) — ngưỡng <= {max_body_dates} (ngày chính xác giữ ở Continuity Delta/Sổ Cái)"
            )

    # --- GATE 13: Continuity Delta completeness ---
    cd_cfg = cfg["continuityDelta"]
    if cd_cfg.get("required", True):
        if not delta.strip():
            errors.append("[G13 · Continuity Delta] Thiếu khối '--- / ## Continuity Delta' cuối chương")
        else:
            for req in cd_cfg.get("requiredSections", ["Thời gian", "Trạng thái"]):
                if req.lower() not in delta.lower():
                    warnings.append(f"[G13 · Continuity Delta] Thiếu mục '{req}'")
            any_of = cd_cfg.get("anyOfSections", [])
            if any_of and not any(k.lower() in delta.lower() for k in any_of):
                warnings.append(f"[G13 · Continuity Delta] Thiếu mục kết nối ({' / '.join(any_of[:3])}...)")
            if active_triggers:
                codes = [t["code"] for t in active_triggers]
                if "kiểm toán trigger" not in delta.lower():
                    errors.append(
                        f"[G13 · Trigger Đa Phe] Sổ Cái có {len(codes)} Trigger đang OPEN ({', '.join(codes)}) "
                        "nhưng Continuity Delta thiếu dòng 'Kiểm toán Trigger:' chốt trạng thái từng mã!"
                    )
                else:
                    missing_codes = [
                        c for c in codes
                        if not re.search(rf"(?i)(?<![A-Za-z0-9_]){re.escape(c)}(?![A-Za-z0-9_])", delta)
                    ]
                    if missing_codes:
                        errors.append(
                            f"[G13 · Trigger Đa Phe] Continuity Delta chưa chốt trạng thái cho mã Trigger đang OPEN: "
                            f"{', '.join(missing_codes)}"
                        )
                    if not re.search(r"(?i)kích\s+hoạt|chưa\s+chạm\s+trigger|chưa\s+nổ|hủy|giữ\s+tay", delta):
                        warnings.append(
                            "[G13 · Trigger Đa Phe] Dòng 'Kiểm toán Trigger' chưa nêu rõ trạng thái "
                            "(KÍCH HOẠT / CHƯA CHẠM TRIGGER / HỦY)"
                        )

    stats = compute_chapter_stats(body, cfg)
    min_dlg_pct = float(style_cfg.get("minDialogueRatioPct", 0))
    dlg_from_ch = int(style_cfg.get("dialogueCheckFromChapter", 1))
    if min_dlg_pct > 0 and ch_num >= dlg_from_ch and stats["dialogueRatioPct"] < min_dlg_pct:
        warnings.append(
            f"[G12 · Thiếu thoại] Tỉ lệ đối thoại {stats['dialogueRatioPct']}% < {min_dlg_pct:.0f}% "
            "(chỉ kiểm tra chống chương câm kéo chữ bất thường; miễn trừ hoàn toàn với chương solo, phục kích bất ngờ hoặc giao chiến tốc độ cao cần giữ áp lực câm — tuyệt đối không nhét thoại cà khịa giữa trận)"
        )
    max_step_mentions = int(style_cfg.get("maxStepDistanceMentions", 0))
    step_from_ch = int(style_cfg.get("stepCheckFromChapter", 1))
    if max_step_mentions > 0 and ch_num >= step_from_ch:
        step_rx = re.compile(
            r"(?i)\b(?:cách|còn|chưa đầy|hơn|đúng|chừng|khoảng)?\s*"
            r"(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|vài|chục)\s+bước(?:\s+chân)?\b"
        )
        step_hits = step_rx.findall(body)
        if len(step_hits) > max_step_mentions:
            warnings.append(
                f"[G12 · Lặp thước đo bước chân] Có {len(step_hits)} cụm đo cự ly 'X bước' (ngưỡng <= {max_step_mentions}) "
                "— hãy thay bằng vị trí tự nhiên (sát vai, ngay ngưỡng cửa, góc tường) khi không quyết định tầm bắn"
            )
    return {
        "file": path.name,
        "volume": vol,
        "chapter": ch_num,
        "title": title,
        "wordsWithH1": words_with_h1,
        "wordsBody": words_body,
        "errors": errors,
        "warnings": warnings,
        "delta": delta,
        "date": curr_date,
        "stats": stats,
    }


def check_hot_ledger_size(project_dir: Path, cfg: dict[str, Any]) -> tuple[int, int, str | None]:
    ledger_name = cfg["paths"].get("ledgerFile", "so-cai-nhat-quan.md")
    ledger_path = project_dir / ledger_name
    max_lines = int(cfg["ledger"].get("maxLines", 260))
    if not ledger_path.exists():
        return 0, max_lines, f"[G13 · Sổ Cái] Không tìm thấy {ledger_name}"
    n = len(ledger_path.read_text(encoding="utf-8").splitlines())
    if n > max_lines:
        return n, max_lines, (
            f"[G13 · Sổ Cái Nóng] {ledger_name} hiện dài {n}/{max_lines} dòng — "
            "nên nén Hồi đã xong sang luu-tru/ để giữ chi phí token O(1)!"
        )
    return n, max_lines, None


def run_sync_check(project_dir: Path, cfg: dict[str, Any], all_disk_chapters: list[Path]) -> tuple[list[str], list[str]]:
    """Gate 13B: Đối chiếu đồng bộ chéo chuong/*.md ↔ tien-do.json."""
    errors: list[str] = []
    warnings: list[str] = []
    prog_name = cfg["paths"].get("progressJson", "tien-do.json")
    prog_path = project_dir / prog_name
    if not prog_path.exists():
        warnings.append(f"[Sync] Không tìm thấy {prog_name} (bỏ qua đối chiếu JSON)")
        return errors, warnings

    try:
        data = json.loads(prog_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"[Sync] Lỗi đọc JSON {prog_name}: {exc}")
        return errors, warnings

    ch_dir_name = cfg["paths"].get("chaptersDir", "chuong")
    disk_map: dict[str, Path] = {f"{ch_dir_name}/{p.name}": p for p in all_disk_chapters}
    json_chapters = data.get("chapters", [])
    json_map: dict[str, dict[str, Any]] = {}
    for c in json_chapters:
        f_key = str(c.get("file", "")).replace("\\", "/")
        if f_key in json_map:
            errors.append(f"[Sync] Trùng mục chương '{f_key}' trong {prog_name}")
        json_map[f_key] = c

    # Missing / orphan checks
    for f_key in sorted(set(disk_map) - set(json_map)):
        errors.append(f"[Sync] File chương '{f_key}' tồn tại trên đĩa nhưng CHƯA khai báo trong {prog_name}")
    for f_key in sorted(set(json_map) - set(disk_map)):
        errors.append(f"[Sync] Mục '{f_key}' có trong {prog_name} nhưng KHÔNG tồn tại trên đĩa")

    # Sequential numbering check per volume
    by_vol: dict[int, list[int]] = {}
    for p in all_disk_chapters:
        v = detect_volume(p.name, cfg)
        cnum = detect_chapter_num(p.name, cfg)
        by_vol.setdefault(v, []).append(cnum)
    for v, nums in sorted(by_vol.items()):
        sorted_nums = sorted(nums)
        expected = list(range(sorted_nums[0], sorted_nums[0] + len(sorted_nums)))
        if sorted_nums != expected:
            errors.append(f"[Sync] Thứ tự số chương Quyển {v} bị nhảy hoặc trùng: {sorted_nums}")

    # Meta count & volume sum check
    meta_cnt = data.get("meta", {}).get("chuongDaViet")
    if meta_cnt is not None and int(meta_cnt) != len(all_disk_chapters):
        errors.append(
            f"[Sync] meta.chuongDaViet ({meta_cnt}) lệch số file thực tế trên đĩa ({len(all_disk_chapters)})"
        )
    vols = data.get("volumes", [])
    if vols:
        vol_sum = sum(int(v.get("chuongDaViet", 0)) for v in vols)
        if vol_sum != len(all_disk_chapters):
            errors.append(f"[Sync] Tổng volumes[].chuongDaViet ({vol_sum}) lệch số file thực tế ({len(all_disk_chapters)})")

    # Word count drift check
    for f_key, p in disk_map.items():
        if f_key not in json_map:
            continue
        raw = p.read_text(encoding="utf-8")
        head_body = re.split(r"\r?\n---\s*(?:\r?\n)+##\s+Continuity Delta", raw, maxsplit=1, flags=re.I)[0]
        actual_w = len(head_body.split())
        json_w = int(json_map[f_key].get("words", 0))
        if abs(actual_w - json_w) > 15:
            warnings.append(
                f"[Sync] Số chữ {p.name} lệch: đĩa={actual_w} vs {prog_name}={json_w} (lệch {actual_w - json_w:+d})"
            )

    return errors, warnings


def run_outline_audit(project_dir: Path, cfg: dict[str, Any]) -> tuple[list[str], list[str], int]:
    """Gate 14: Kiểm toán Dàn khung tương lai & Lộ trình (Forward Outline Drift Guard)."""
    errors: list[str] = []
    warnings: list[str] = []
    oa_cfg = cfg.get("outlineAudit", {})
    globs = oa_cfg.get("outlineGlobs", ["dan-khung-*.md", "lo-trinh-cac-arc.md"])
    outline_files: list[Path] = []
    seen: set[Path] = set()
    for pat in globs:
        for p in sorted(project_dir.glob(pat)):
            rp = p.resolve()
            if rp not in seen and p.is_file():
                seen.add(rp)
                outline_files.append(p)

    wr_cfg = cfg.get("worldRules", {})
    stale_cur_rx = re.compile(wr_cfg["staleCurrencyRegex"]) if wr_cfg.get("staleCurrencyRegex") else None
    max_day = int(wr_cfg.get("maxDayPerMonth", 31))
    illegal_date_rx = re.compile(r"(?i)ba mươi mốt tháng|31/") if max_day <= 30 else None
    global_banned = cfg.get("globalBannedTerms", [])
    traits = cfg.get("immutableTraits", [])
    locked_facts = oa_cfg.get("lockedFacts", [])

    for fp in outline_files:
        lines = fp.read_text(encoding="utf-8").splitlines()
        for line_no, line in enumerate(lines, start=1):
            # Ignore explicit external inspiration citations (e.g., Quỷ Bí Chi Chủ)
            is_ext_cite = "quỷ bí chi chủ" in line.lower() and "cảm hứng" in line.lower()
            if not is_ext_cite:
                for item in global_banned:
                    term = item["term"] if isinstance(item, dict) else str(item)
                    reason = item.get("reason", "Tên/thuật ngữ đã loại bỏ") if isinstance(item, dict) else ""
                    if re.search(rf"(?i)\b{re.escape(term)}\b", line):
                        errors.append(f"[G14 · Dàn khung {fp.name}:L{line_no}] Còn sót thuật ngữ cũ '{term}' ({reason})")
            for tr in traits:
                if re.search(tr["characterRegex"], line):
                    m_bad = re.search(tr["forbiddenNearbyRegex"], line)
                    if m_bad:
                        errors.append(
                            f"[G14 · Dàn khung {fp.name}:L{line_no}] Lệch bất biến {tr['character']} ('{m_bad.group(0)}') — {tr['reason']}"
                        )
            for lf in locked_facts:
                ff = lf.get("fileFilter", "")
                if ff and ff.lower() not in fp.name.lower():
                    continue
                m_lf = re.search(lf["pattern"], line)
                if m_lf:
                    errors.append(
                        f"[G14 · Dàn khung {fp.name}:L{line_no}] Lệch dữ kiện khóa '{lf['label']}' ('{m_lf.group(0)}') — {lf.get('reason', '')}"
                    )
            if stale_cur_rx:
                m_cur = stale_cur_rx.search(line)
                if m_cur:
                    warnings.append(f"[G14 · Dàn khung {fp.name}:L{line_no}] Cụm tiền tệ cũ '{m_cur.group(0)}'")
            if illegal_date_rx:
                m_dt = illegal_date_rx.search(line)
                if m_dt:
                    errors.append(f"[G14 · Dàn khung {fp.name}:L{line_no}] Ngày bất hợp lệ lịch {max_day} ngày '{m_dt.group(0)}'")

    # Cross-volume throwaway NPC name collision check (0-token)
    if oa_cfg.get("checkCrossVolumeNameCollisions", True):
        ch_dir = project_dir / cfg["paths"].get("chaptersDir", "chuong")
        ch_glob = cfg["paths"].get("chapterGlob", "q*-c*.md")
        if ch_dir.is_dir():
            vn_ascii_stop = {
                "Trong", "Ngay", "Theo", "Quay", "Quanh", "Thanh", "Thay", "Than", "Thang",
                "Then", "Trang", "Tranh", "Trao", "Treo", "Song", "Sang", "Gian", "Giao",
                "Hoang", "Khung", "Khuya", "Khoan", "Khoang", "Khoen", "Kinh", "Long",
                "Mang", "Manh", "Mong", "Ngang", "Nghe", "Phong", "Quai", "Quan", "Quen",
                "Ranh", "Xanh", "Xoay", "Xong", "Canh", "Chia", "Choang", "Chui", "Keng",
                "Anti", "Zero", "Hard", "Soft", "Lock", "Gate", "Mode", "Time", "Craft",
                "Note", "Step", "Free", "Open", "Closed", "Scale", "Level", "Pull", "Cast",
                "Boss", "Main", "Side", "Dark", "Gray", "Grey", "Cold", "Warm", "True",
                "False", "Line", "Code", "File", "Sync", "Check", "Rule", "Rules", "Audit",
                "Delta", "Focus", "Phase", "Stage", "Beats", "Arcs", "Lore", "World",
                "Bible", "Story", "Canon", "Style", "Dials", "Voice", "Clock", "Cross",
                "Minor", "Major", "Title", "Scene", "Point", "Angle", "Frame", "Twist",
                "Quest", "Token", "Budget", "Ratio", "Limit", "Guard", "Trigger", "Chekhov",
                "Cthulhu", "Peaky", "Blinders", "Arcane", "Marvel", "Truman", "Show",
                "Friction", "Chaos", "Grounding", "Visual", "Only", "Inline", "Zoom",
                "Milestone", "Interlude", "Cameo", "Combat", "Active", "Counter",
                "Scheming", "Administrative", "Maintenance", "Screen", "Treadmill",
                "Prophetic", "Legacy", "Schrodinger", "Artifact", "Exposition", "Padding",
            }
            known_returning = set(oa_cfg.get("knownReturningNames", []))
            vol_name_counts: dict[int, Counter[str]] = {}
            for cp in sorted(ch_dir.glob(ch_glob)):
                v = detect_volume(cp.name, cfg)
                cbody = cp.read_text(encoding="utf-8").split("## Continuity Delta")[0]
                cnt = vol_name_counts.setdefault(v, Counter())
                for tok in re.findall(r"\b([A-Z][a-z]{3,14})\b", cbody):
                    if tok not in vn_ascii_stop:
                        cnt[tok] += 1
            for fp in outline_files:
                m_ov = re.search(r"q(\d+)-", fp.name.lower())
                if not m_ov:
                    continue
                ov = int(m_ov.group(1))
                if ov <= 1:
                    continue
                otext = fp.read_text(encoding="utf-8")
                outline_names = {
                    tok for tok in re.findall(r"\b([A-Z][a-z]{3,14})\b", otext)
                    if tok not in vn_ascii_stop and tok not in known_returning
                }
                for nm in sorted(outline_names):
                    for pv, pcnt in vol_name_counts.items():
                        if pv < ov and 1 <= pcnt.get(nm, 0) <= 2:
                            warnings.append(
                                f"[G14 · Trùng tên NPC xuyên Quyển? ({fp.name})] Tên '{nm}' trong dàn khung Q{ov} từng xuất hiện thoáng qua ({pcnt[nm]} lần) ở Q{pv} — kiểm tra tránh trùng tên NPC quần chúng!"
                            )

    return errors, warnings, len(outline_files)


def _extract_md_section(lines: list[str], heading_re: str, stop_re: str = r"^#{2,4}\s+|^---\s*$") -> str:
    out: list[str] = []
    capturing = False
    for ln in lines:
        if not capturing:
            if re.match(heading_re, ln, flags=re.I):
                capturing = True
                out.append(ln)
        else:
            if re.match(stop_re, ln):
                break
            out.append(ln)
    return "\n".join(out).strip()


def _extract_active_triggers(l_lines: list[str]) -> tuple[str, list[dict[str, str]]]:
    """Trích Bảng Trigger Phe Phái (### 3B) từ Sổ Cái và danh sách các mã đang OPEN."""
    sec = _extract_md_section(l_lines, r"^###\s+3B\.\s+Bảng\s+Trigger")
    if not sec:
        return "", []
    active: list[dict[str, str]] = []
    for ln in sec.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 5:
            continue
        if all(re.match(r"^:?-{1,}:?$", c) for c in cells):
            continue
        code_raw = re.sub(r"[*`]", "", cells[0]).strip()
        if not code_raw or code_raw.lower() in ("mã", "ma", "id", "#"):
            continue
        status_raw = re.sub(r"[*`]", "", cells[4]).strip().upper()
        if "OPEN" in status_raw:
            active.append({
                "code": code_raw,
                "faction": re.sub(r"[*`]", "", cells[1]).strip(),
                "trigger": re.sub(r"[*`]", "", cells[2]).strip(),
                "consequence": re.sub(r"[*`]", "", cells[3]).strip(),
                "status": "OPEN",
            })
    return sec, active


def _get_synced_max_chapter(project_dir: Path, cfg: dict[str, Any]) -> int:
    """Đọc số chương lớn nhất đã đồng bộ trong tien-do.json (tránh báo giả G13 Trigger lên chương lịch sử)."""
    prog_path = project_dir / cfg["paths"].get("progressJson", "tien-do.json")
    if not prog_path.exists():
        return 0
    try:
        data = json.loads(prog_path.read_text(encoding="utf-8"))
        chs = data.get("chapters", [])
        nums: list[int] = []
        for c in chs:
            if not isinstance(c, dict):
                continue
            raw_num = c.get("number") if c.get("number") is not None else c.get("ch")
            if raw_num is not None and str(raw_num).isdigit():
                nums.append(int(raw_num))
            elif c.get("file"):
                nums.append(detect_chapter_num(Path(str(c["file"])).name, cfg))
        return max(nums) if nums else 0
    except (json.JSONDecodeError, AttributeError, ValueError):
        return 0


def _extract_char_tokens(name_cell: str) -> list[str]:
    """Trích các từ khóa tên nhân vật (bỏ chức danh/tuổi/ngoặc) để đối chiếu vào beat."""
    cleaned = re.sub(r"\([^)]*\)", " ", name_cell)
    cleaned = re.sub(r"[*`“”\"'·•—–/]", " ", cleaned)
    stop = {
        "cha", "xứ", "hồng", "y", "lão", "ông", "bà", "cô", "cậu", "anh", "chị",
        "thầy", "bác", "quản", "đốc", "đếm", "chuông", "chính", "xuyên", "truyện",
        "và", "hoặc", "tại", "khu", "nhóm", "đầu", "mối", "vai", "tên",
    }
    parts = [p.strip() for p in re.split(r"[\s,&]+", cleaned) if len(p.strip()) >= 3]
    tokens: list[str] = []
    for p in parts:
        pl = p.lower()
        if pl in stop or p.isdigit():
            continue
        if p[0].isupper():
            tokens.append(p)
    return tokens


def _find_outline_beat(
    project_dir: Path, target_num: int, target_vol: int
) -> tuple[Path | None, str, str, str, str, str, str]:
    """Tìm đúng beat Chương N trong dan-khung-*.md.
    Trả về: (outline_path, arc_header_rules, chang_heading, chapter_title, pov_hint, beat_block, next_stop_title).
    """
    candidates = sorted(project_dir.glob("dan-khung-*.md"))
    # Ưu tiên dàn khung khớp Quyển mục tiêu, sau đó mới nhất về cuối
    vol_pref = [p for p in candidates if f"q{target_vol}-" in p.name.lower()]
    ordered = list(reversed(vol_pref)) + [p for p in reversed(candidates) if p not in vol_pref]

    ch_start_re = re.compile(
        rf"^\s*(?:{target_num}\.\s+|[-*]\s+|###\s+)\*\*Chương\s+{target_num}\b(.*)$",
        flags=re.I,
    )
    ch_h3_re = re.compile(rf"^###\s+Chương\s+{target_num}\b(.*)$", flags=re.I)
    any_ch_re = re.compile(r"^\s*(?:\d+\.\s+|[-*]\s+|###\s+)\*\*Chương\s+(\d+)\b|^###\s+Chương\s+(\d+)\b", flags=re.I)

    for fp in ordered:
        flines = fp.read_text(encoding="utf-8").splitlines()
        # Trích gọn khối kỷ luật đầu Hồi (từ đầu file đến dòng `---` hoặc `## ` đầu tiên)
        header_lines: list[str] = []
        for hln in flines[:25]:
            if re.match(r"^---\s*$|^##\s+", hln):
                break
            if hln.strip():
                header_lines.append(hln)
        arc_header_rules = "\n".join(header_lines).strip()

        cur_chang = ""
        for i, ln in enumerate(flines):
            if re.match(r"^##\s+", ln):
                cur_chang = ln.strip()
            m = ch_start_re.match(ln) or ch_h3_re.match(ln)
            if not m:
                continue
            block = [ln]
            next_stop = ""
            for j in range(i + 1, len(flines)):
                nxt = flines[j]
                m_any = any_ch_re.match(nxt)
                if m_any:
                    nxt_num = int(m_any.group(1) or m_any.group(2))
                    if nxt_num != target_num:
                        next_stop = re.sub(r"[*`]", "", nxt.strip())[:120]
                        break
                if re.match(r"^##\s+|^---\s*$", nxt):
                    break
                block.append(nxt)

            header_plain = re.sub(r"[*`]", "", ln)
            m_title = re.search(rf"Chương\s+{target_num}\s*[—–:\-]\s*([^\(\n]+)", header_plain, flags=re.I)
            ch_title = m_title.group(1).strip() if m_title else f"Chương {target_num}"
            m_pov = re.search(r"POV:\s*([^·\)\n]+)", header_plain, flags=re.I)
            pov_hint = m_pov.group(1).strip() if m_pov else ""
            return fp, arc_header_rules, cur_chang, ch_title, pov_hint, "\n".join(block).strip(), next_stop

    return None, "", "", f"Chương {target_num}", "", "", ""


def _extract_archive_callbacks(
    project_dir: Path,
    beat_text: str,
    latest_ch_num: int,
    matched_hot_names: list[str] | None = None,
    max_snippets: int = 5,
) -> list[str]:
    """Quét tham chiếu chương cũ (Ch. N) hoặc NPC/thực thể đã chuyển sang kho lạnh `luu-tru/*.md`."""
    archive_dir = project_dir / "luu-tru"
    if not archive_dir.exists() or not beat_text.strip():
        return []
    refs = sorted({int(m) for m in re.findall(r"(?i)\bCh\.\s*(\d+)\b", beat_text) if int(m) < max(1, latest_ch_num - 2)})
    hot_lower = {n.lower() for n in (matched_hot_names or [])}
    # Trích cụm tên riêng viết hoa trong **...** hoặc *...* không có trong Sổ Cái Nóng
    # Bỏ qua chuỗi bắt đầu bằng chữ thường/số và bỏ qua cụm trùng từ khóa chung
    raw_spans = re.findall(r"\*\*([^*\n]{2,40})\*\*|(?<!\*)\*([^*\n]{2,32})\*(?!\*)", beat_text)
    bold_entities = [re.sub(r"[`()]", "", (a or b)).strip() for a, b in raw_spans if (a or b)]
    entity_keys: list[str] = []
    skip_words = {
        "beats", "pov", "đã viết", "tháng", "chương", "quyển", "hồi", "chặng",
    }
    for ent in bold_entities:
        el = ent.lower()
        # Chỉ giữ tên riêng có chữ cái đầu viết hoa và ít nhất 1 chữ cái
        if (
            len(ent) < 3
            or not ent[0].isupper()
            or el in skip_words
            or any(el.startswith(p) for p in ("tháng ", "chương ", "quyển ", "hồi ", "mùa "))
            or any(el in h or h in el for h in hot_lower)
        ):
            continue
        if ent not in entity_keys:
            entity_keys.append(ent)

    if not refs and not entity_keys:
        return []

    snippets: list[str] = []
    seen: set[str] = set()
    for fp in sorted(archive_dir.glob("*.md")):
        for ln in fp.read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if not s or s.startswith("#") or re.match(r"^\|[\s:\-|]+\|$", s):
                continue
            tag = ""
            for r in refs:
                if re.search(rf"(?i)\bCh\.\s*{r}\b|\|\s*\*\*?{r}\*\*?\s*\|", s):
                    tag = f"Ch. {r}"
                    break
            if not tag:
                for ek in entity_keys:
                    # Ưu tiên khớp dòng bảng nhân vật lưu trữ hoặc dòng mốc sự kiện
                    if re.search(rf"(?i)\b{re.escape(ek)}\b", s) and (s.startswith("|") or s.startswith("-")):
                        tag = ek
                        break
            if tag:
                key = f"{fp.name}:{s[:70]}"
                if key not in seen:
                    seen.add(key)
                    snippets.append(f"- `luu-tru/{fp.name}` ({tag}): {s[:360]}")
                    if len(snippets) >= max_snippets:
                        return snippets
    return snippets


def _trim_keep_tail(text: str, max_chars: int, keep_head: int = 90) -> str:
    """Nén chuỗi dài kiểu lịch sử tích lũy: giữ đầu (tên/đặc điểm cố định) + đuôi (trạng thái mới nhất)."""
    s = text.strip()
    if len(s) <= max_chars:
        return s
    head_len = min(keep_head, max(40, max_chars // 3))
    tail_len = max(60, max_chars - head_len - 5)
    return f"{s[:head_len].rstrip()} [...] {s[-tail_len:].lstrip()}"


def _compact_md_table(
    sec: str,
    max_cell_chars: int = 220,
    last_col_max: int = 320,
    drop_closed_rows: bool = False,
) -> str:
    """Nén các ô bảng Markdown quá dài trong Sổ Cái mà vẫn giữ 100% tên, đặc điểm gốc và trạng thái cuối."""
    out_lines: list[str] = []
    for ln in sec.splitlines():
        if not ln.startswith("|"):
            out_lines.append(ln)
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(re.match(r"^:?-{1,}:?$", c) for c in cells):
            out_lines.append(ln)
            continue
        if any(h in cells[0].lower() for h in ("#", "tên", "nhân vật", "hạng mục", "giao kèo", "mã", "chương", "khái niệm")):
            out_lines.append(ln)
            continue
        if drop_closed_rows and re.search(r"\bCLOSED\b|ĐÃ\s*ĐÓNG", ln, flags=re.I):
            continue
        new_cells: list[str] = []
        last_idx = len(cells) - 1
        for idx, c in enumerate(cells):
            if idx == last_idx:
                new_cells.append(_trim_keep_tail(c, last_col_max, keep_head=80))
            elif idx <= 1:
                new_cells.append(_trim_keep_tail(c, min(180, max_cell_chars), keep_head=120))
            else:
                new_cells.append(_trim_keep_tail(c, max_cell_chars, keep_head=90))
        out_lines.append("| " + " | ".join(new_cells) + " |")
    return "\n".join(out_lines)


def _compact_bullets_block(sec: str, max_line_chars: int = 300, max_total_chars: int = 2800) -> str:
    """Nén khối danh sách dài (Kỷ luật đầu Hồi, Watchlist) theo ngân sách ký tự."""
    out_lines: list[str] = []
    used = 0
    for ln in sec.splitlines():
        s = ln.rstrip()
        if not s:
            out_lines.append("")
            continue
        if s.startswith("#"):
            out_lines.append(s)
            used += len(s)
            continue
        compacted = _trim_keep_tail(s, max_line_chars, keep_head=min(180, max_line_chars - 80)) if len(s) > max_line_chars else s
        if used + len(compacted) > max_total_chars and out_lines:
            out_lines.append("*(…đã nén bớt chi tiết lịch sử để giữ ngữ cảnh mỏng O(1); xem bản đầy đủ bằng `--full-pack`.)*")
            break
        out_lines.append(compacted)
        used += len(compacted)
    return "\n".join(out_lines)


def _compact_prev_delta(delta: str, max_total_chars: int = 2400) -> str:
    """Nén Continuity Delta chương trước: luôn giữ đủ Thời gian, Kiểm toán Trigger và Điểm dừng."""
    if len(delta) <= max_total_chars:
        return delta
    out_lines: list[str] = []
    used = 0
    for ln in delta.splitlines():
        s = ln.rstrip()
        if not s:
            continue
        is_key = bool(re.search(r"(?i)thời gian|kiểm toán trigger|điểm dừng", s))
        cap = 550 if is_key else 260
        compacted = _trim_keep_tail(s, cap, keep_head=140) if len(s) > cap else s
        if not is_key and used + len(compacted) > max_total_chars:
            continue
        out_lines.append(compacted)
        used += len(compacted)
    return "\n".join(out_lines)


def _compact_lore_tracker(sec: str) -> str:
    """Nén Bảng 5 Reader-Facing Lore Tracker thành 1 danh sách gọn các khái niệm đã giới thiệu (✅)."""
    introduced: list[str] = []
    pending: list[str] = []
    for ln in sec.splitlines():
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 2 or all(re.match(r"^:?-{1,}:?$", c) for c in cells):
            continue
        if any(h in cells[0].lower() for h in ("#", "khái niệm", "thuật ngữ", "hạng mục")):
            continue
        name = re.sub(r"[*`]", "", cells[1] if len(cells) >= 3 and re.match(r"^\*?\*?\d+\*?\*?$", cells[0]) else cells[0]).strip()
        if not name:
            continue
        if "✅" in ln:
            introduced.append(name)
        else:
            pending.append(name)
    if not introduced and not pending:
        return _compact_md_table(sec, max_cell_chars=140, last_col_max=160)
    res = ["### VI. Bảng 5 — Khái Niệm Đã Giới Thiệu (One-Time Exposition)"]
    if introduced:
        res.append("- **Đã giới thiệu (`✅` — chỉ gọi tên, CẤM định nghĩa lại):** " + "; ".join(introduced) + ".")
    if pending:
        res.append("- **Chưa mở trên trang:** " + "; ".join(pending[:15]) + ".")
    return "\n".join(res)


def build_context_pack_data(
    project_dir: Path,
    cfg: dict[str, Any],
    all_disk_chapters: list[Path],
    target_num: int | None = None,
    tail_words: int = 320,
    slim: bool = True,
) -> dict[str, Any]:
    """Xây gói Ngữ Cảnh Phẫu Thuật O(1) (mặc định chế độ Slim V3; bật `slim=False` cho full dump)."""
    lines: list[str] = []
    lines.append(f"# O(1) SURGICAL CONTEXT PACK — {cfg['novelTitle']} (0-Token Pre-Write Brief)")
    lines.append("")

    latest_ch_num = 0
    target_vol = 1
    prev_file = ""
    prev_delta_text = ""
    if all_disk_chapters:
        latest = all_disk_chapters[-1]
        prev_file = f"{cfg['paths'].get('chaptersDir', 'chuong')}/{latest.name}"
        latest_ch_num = detect_chapter_num(latest.name, cfg)
        target_vol = detect_volume(latest.name, cfg)

    next_num = target_num if target_num is not None else (latest_ch_num + 1 if latest_ch_num > 0 else 1)
    ch_dir_name = cfg["paths"].get("chaptersDir", "chuong")
    target_file = f"{ch_dir_name}/q{target_vol}-c{next_num:02d}.md"

    # 1. Beat chương sắp viết từ dan-khung-*.md (kèm kỷ luật đầu Hồi để giữ trọn tầm nhìn Showrunner)
    outline_path, arc_header_rules, chang_heading, target_title, target_pov, beat_block, next_stop = _find_outline_beat(
        project_dir, next_num, target_vol
    )

    lines.append(f"## 1. Mục tiêu chương sắp viết: `Chương {next_num}: {target_title}` → `{target_file}`")
    lines.append("")
    if outline_path and beat_block:
        lines.append(f"- **Nguồn dàn khung:** `{outline_path.name}` · {chang_heading or '(đầu Hồi)'}")
        if target_pov:
            lines.append(f"- **POV chỉ định:** {target_pov}")
        lines.append("")
        lines.append(beat_block)
        if next_stop:
            lines.append("")
            lines.append(f"> **ĐIỂM DỪNG CỨNG:** Dừng ngay cuối beat Chương {next_num}. **CẤM viết lấn sang:** {next_stop}")
        if arc_header_rules:
            lines.append("")
            lines.append("### Kỷ luật khóa cứng của Hồi đang mở")
            # Bỏ dòng H1 đầu tiên để tránh trùng tiêu đề
            arc_body_text = "\n".join(ln for ln in arc_header_rules.splitlines() if not ln.startswith("# "))
            if slim:
                arc_body_text = _compact_bullets_block(arc_body_text, max_line_chars=260, max_total_chars=1800)
            lines.append(arc_body_text)
    else:
        lines.append(f"*(Không tìm thấy beat Chương {next_num} trong `dan-khung-*.md` — dùng dàn ý người dùng cung cấp.)*")
    lines.append("")

    # 2. Đuôi chương liền trước + Continuity Delta
    if all_disk_chapters:
        latest = all_disk_chapters[-1]
        raw = latest.read_text(encoding="utf-8")
        title, body, delta = split_chapter(raw)
        prev_delta_text = delta.strip()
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
        lines.append(f"## 2. Chương liền trước: `{latest.name}` — {title} ({len(words)} chữ)")
        lines.append("")
        lines.append(f"### Đoạn cuối nối mạch (~{acc} chữ · trọn đoạn)")
        lines.append(tail_snippet)
        lines.append("")
        lines.append("### Continuity Delta cuối chương")
        lines.append((_compact_prev_delta(prev_delta_text) if slim else prev_delta_text) or "(chưa có)")
        lines.append("")

    # Văn bản đối chiếu để lọc phẫu thuật nhân vật: ưu tiên beat + POV chương sắp viết
    # (chỉ fallback sang Continuity Delta nếu chương chưa có beat trong dàn khung)
    match_haystack = f"{beat_block}\n{target_pov}" if beat_block.strip() else f"{target_pov}\n{prev_delta_text}"
    matched_char_names: list[str] = []

    # 3. Ảnh chụp Sổ Cái Nóng (Tồn kho · Giao kèo · Bảng Trigger · 3 mốc Timeline · Nhân vật liên quan · Bản đồ · Watchlist)
    ledger_name = cfg["paths"].get("ledgerFile", "so-cai-nhat-quan.md")
    ledger_path = project_dir / ledger_name
    active_triggers: list[dict[str, str]] = []
    if ledger_path.exists():
        ltext = ledger_path.read_text(encoding="utf-8")
        l_lines = ltext.splitlines()
        max_l = cfg["ledger"].get("maxLines", 260)
        lines.append(f"## 3. Ảnh chụp Sổ Cái Nóng (`{ledger_name}` · {len(l_lines)}/{max_l} dòng)")
        lines.append("")

        for h_re, drop_c in [
            (r"^###\s+2\.\s+Sổ Tồn Kho", False),
            (r"^###\s+3\.\s+Sổ Giao Kèo", True),
        ]:
            sec = _extract_md_section(l_lines, h_re)
            if sec:
                if slim:
                    sec = _compact_md_table(sec, max_cell_chars=170, last_col_max=250, drop_closed_rows=drop_c)
                lines.append(sec)
                lines.append("")

        trig_sec, active_triggers = _extract_active_triggers(l_lines)
        if active_triggers and trig_sec:
            if slim:
                trig_sec = _compact_md_table(trig_sec, max_cell_chars=260, last_col_max=260, drop_closed_rows=True)
            lines.append(trig_sec)
            code_list = ", ".join(f"`{t['code']}`" for t in active_triggers)
            lines.append(
                f"> 🚨 **BẮT BUỘC KIỂM TOÁN PHE NGOÀI KHUNG (Event-Driven Trigger Gate):** Hiện có **{len(active_triggers)}** Trigger đang `OPEN` ({code_list}). "
                "Nếu diễn biến chương chạm *Điều kiện nổ*, phe đó **BẮT BUỘC kích hoạt** tạo ma sát/cái giá thật (cấm tàng hình, cấm lối thoát phụ chưa từng gieo). "
                "Cuối chương bắt buộc ghi dòng `- Kiểm toán Trigger:` trong `Continuity Delta` chốt từng mã (`KÍCH HOẠT` / `CHƯA CHẠM TRIGGER` / `HỦY`)."
            )
            lines.append("")

        # Timeline Hồi đang mở: 3 mốc gần nhất
        tl_heads = [ln for ln in l_lines if re.match(r"^####\s+[A-Z]\.\s+Dòng Thời Gian", ln, flags=re.I)]
        tl_sec = _extract_md_section(l_lines, re.escape(tl_heads[-1]), stop_re=r"^---\s*$|^#{2,4}\s+") if tl_heads else ""
        if tl_sec:
            tl_lines = [ln for ln in tl_sec.splitlines() if ln.strip()]
            table_rows = [ln for ln in tl_lines if ln.startswith("|")]
            bullet_rows = [ln for ln in tl_lines if re.match(r"^\s*[-*]\s+", ln)]
            if table_rows:
                header = table_rows[:2]
                recent = table_rows[-3:] if len(table_rows) > 5 else table_rows[2:]
                block = header + recent
            else:
                block = bullet_rows[-3:]
            if block:
                lines.append(f"### 3 mốc Timeline gần nhất ({tl_lines[0].lstrip('#').strip()[:80]})")
                if slim:
                    block = [_trim_keep_tail(b, 360, keep_head=120) if not b.startswith("| :") else b for b in block]
                lines.extend(block)
                lines.append("")

        # Lọc phẫu thuật Bảng 1 (Nhóm A + Nhóm B): chỉ lấy các nhân vật xuất hiện trong beat / delta
        b1_sec = _extract_md_section(l_lines, r"^##\s+II\.\s+Bảng\s+1", stop_re=r"^---\s*$|^##\s+III\.")
        if b1_sec:
            b1_lines = b1_sec.splitlines()
            selected_tables: list[str] = []
            cur_sub_header: list[str] = []
            cur_sub_rows: list[str] = []
            first_group_row_seen = False

            def _flush_sub() -> None:
                if cur_sub_rows:
                    selected_tables.extend(cur_sub_header)
                    selected_tables.extend(cur_sub_rows)
                    selected_tables.append("")

            for ln in b1_lines:
                if ln.startswith("### "):
                    _flush_sub()
                    cur_sub_header = [ln]
                    cur_sub_rows = []
                elif ln.startswith("|"):
                    cells = [c.strip() for c in ln.strip("|").split("|")]
                    if len(cur_sub_header) <= 2 and (
                        all(re.match(r"^:?-{1,}:?$", c) for c in cells)
                        or any(h in cells[0].lower() for h in ("#", "tên", "nhân vật"))
                    ):
                        cur_sub_header.append(ln)
                        continue
                    name_cell = cells[1] if len(cells) >= 3 and re.match(r"^\*?\*?\d+\*?\*?$", cells[0]) else cells[0]
                    tokens = _extract_char_tokens(name_cell)
                    is_main_row = not first_group_row_seen
                    first_group_row_seen = True
                    hit = is_main_row or any(
                        re.search(rf"(?i)\b{re.escape(tok)}\b", match_haystack) for tok in tokens
                    )
                    if hit:
                        cur_sub_rows.append(ln)
                        clean_nm = re.sub(r"[*`]", "", name_cell).split("(")[0].strip()
                        if clean_nm and clean_nm not in matched_char_names:
                            matched_char_names.append(clean_nm)
            _flush_sub()
            if selected_tables:
                lines.append(f"### Nhân vật xuất hiện trong Chương {next_num} (Lọc phẫu thuật từ Bảng 1)")
                tbl_text = "\n".join(selected_tables)
                if slim:
                    tbl_text = _compact_md_table(tbl_text, max_cell_chars=180, last_col_max=280)
                lines.append(tbl_text)

        # Bản đồ không gian (nếu gọn < 35 dòng)
        map_sec = _extract_md_section(l_lines, r"^##\s+IV\.\s+Bảng\s+3", stop_re=r"^---\s*$|^##\s+V\.")
        if map_sec and len(map_sec.splitlines()) <= 35:
            lines.append(re.sub(r"^##\s+", "### ", map_sec, count=1))
            lines.append("")

        # Sổ Phục Bút & Khẩu Súng Chekhov (Bảng 4 — giữ tầm nhìn đường dài chống rớt phục bút)
        fs_sec = _extract_md_section(l_lines, r"^##\s+V\.\s+Bảng\s+4", stop_re=r"^---\s*$|^##\s+VI\.")
        if fs_sec and len(fs_sec.splitlines()) <= 30:
            fs_sec = re.sub(r"^##\s+", "### ", fs_sec, count=1)
            if slim:
                fs_sec = _compact_md_table(fs_sec, max_cell_chars=130, last_col_max=200, drop_closed_rows=True)
            lines.append(fs_sec)
            lines.append("")

        # Bảng 5 Reader-Facing Lore Tracker (chống định nghĩa lại khái niệm Loại 1 đã giới thiệu)
        lore_tracker_sec = _extract_md_section(l_lines, r"^##\s+VI\.\s+Bảng\s+5", stop_re=r"^---\s*$|^##\s+VII\.")
        if lore_tracker_sec and len(lore_tracker_sec.splitlines()) <= 25:
            if slim:
                lines.append(_compact_lore_tracker(lore_tracker_sec))
            else:
                lines.append(re.sub(r"^##\s+", "### ", lore_tracker_sec, count=1))
                lines.append("> ⚠️ **One-Time Exposition:** Mọi khái niệm đã đánh dấu `✅` ở bảng trên đã được giải thích ở các chương trước — **chỉ gọi tên và dùng, CẤM đứng lại định nghĩa lại**.")
            lines.append("")

        # Bảng 6 Continuity Watchlist
        wl_sec = _extract_md_section(l_lines, r"^##\s+.*(?:Bảng\s+6|Watchlist)", stop_re=r"^---\s*$|^##\s+")
        if wl_sec:
            wl_sec = re.sub(r"^##\s+", "### ", wl_sec, count=1)
            if slim:
                wl_sec = _compact_bullets_block(wl_sec, max_line_chars=260, max_total_chars=2600)
            lines.append(wl_sec)
            lines.append("")

    # Danh sách thuật ngữ khóa theo Quyển (dùng chung cho guard Voice Sample + Mục 5)
    lore_vol = cfg.get("loreLeaksByVolume", {}).get(str(target_vol), [])
    lore_terms = [
        (x["term"] if isinstance(x, dict) else str(x)) for x in lore_vol
    ]

    # 4. Khóa Giọng (Voice Sample) & Xưng Hô từ story-bible.md (thay vì đọc nguyên 71 KB)
    sb_path = project_dir / "story-bible.md"
    if sb_path.exists():
        sb_lines = sb_path.read_text(encoding="utf-8").splitlines()
        voice_sec = _extract_md_section(sb_lines, r"^##\s+2\.\s+Đoạn\s+Văn\s+Mẫu", stop_re=r"^---\s*$|^##\s+3\.")
        pron_sec = _extract_md_section(sb_lines, r"^##\s+5\.\s+Bảng\s+Khóa\s+Nhân\s+Vật", stop_re=r"^---\s*$|^##\s+6\.")
        if voice_sec or pron_sec:
            lines.append("## 4. Khóa Giọng & Quy Tắc Xưng Hô (Trích phẫu thuật từ `story-bible.md`)")
            lines.append("")
            if voice_sec:
                lines.append(re.sub(r"^##\s+", "### ", voice_sec, count=1))
                # Lớp bảo vệ chiều sâu: cảnh báo nếu Voice Sample bộ nào đó lỡ chứa thuật ngữ khóa của Quyển hiện tại
                leaked_in_sample = [
                    t for t in lore_terms if re.search(rf"(?i)\b{re.escape(t)}\b", voice_sec)
                ]
                if leaked_in_sample:
                    lines.append(
                        f"> ⚠️ **Lưu ý bảo vệ Lore Quyển {target_vol}:** Chỉ học nhịp câu/giọng văn từ đoạn mẫu trên; "
                        f"**KHÔNG** lặp các thuật ngữ đang khóa: {', '.join(f'`{t}`' for t in leaked_in_sample)}."
                    )
                lines.append("")
            if pron_sec:
                p_rows: list[str] = []
                for ln in pron_sec.splitlines():
                    if not ln.startswith("|"):
                        continue
                    cells = [c.strip() for c in ln.strip("|").split("|")]
                    if len(cells) < 2 or all(re.match(r"^:?-{1,}:?$", c) for c in cells):
                        continue
                    if "nhân vật" in cells[0].lower():
                        continue
                    tokens = _extract_char_tokens(cells[0])
                    if any(re.search(rf"(?i)\b{re.escape(tok)}\b", match_haystack) for tok in tokens):
                        # Giữ gọn: Nhân vật | Tầm hiểu biết | Quy tắc xưng hô
                        if len(cells) >= 5:
                            p_rows.append(f"| {cells[0]} | {cells[3]} | {cells[4]} |")
                        else:
                            p_rows.append(ln)
                if p_rows:
                    lines.append("### Khóa Xưng Hô & Tầng Hiểu Biết (chỉ nhân vật trong cảnh)")
                    lines.append("| Nhân vật | Tầm hiểu biết | Quy tắc xưng hô |")
                    lines.append("| :--- | :--- | :--- |")
                    lines.extend(p_rows)
                    lines.append("")

    # 5. Khóa Cổng Kiểm Định (từ novel-audit.config.json) + Callback Kho Lạnh
    min_w = cfg.get("length", {}).get("minWords", 2400)
    max_w = cfg.get("length", {}).get("maxWords", 3500)
    soft_max_w = cfg.get("length", {}).get("softMaxWords")
    ts_cfg = cfg.get("timestampDiscipline") or cfg.get("style", {})
    lines.append("## 5. Ràng Buộc Kỹ Thuật Tự Động (từ `novel-audit.config.json`)")
    lines.append("")
    if soft_max_w and int(soft_max_w) < int(max_w):
        # Mục tiêu viết giữ ở softMaxWords; maxWords chỉ là trần chấp nhận của cổng G1 (không cắt gọt khi lố trong trần)
        lines.append(
            f"- **Độ dài:** mục tiêu `{min_w}–{soft_max_w}` chữ (thân chương + H1, chưa tính Continuity Delta) — "
            f"không cần cố viết dài; trần chấp nhận `{max_w}` chữ."
        )
    else:
        lines.append(f"- **Độ dài chuẩn:** `{min_w}–{max_w}` chữ (thân chương + H1, chưa tính Continuity Delta).")
    lines.append(f"- **Tiêu đề H1:** `# Chương {next_num}: <Tên 3–6 chữ, không &, không spoil>`")
    lines.append(
        f"- **Khóa ngày–giờ:** `maxDialogueCalendarDates={ts_cfg.get('maxDialogueCalendarDates', 0)}` · "
        f"`maxBodyCalendarDates={ts_cfg.get('maxBodyCalendarDates', 1)}` · "
        f"`maxExactMinuteClocks={ts_cfg.get('maxExactMinuteClocks', 1)}`."
    )
    if lore_terms:
        lines.append(f"- **Cấm rò rỉ Lore Loại 2 (Quyển {target_vol}):** " + ", ".join(f"`{t}`" for t in lore_terms[:30]))
    lines.append("")

    callbacks = _extract_archive_callbacks(
        project_dir, beat_block, latest_ch_num, matched_hot_names=matched_char_names
    )
    if callbacks:
        lines.append("## 6. Callback Kho Lạnh Tự Động (`luu-tru/`)")
        lines.append("")
        lines.extend(callbacks)
        lines.append("")

    # 7. Dòng trạng thái Dashboard hiện tại (chỉ đọc meta của tien-do.json) để viết lại `giaiDoan` qua --meta-json
    cur_giai_doan = ""
    cur_moc = ""
    prog_path = project_dir / cfg["paths"].get("progressJson", "tien-do.json")
    if prog_path.exists():
        try:
            prog_meta = json.loads(prog_path.read_text(encoding="utf-8")).get("meta", {})
            cur_giai_doan = str(prog_meta.get("giaiDoan") or "")
            cur_moc = str(prog_meta.get("mocNienBieu") or "")
        except (json.JSONDecodeError, AttributeError):
            pass
    if cur_giai_doan or cur_moc:
        lines.append("## 7. Dòng Trạng Thái Dashboard Hiện Tại (viết lại qua `sync-novel-chapter.py --meta-json` sau khi viết)")
        lines.append("")
        if cur_giai_doan:
            lines.append(f"- **giaiDoan:** {_trim_keep_tail(cur_giai_doan, 420, keep_head=220) if slim else cur_giai_doan}")
        if cur_moc:
            lines.append(f"- **mocNienBieu:** {_trim_keep_tail(cur_moc, 300, keep_head=140) if slim else cur_moc}")
        lines.append(
            "- Chương mới: viết lại `giaiDoan` (khoảng Ch., Chặng/Hồi, câu tóm tắt) giữ đúng văn phong trên; "
            "bộ đếm `Tổng N chương · X chữ` script tự đếm lại."
        )
        lines.append("")

    brief_md = "\n".join(lines).rstrip() + "\n"
    # Tiếng Việt UTF-8 thực tế ~3.8 bytes/token trên tokenizer hiện đại
    est_tokens = round(len(brief_md.encode("utf-8")) / 3.8)
    is_multi_faction_combat = bool(
        re.search(
            r"(?i)\[COMBAT\s+ĐA\s+PHE\]|hỗn\s+chiến\s+(?:đa\s+phe|\d+\s+phe)|ba\s+phe|bốn\s+phe|đa\s+phe",
            beat_block,
        )
    )
    return {
        "novelTitle": cfg["novelTitle"],
        "targetVolume": target_vol,
        "targetChapter": next_num,
        "targetTitle": target_title,
        "targetPov": target_pov or "(xem beat)",
        "targetFile": target_file,
        "prevChapterFile": prev_file,
        "outlineFile": outline_path.name if outline_path else None,
        "changHeading": chang_heading,
        "matchedCharacters": matched_char_names,
        "activeTriggers": active_triggers,
        "isMultiFactionCombat": is_multi_faction_combat,
        "currentGiaiDoan": cur_giai_doan,
        "currentMocNienBieu": cur_moc,
        "estimatedTokens": est_tokens,
        "briefBytes": len(brief_md.encode("utf-8")),
        "briefMarkdown": brief_md,
    }


def build_context_pack(
    project_dir: Path,
    cfg: dict[str, Any],
    all_disk_chapters: list[Path],
    target_num: int | None = None,
    tail_words: int = 320,
    slim: bool = True,
) -> str:
    """Xuất gói Ngữ Cảnh Nóng O(1) (0 LLM token) sẵn sàng nạp trước khi viết chương mới."""
    return build_context_pack_data(
        project_dir, cfg, all_disk_chapters, target_num=target_num, tail_words=tail_words, slim=slim
    )["briefMarkdown"]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Universal Novel Quality & O(1) Continuity Engine v2.0 (0 token LLM)"
    )
    parser.add_argument(
        "--project",
        type=Path,
        default=None,
        help="Thư mục dự án tiểu thuyết (vd: novels/01-ten-bo; bỏ trống nếu novels/ chỉ có 1 bộ)",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--chapter", help="Kiểm tra 1 file chương (vd: q1-c32.md hoặc đường dẫn đầy đủ)")
    mode.add_argument("--latest", action="store_true", help="Kiểm tra chương mới nhất (kèm đối chiếu Ch. N-1)")
    mode.add_argument("--all", action="store_true", help="Kiểm tra toàn bộ kho chương + Timeline + Tồn kho + Sync + Dàn khung")
    mode.add_argument("--sync-check", action="store_true", help="Chỉ chạy kiểm tra đồng bộ chuong/ ↔ tien-do.json ↔ Sổ Cái")
    mode.add_argument("--audit-outline", action="store_true", help="Chạy Cổng 14 kiểm toán dàn khung tương lai (dan-khung-*.md & lo-trinh-cac-arc.md)")
    mode.add_argument("--context-pack", action="store_true", help="Xuất gói Ngữ Cảnh Nóng O(1) cho chương tiếp theo")
    mode.add_argument("--init-config", action="store_true", help="Tạo novel-audit.config.json mẫu cho bộ truyện mới")

    parser.add_argument(
        "--preset",
        choices=["dark-fantasy-quy-bi", "co-trang-tien-hiep", "do-thi-viet-nam", "trinh-tham-kinh-di", "sci-fi", "generic"],
        default="generic",
        help="Thể loại preset khi chạy --init-config",
    )
    parser.add_argument("--title", default=None, help="Tên bộ truyện khi chạy --init-config")
    parser.add_argument(
        "--scaffold",
        action="store_true",
        help="Khi dùng cùng --init-config: tạo luôn khung chuong/, luu-tru/, so-cai-nhat-quan.md và tien-do.json chuẩn O(1)",
    )
    parser.add_argument("--force", action="store_true", help="Ghi đè novel-audit.config.json nếu đã tồn tại")
    parser.add_argument("--volume", type=int, default=None, help="Ép số Quyển (1..N) cho bộ lọc Lore Loại 2")
    parser.add_argument("--allow-high-tier", action="store_true", help="Cho phép đại từ 'ngươi' ở cảnh Bán Thần / Cận Thần")
    parser.add_argument("--check-triggers", action="store_true", help="Bắt buộc kiểm G13 Trigger Đa Phe kể cả trên chương đã đồng bộ")
    parser.add_argument("--next-chapter", type=int, default=None, help="Chỉ định số chương sắp viết cho --context-pack (mặc định: chương mới nhất + 1)")
    parser.add_argument("--tail-words", type=int, default=320, help="Số chữ đuôi chương N-1 trích vào --context-pack (mặc định: 320)")
    parser.add_argument("--full-pack", action="store_true", help="Xuất --context-pack bản đầy đủ chưa nén (mặc định bật chế độ Slim V3)")
    parser.add_argument("--stats", action="store_true", help="In thêm bảng thống kê nhịp văn, thoại & nạng từ")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Xuất kết quả dạng JSON chuẩn")
    args = parser.parse_args()

    proj_dir = resolve_project_dir(args.project, for_init=args.init_config)

    # Mode: --init-config
    if args.init_config:
        proj_dir.mkdir(parents=True, exist_ok=True)
        out_cfg = proj_dir / CONFIG_FILENAME
        if out_cfg.exists() and not args.force:
            print(f"ERROR: {out_cfg} đã tồn tại (thêm --force để ghi đè).")
            return 1
        title = args.title or proj_dir.name
        cfg_data = build_preset_config(args.preset, novel_title=title)
        out_cfg.write_text(json.dumps(cfg_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"OK: Đã khởi tạo {out_cfg} (preset: {args.preset} · truyện: 《{title}》)")
        if args.scaffold:
            (proj_dir / cfg_data["paths"]["chaptersDir"]).mkdir(parents=True, exist_ok=True)
            (proj_dir / "luu-tru").mkdir(parents=True, exist_ok=True)
            copied_tpls: list[str] = []
            if TEMPLATES_DIR.is_dir():
                tpl_map = {
                    "thiet-lap-co-ban.md": "thiet-lap-co-ban.md",
                    "story-bible.md": "story-bible.md",
                    "so-cai-nhat-quan.md": cfg_data["paths"]["ledgerFile"],
                    "ho-so-nhan-vat.md": "ho-so-nhan-vat.md",
                    "he-thong-suc-manh.md": "he-thong-suc-manh.md",
                    "he-thong-the-luc.md": "he-thong-the-luc.md",
                    "lo-trinh-cac-arc.md": "lo-trinh-cac-arc.md",
                    "dan-khung-hoi.md": "dan-khung-q1-hoi1.md",
                }
                for src_name, dst_name in tpl_map.items():
                    src_f = TEMPLATES_DIR / src_name
                    dst_f = proj_dir / dst_name
                    if src_f.exists() and (not dst_f.exists() or args.force):
                        content = src_f.read_text(encoding="utf-8").replace("<Tên Truyện>", title)
                        dst_f.write_text(content, encoding="utf-8")
                        copied_tpls.append(dst_name)
            ledger_p = proj_dir / cfg_data["paths"]["ledgerFile"]
            if not ledger_p.exists():
                ledger_tpl = (
                    f"# Sổ Cái Nhất Quán & Dựng Hình — 《{title}》 (O(1) Hot Ledger)\n\n"
                    "> Giữ file này dưới `260` dòng. Khi khép 1 Hồi (25–35 chương), dời bảng chi tiết sang `luu-tru/`.\n\n"
                    "## II. Bảng 1 — Nhân Vật Chủ Chốt (Model Sheet)\n\n"
                    "| # | Nhân vật & Tuổi | Ngoại hình & Vết sẹo cố định (trái/phải) | Trang phục & Đạo cụ | Trạng thái hiện tại |\n"
                    "| :-: | :--- | :--- | :--- | :--- |\n\n"
                    "## III. Bảng 2 — Tồn Kho, Giao Kèo & Dòng Thời Gian\n\n"
                    "### 2. Sổ Tồn Kho Chính Xác\n\n"
                    "| Hạng mục | Số lượng ban đầu | Biến động | **Số dư hiện tại** |\n"
                    "| :--- | :---: | :--- | :--- |\n\n"
                    "### 3. Sổ Giao Kèo, Lời Hứa & Đồng Hồ Đang Mở (*Active Deals & Clocks*)\n\n"
                    "| # | Giao kèo / Đồng hồ | Các bên & Chiều nghĩa vụ (Ai đưa / Ai lo gì) | Mốc gieo | Hạn chót / Trạng thái |\n"
                    "| :-: | :--- | :--- | :---: | :--- |\n\n"
                    "### 3B. Bảng Trigger Phe Phái Đang Mở (*Active Faction Traps & Off-Screen Triggers*)\n\n"
                    "| Mã | Phe & Bố trí | Điều kiện nổ (*Trigger*) | Tác động bắt buộc (*Consequence*) | Trạng thái |\n"
                    "| :-: | :--- | :--- | :--- | :-: |\n\n"
                    "#### B. Dòng Thời Gian Chi Tiết Hồi 1 Đang Mở\n\n"
                    "| Chương | Tên chương | Mốc ngày & giờ kết | Địa điểm kết | Biến cố cốt lõi |\n"
                    "| :---: | :--- | :--- | :--- | :--- |\n"
                )
                ledger_p.write_text(ledger_tpl, encoding="utf-8")
                copied_tpls.append(ledger_p.name)
            prog_p = proj_dir / cfg_data["paths"]["progressJson"]
            if not prog_p.exists() or args.force:
                prog_tpl = {
                    "meta": {
                        "tenTruyen": title,
                        "tacGia": "",
                        "giaiDoan": "Khởi tạo dự án · Tổng 0 chương · 0 chữ",
                        "quyenHienTai": 1,
                        "chuongDaViet": 0,
                        "mucTieuChuMoiChuong": cfg_data["length"]["minWords"],
                    },
                    "volumes": [{"id": "Q1", "ten": "Quyển 1", "trangThai": "dang-viet", "chuongDaViet": 0}],
                    "chapters": [],
                }
                prog_p.write_text(json.dumps(prog_tpl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            tpl_summary = f", {len(copied_tpls)} file mẫu" if copied_tpls else ""
            print(f"OK: Đã dựng khung O(1) hoàn chỉnh (chuong/, luu-tru/, {prog_p.name}{tpl_summary})")
        return 0

    if not proj_dir.exists():
        print(f"ERROR: Không tìm thấy thư mục dự án: {proj_dir}")
        return 1

    cfg, cfg_path = load_config(proj_dir)
    ch_dir = proj_dir / cfg["paths"].get("chaptersDir", "chuong")
    glob_pat = cfg["paths"].get("chapterGlob", "q*-c*.md")
    all_ch = sorted(ch_dir.glob(glob_pat), key=lambda p: chapter_sort_key(p, cfg)) if ch_dir.exists() else []

    # Mode: --context-pack
    if args.context_pack:
        pack_data = build_context_pack_data(
            proj_dir, cfg, all_ch, target_num=args.next_chapter, tail_words=args.tail_words, slim=not args.full_pack
        )
        if args.as_json:
            print(json.dumps(pack_data, ensure_ascii=False, indent=2))
        else:
            print(pack_data["briefMarkdown"])
        return 0

    # Mode: --audit-outline only
    if args.audit_outline:
        o_errs, o_warns, o_cnt = run_outline_audit(proj_dir, cfg)
        if args.as_json:
            print(json.dumps({
                "project": cfg["novelTitle"],
                "outlineFilesChecked": o_cnt,
                "errors": o_errs,
                "warnings": o_warns,
            }, ensure_ascii=False, indent=2))
        else:
            print(f"[OUTLINE] 《{cfg['novelTitle']}》 · Quét {o_cnt} tệp dàn khung/lộ trình — {len(o_errs)} lỗi · {len(o_warns)} cảnh báo")
            for e in o_errs:
                print(f"   ERR:  {e}")
            for w in o_warns:
                print(f"   WARN: {w}")
            if not o_errs and not o_warns:
                print("   OK: Toàn bộ dàn khung tương lai sạch mâu thuẫn khóa cứng!")
        return 1 if o_errs else 0

    # Mode: --sync-check only
    if args.sync_check:
        s_errs, s_warns = run_sync_check(proj_dir, cfg, all_ch)
        l_lines, l_max, l_warn = check_hot_ledger_size(proj_dir, cfg)
        if l_warn:
            s_warns.append(l_warn)
        if args.as_json:
            print(json.dumps({
                "project": cfg["novelTitle"],
                "chaptersOnDisk": len(all_ch),
                "ledger": {"lines": l_lines, "maxLines": l_max},
                "errors": s_errs,
                "warnings": s_warns,
            }, ensure_ascii=False, indent=2))
        else:
            print(f"[SYNC] 《{cfg['novelTitle']}》 · {len(all_ch)} chương trên đĩa · Sổ Cái {l_lines}/{l_max} dòng")
            for e in s_errs:
                print(f"   ERR:  {e}")
            for w in s_warns:
                print(f"   WARN: {w}")
            if not s_errs and not s_warns:
                print("   OK: Đồng bộ 100% giữa chuong/*.md, tien-do.json và Sổ Cái Nóng!")
        return 1 if s_errs else 0

    # Resolve chapter targets
    if args.all:
        targets = all_ch
    elif args.latest:
        if not all_ch:
            print("ERROR: Không tìm thấy file chương nào trong", ch_dir)
            return 1
        targets = [all_ch[-1]]
    else:
        p = Path(args.chapter)
        if not p.exists():
            p = ch_dir / args.chapter
        if not p.exists():
            print("ERROR: Không tìm thấy file:", args.chapter)
            return 1
        targets = [p]

    # Map index in all_ch to peek Ch. N-1 for inter-chapter Timeline & Resource checks even in --latest / --chapter
    pos_map = {p.resolve(): i for i, p in enumerate(all_ch)}
    exempt_files = set(cfg["length"].get("exemptFiles", []))
    max_day = int(cfg["worldRules"].get("maxDayPerMonth", 31))
    synced_max_ch = _get_synced_max_chapter(proj_dir, cfg)
    ledger_p_for_trig = proj_dir / cfg["paths"].get("ledgerFile", "so-cai-nhat-quan.md")
    open_triggers: list[dict[str, str]] = []
    if ledger_p_for_trig.exists():
        _, open_triggers = _extract_active_triggers(ledger_p_for_trig.read_text(encoding="utf-8").splitlines())

    results: list[dict[str, Any]] = []
    total_errors = 0
    total_warnings = 0
    total_words = 0
    prev_delta_cache: str | None = None
    prev_date_cache: tuple[int, int, int, int] | None = None

    for ch_path in targets:
        if args.all:
            p_delta = prev_delta_cache
            p_date = prev_date_cache
        else:
            p_delta = None
            p_date = None
            idx = pos_map.get(ch_path.resolve())
            if idx is not None and idx > 0:
                prev_raw = all_ch[idx - 1].read_text(encoding="utf-8")
                _, _, p_delta = split_chapter(prev_raw)
                p_date = extract_delta_date(p_delta, max_day=max_day)

        check_len = not (args.all and ch_path.name in exempt_files)
        ch_num_cur = detect_chapter_num(ch_path.name, cfg)
        trig_for_ch = (
            open_triggers
            if (open_triggers and (args.check_triggers or (not args.all and ch_num_cur > synced_max_ch)))
            else None
        )
        res = audit_chapter(
            ch_path,
            cfg,
            volume=args.volume,
            allow_high_tier=args.allow_high_tier,
            check_length=check_len,
            prev_delta=p_delta,
            prev_date=p_date,
            active_triggers=trig_for_ch,
        )
        results.append(res)
        total_errors += len(res["errors"])
        total_warnings += len(res["warnings"])
        total_words += res["wordsWithH1"]
        prev_delta_cache = res["delta"]
        if res["date"]:
            prev_date_cache = res["date"]

    ledger_lines, ledger_max, ledger_warn = check_hot_ledger_size(proj_dir, cfg)
    sync_errs: list[str] = []
    sync_warns: list[str] = []
    outline_errs: list[str] = []
    outline_warns: list[str] = []
    outline_cnt = 0
    if args.all:
        sync_errs, sync_warns = run_sync_check(proj_dir, cfg, all_ch)
        outline_errs, outline_warns, outline_cnt = run_outline_audit(proj_dir, cfg)
        total_errors += len(sync_errs) + len(outline_errs)
        total_warnings += len(sync_warns) + len(outline_warns)

    milestone_due = False
    if args.latest and results:
        cnum = results[-1]["chapter"]
        m_list = cfg.get("outlineAudit", {}).get("milestoneChapters", [])
        if (m_list and cnum in m_list) or (not m_list and cnum > 0 and cnum % 8 == 0):
            milestone_due = True

    if args.as_json:
        payload = {
            "engineVersion": "2.1",
            "novelTitle": cfg["novelTitle"],
            "configFile": str(cfg_path) if cfg_path else None,
            "summary": {
                "chaptersAudited": len(results),
                "totalWords": total_words,
                "errors": total_errors,
                "warnings": total_warnings,
            },
            "ledger": {"lines": ledger_lines, "maxLines": ledger_max, "warning": ledger_warn},
            "sync": {"errors": sync_errs, "warnings": sync_warns},
            "outline": {"filesChecked": outline_cnt, "errors": outline_errs, "warnings": outline_warns},
            "forwardAuditDue": milestone_due,
            "chapters": [
                {
                    "file": r["file"],
                    "title": r["title"],
                    "wordsWithH1": r["wordsWithH1"],
                    "wordsBody": r["wordsBody"],
                    "errors": r["errors"],
                    "warnings": r["warnings"],
                    "stats": r["stats"],
                }
                for r in results
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if total_errors > 0 else 0

    # Pretty console report
    cfg_note = cfg_path.name if cfg_path else "preset mặc định (chưa có novel-audit.config.json)"
    print(f"=== AUDIT ENGINE v2.1 · 《{cfg['novelTitle']}》 · {cfg_note} ===")
    for r in results:
        status = "PASS" if not r["errors"] else "FAIL"
        if len(results) == 1 or r["errors"] or r["warnings"]:
            print(f"[{status}] {r['file']} ({r['wordsWithH1']} chữ) — {len(r['errors'])} lỗi · {len(r['warnings'])} cảnh báo")
            for e in r["errors"]:
                print(f"   ERR:  {e}")
            for w in r["warnings"]:
                print(f"   WARN: {w}")

    if ledger_warn:
        print(f"[LEDGER] {ledger_warn}")
    else:
        print(f"[LEDGER] {cfg['paths'].get('ledgerFile', 'so-cai-nhat-quan.md')}: {ledger_lines}/{ledger_max} dòng (OK · O(1))")

    if args.all:
        if sync_errs or sync_warns:
            print(f"[SYNC] {len(sync_errs)} lỗi · {len(sync_warns)} cảnh báo")
            for e in sync_errs:
                print(f"   ERR:  {e}")
            for w in sync_warns:
                print(f"   WARN: {w}")
        else:
            print(f"[SYNC] chuong/*.md ↔ {cfg['paths'].get('progressJson', 'tien-do.json')}: Đồng bộ 100% (OK)")
        if outline_errs or outline_warns:
            print(f"[OUTLINE] Quét {outline_cnt} tệp dàn khung: {len(outline_errs)} lỗi · {len(outline_warns)} cảnh báo")
            for e in outline_errs:
                print(f"   ERR:  {e}")
            for w in outline_warns:
                print(f"   WARN: {w}")
        else:
            print(f"[OUTLINE] Cổng 14 ({outline_cnt} tệp dàn khung/lộ trình): Sạch mâu thuẫn khóa cứng (OK)")

    if milestone_due:
        print(
            f"[FORWARD AUDIT DUE] Đã chạm mốc kết Chặng tại Chương {results[-1]['chapter']} — "
            "BẮT BUỘC chạy Kiểm Toán Tương Lai 5 trục (Giao kèo/Thuốc · Tuổi/Nhịp thời gian · Động cơ đi/ở · Vật tư chiến đấu · Đáp án phục bút) "
            "và đồng bộ ngược `dan-khung-*.md` trước khi viết Chặng tiếp theo!"
        )

    if args.stats and results:
        avg_w = round(sum(r["wordsBody"] for r in results) / len(results))
        min_r = min(results, key=lambda r: r["wordsBody"])
        max_r = max(results, key=lambda r: r["wordsBody"])
        avg_dlg = round(sum(r["stats"]["dialogueRatioPct"] for r in results) / len(results), 1)
        crutch_tot: Counter[str] = Counter()
        for r in results:
            crutch_tot.update(r["stats"]["crutchHits"])
        print("\n--- THỐNG KÊ NHỊP VĂN & CHẤT LƯỢNG ---")
        print(f"  Độ dài nội dung: TB {avg_w} chữ · Ngắn nhất {min_r['file']} ({min_r['wordsBody']}) · Dài nhất {max_r['file']} ({max_r['wordsBody']})")
        print(f"  Tỉ lệ thoại TB:  {avg_dlg}% toàn văn")
        if crutch_tot:
            top_c = ", ".join(f"'{k}': {v}" for k, v in crutch_tot.most_common(5))
            print(f"  Nạng từ xuất hiện: {top_c}")

    print(
        f"\nTỔNG KẾT: {len(results)} chương · {total_words:,} chữ · {total_errors} LỖI CỨNG · {total_warnings} CẢNH BÁO".replace(
            ",", "."
        )
    )
    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
