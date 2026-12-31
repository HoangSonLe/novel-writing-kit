"""V3.4 Multi-Backend Full-Original Blind Fresh Rewrite Pipeline + PA1 Opus Dialogue Polish (Standalone Novel Writing Kit · 0 `flash`).

Kiến trúc V3.4 (tương thích ngược 100% V3.3 · hỗ trợ đa model native & CLI, PA1 chuốt thoại Opus + Diff-Guard Gemini High & fallback tự động):
  - Hỗ trợ trộn **model native trên Antigravity** (Gemini / Claude native nếu tài khoản bật) lẫn **CLI cục bộ**
    (**Claude Code** `claude -p` và **Codex CLI** `codex exec`) trong cùng 1 lệnh `run_workflow`.
  - **Pha B.2 MỚI (PA1 Chuốt Thoại · mặc định BẬT khi Pha B không do Opus viết, tự tắt ở `combo2`):**
    Khóa cứng span `“...”` (0% trộn giọng văn kể) → **Claude Opus** chuốt riêng thoại đời thực →
    **Gemini Neon (High) Diff-Guard** soát diff `old → claude` (`KEEP_CLAUDE | MERGE | KEEP_OLD` theo 3 lỗi cứng)
    ngay trước Pha B.5 Pre-Audit & Pha C.
  - Chuỗi fallback tự động (`fallback_backends`, mặc định `["antigravity"]`): nếu CLI chưa cài, chưa đăng nhập,
    đụng giới hạn 5 giờ hoặc timeout → tự lùi sang backend kế tiếp / Antigravity mà không gãy lô.
  - Cách ly an toàn: Pha A/B chạy CLI ngoài trong thư mục tạm trống & khóa toàn bộ tool (`--disallowedTools` /
    `--sandbox read-only`) để bảo đảm **100% mù bản cũ**; Pha C/D chụp bản sao giao dịch trước khi sửa, bảo vệ
    bất biến `src_path` và tự rollback `dest_path` khi gặp lỗi trước khi fallback.
  - Tự nối đuôi bản thử nghiệm (`use_dry_run_prev=True` khi `dry_run=True`): ưu tiên dùng `test-qX-c(N-1)-v3.md`
    nếu đã có để giữ cầu nối liền mạch.

Args:
  - project               : tên thư mục bộ truyện trong `novels/` hoặc đường dẫn (bỏ trống = tự chọn nếu chỉ có 1 bộ)
  - chapter_num           : int đơn lẻ (vd: 2)
  - chapters              : list[int] tùy chọn (vd: [2, 3, 4, 5])
  - preset                : lệnh tắt đa model tùy chọn:
                            * "combo1" ("combo 1"/"1"): Pha A Gemini High · Pha B inherit · Pha B.2 PA1 Opus thoại + Gemini High Diff-Guard · Pha C/D Claude Opus
                            * "combo2" ("combo 2"/"2"): Pha A Gemini High · Pha B Claude Opus (tự tắt Pha B.2) · Pha C/D inherit
                            * "combo3" ("combo 3"/"3"): 100% thuần Antigravity (0 CLI ngoài) — Pha A Gemini High · Pha B inherit · Pha B.2 PA1 Opus native + Diff-Guard · Pha C/D Opus native
  - no_cli                : bool (mặc định False — bật True để tắt hoàn toàn CLI ngoài trên mọi combo)
  - skip_dialogue_polish  : bool (mặc định False, tự True ở `combo2` — bật True để tắt Pha B.2 PA1)
  - skip_dialogue_guard   : bool (mặc định False — bật True để tắt Diff-Guard Gemini High)
  - dialogue_backend      : list/str (mặc định `["claude", "antigravity"]`, hoặc `["antigravity"]` khi `no_cli`/`combo3`)
  - dialogue_claude_model : str (mặc định `"opus"`)
  - dialogue_claude_effort: str (mặc định `"high"`)
  - dialogue_opus_ag_model: str (mặc định `"Claude Opus 5.5 (High)"`)
  - dialogue_guard_model  : str (mặc định `"Gemini Neon (High)"`)
  - opus_antigravity_model : tên hiển thị Opus native trên Antigravity (mặc định "Claude Opus 5.5 (High)")
  - dry_run             : bool (mặc định True — xuất vào `chuong/_thu-nghiem/test-qX-cNN-v3.md`)
  - use_dry_run_prev    : bool (mặc định = dry_run — ưu tiên nối từ `test-qX-c(N-1)-v3.md` nếu đã có)
  - use_cached_fact_sheet : bool (mặc định True — nếu có sẵn `chuong/_thu-nghiem/_fact-sheets/fs-qX-cNN.md` thì bỏ qua Pha A, 0 token!)
  - save_fact_sheet     : bool (mặc định = dry_run — tự lưu Fact Sheet Pha A vào `_fact-sheets/fs-qX-cNN.md`)
  - stop_after_write    : bool (mặc định False — dừng sau Pha B + Pre-Audit 14 cổng 0tk, bỏ qua Pha C/D)
  - extra_notes         : ghi chú bổ sung (tùy chọn)
  - writer_model        : "inherit" (mặc định — giữ model mạnh nhất; hỗ trợ truyền tên model native trên Antigravity)
  - extractor_model     : "inherit" (mặc định — trên Gemini Antigravity có thể truyền "Gemini Neon (High)")
  - auditor_model       : "inherit" (mặc định — có thể truyền tên model native khác họ trên Antigravity để soi chéo)
  - fixer_model         : mặc định = auditor_model
  - extractor_backend   : "antigravity" (mặc định) | "claude" | "codex" | chuỗi/list fallback
  - writer_backend      : "antigravity" (mặc định) | "claude" | "codex" | chuỗi/list fallback
  - auditor_backend     : "antigravity" (mặc định) | "claude" | "codex" | chuỗi/list fallback (vd: ["claude", "codex", "antigravity"])
  - fixer_backend       : mặc định = auditor_backend
  - fallback_backends   : list/chuỗi dự phòng nối đuôi (mặc định ["antigravity"])
  - claude_model        : model truyền vào `claude -p --model ...` (rỗng = mặc định CLI)
  - claude_effort       : mức effort truyền vào `claude -p --effort ...` (mặc định "xhigh" ở combo1/combo2)
  - codex_model         : model truyền vào `codex exec -m ...` (rỗng = mặc định CLI)
  - cli_timeout_seconds : int (mặc định 900 giây mỗi lượt CLI ngoài)
  - max_parallel        : int (mặc định 3 — số chương chạy song song mỗi đợt để tránh quota 429)
  - max_fix_rounds      : int (mặc định 1 — vòng dự phòng sau Pha C)
"""
from __future__ import annotations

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
from pathlib import Path

_args = args if "args" in globals() and isinstance(args, dict) else {}
WS_ROOT = Path(WORKSPACES[0]) if ("WORKSPACES" in globals() and WORKSPACES) else Path.cwd()
TOOLS_DIR = WS_ROOT / "tools"
AUDIT_PY = TOOLS_DIR / "audit-novel-chapter.py"
SYNC_PY = TOOLS_DIR / "sync-novel-chapter.py"
DIALOGUE_POLISH_PY = TOOLS_DIR / "polish-dialogue-hybrid.py"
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
USE_DRY_RUN_PREV = bool(_args.get("use_dry_run_prev", DRY_RUN))
USE_CACHED_FACT_SHEET = bool(_args.get("use_cached_fact_sheet", True))
SAVE_FACT_SHEET = bool(_args.get("save_fact_sheet", DRY_RUN))
STOP_AFTER_WRITE = bool(_args.get("stop_after_write", False))
NO_CLI = bool(_args.get("no_cli", False))
EXTRA_NOTES = str(_args.get("extra_notes") or "").strip()
OPUS_AG_MODEL = str(_args.get("opus_antigravity_model") or "Claude Opus 5.5 (High)").strip()

_PRESET_ALIASES = {
    "1": "combo1",
    "combo1": "combo1",
    "combo-1": "combo1",
    "combo_1": "combo1",
    "2": "combo2",
    "combo2": "combo2",
    "combo-2": "combo2",
    "combo_2": "combo2",
    "3": "combo3",
    "combo3": "combo3",
    "combo-3": "combo3",
    "combo_3": "combo3",
}
_raw_preset = re.sub(r"\s+", "", str(_args.get("preset") or "").strip().lower())
PRESET = _PRESET_ALIASES.get(_raw_preset, "")
if _raw_preset and not PRESET:
    raise ValueError(f"Preset không hợp lệ: '{_args.get('preset')}'. Hỗ trợ: combo1 (combo 1), combo2 (combo 2), combo3 (combo 3).")

_PRESET_DEFAULTS: dict[str, dict] = {
    "combo1": {
        "extractor_model": "Gemini Neon (High)",
        "writer_model": "inherit",
        "auditor_model": OPUS_AG_MODEL,
        "fixer_model": OPUS_AG_MODEL,
        "extractor_backend": ["antigravity", "antigravity-inherit"],
        "writer_backend": ["antigravity-inherit"],
        "auditor_backend": ["antigravity", "claude", "codex", "antigravity-inherit"],
        "fixer_backend": ["antigravity", "claude", "codex", "antigravity-inherit"],
        "claude_model": "opus",
        "claude_effort": "xhigh",
    },
    "combo2": {
        "extractor_model": "Gemini Neon (High)",
        "writer_model": OPUS_AG_MODEL,
        "auditor_model": "inherit",
        "fixer_model": "inherit",
        "extractor_backend": ["antigravity", "antigravity-inherit"],
        "writer_backend": ["antigravity", "claude", "antigravity-inherit"],
        "auditor_backend": ["antigravity-inherit"],
        "fixer_backend": ["antigravity-inherit"],
        "claude_model": "opus",
        "claude_effort": "xhigh",
    },
    "combo3": {
        "extractor_model": "Gemini Neon (High)",
        "writer_model": "inherit",
        "auditor_model": OPUS_AG_MODEL,
        "fixer_model": OPUS_AG_MODEL,
        "extractor_backend": ["antigravity", "antigravity-inherit"],
        "writer_backend": ["antigravity-inherit"],
        "auditor_backend": ["antigravity", "antigravity-inherit"],
        "fixer_backend": ["antigravity", "antigravity-inherit"],
        "claude_model": "",
    },
}
_pdef = _PRESET_DEFAULTS.get(PRESET, {})

WRITER_MODEL = str(_args.get("writer_model") or _pdef.get("writer_model") or "inherit")
EXTRACTOR_MODEL = str(_args.get("extractor_model") or _pdef.get("extractor_model") or "inherit")
AUDITOR_MODEL = str(_args.get("auditor_model") or _pdef.get("auditor_model") or "inherit")
FIXER_MODEL = str(_args.get("fixer_model") or _pdef.get("fixer_model") or AUDITOR_MODEL)
CLAUDE_MODEL = str(_args.get("claude_model") if _args.get("claude_model") is not None else _pdef.get("claude_model", "")).strip()
CLAUDE_EFFORT = str(_args.get("claude_effort") if _args.get("claude_effort") is not None else _pdef.get("claude_effort", "")).strip()
CODEX_MODEL = str(_args.get("codex_model") or "").strip()
CLI_TIMEOUT_S = max(60, int(_args.get("cli_timeout_seconds", 900)))
MAX_PARALLEL = max(1, int(_args.get("max_parallel", 3)))
MAX_FIX_ROUNDS = max(0, int(_args.get("max_fix_rounds", 1)))

_raw_skip_dp = _args.get("skip_dialogue_polish")
SKIP_DIALOGUE_POLISH = (PRESET == "combo2") if _raw_skip_dp is None else bool(_raw_skip_dp)
SKIP_DIALOGUE_GUARD = bool(_args.get("skip_dialogue_guard", False))
DIALOGUE_CLAUDE_MODEL = str(_args.get("dialogue_claude_model") or "opus").strip()
DIALOGUE_CLAUDE_EFFORT = str(_args.get("dialogue_claude_effort") or "high").strip()
DIALOGUE_OPUS_AG_MODEL = str(_args.get("dialogue_opus_ag_model") or "Claude Opus 5.5 (High)").strip()
DIALOGUE_GUARD_MODEL = str(_args.get("dialogue_guard_model") or "Gemini Neon (High)").strip()
_raw_dlg_be = _args.get("dialogue_backend")
if isinstance(_raw_dlg_be, (list, tuple)) and _raw_dlg_be:
    DIALOGUE_BACKEND_CHAIN = [str(x).strip().lower() for x in _raw_dlg_be if str(x).strip()]
elif isinstance(_raw_dlg_be, str) and _raw_dlg_be.strip():
    DIALOGUE_BACKEND_CHAIN = [x.strip().lower() for x in _raw_dlg_be.replace(",", " ").split() if x.strip()]
else:
    DIALOGUE_BACKEND_CHAIN = ["antigravity"] if (NO_CLI or PRESET == "combo3") else ["claude", "antigravity"]
if NO_CLI or PRESET == "combo3":
    DIALOGUE_BACKEND_CHAIN = [b for b in DIALOGUE_BACKEND_CHAIN if b != "claude"] or ["antigravity"]

_BACKEND_ALIASES = {
    "antigravity": "antigravity",
    "agy": "antigravity",
    "gemini": "antigravity",
    "native": "antigravity",
    "antigravity-inherit": "antigravity-inherit",
    "antigravity_inherit": "antigravity-inherit",
    "inherit": "antigravity-inherit",
    "gemini-inherit": "antigravity-inherit",
    "claude": "claude",
    "claude-code": "claude",
    "claude_code": "claude",
    "claudecode": "claude",
    "codex": "codex",
    "gpt": "codex",
    "openai": "codex",
}


def _parse_backend_list(raw_val, default: list[str]) -> list[str]:
    if raw_val is None or raw_val == "":
        items = list(default)
    elif isinstance(raw_val, (list, tuple)):
        items = [str(x).strip() for x in raw_val if str(x).strip()]
    else:
        items = [x.strip() for x in re.split(r"[,;\s>|]+", str(raw_val)) if x.strip()]
    out: list[str] = []
    for it in items:
        norm = _BACKEND_ALIASES.get(it.lower())
        if not norm:
            raise ValueError(f"Backend không hợp lệ: '{it}'. Hỗ trợ: antigravity/gemini, antigravity-inherit, claude, codex.")
        if norm not in out:
            out.append(norm)
    return out or list(default)


FALLBACK_BACKENDS = _parse_backend_list(_args.get("fallback_backends"), ["antigravity-inherit"])


def _build_backend_chain(raw_val, default_primary: list[str]) -> list[str]:
    chain = _parse_backend_list(raw_val, default_primary)
    for fb in FALLBACK_BACKENDS:
        if fb not in chain:
            chain.append(fb)
    if NO_CLI or PRESET == "combo3":
        chain = [b for b in chain if b not in ("claude", "codex")] or ["antigravity-inherit"]
    return chain


EXTRACTOR_CHAIN = _build_backend_chain(_args.get("extractor_backend"), _pdef.get("extractor_backend", ["antigravity"]))
WRITER_CHAIN = _build_backend_chain(_args.get("writer_backend"), _pdef.get("writer_backend", ["antigravity"]))
AUDITOR_CHAIN = _build_backend_chain(_args.get("auditor_backend"), _pdef.get("auditor_backend", ["antigravity"]))
FIXER_CHAIN = _build_backend_chain(
    _args.get("fixer_backend") if _args.get("fixer_backend") is not None else _args.get("auditor_backend"),
    _pdef.get("fixer_backend", AUDITOR_CHAIN),
)


def _resolve_cli_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    home = Path.home()
    appdata = Path(os.environ.get("APPDATA", ""))
    localapp = Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        appdata / "npm" / f"{name}.cmd",
        appdata / "npm" / name,
        home / ".local" / "bin" / f"{name}.exe",
        home / ".local" / "bin" / name,
        home / f".{name}" / "local" / f"{name}.exe",
        localapp / "Microsoft" / "WinGet" / "Links" / f"{name}.exe",
    ]
    for c in candidates:
        if c and c.is_file():
            return str(c)
    return None


def _strip_code_fences(text: str) -> str:
    s = text.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\r?\n(.*?)\r?\n```\s*$", s, flags=re.S)
    return m.group(1).strip() if m else s


def _extract_chapter_markdown(raw_out: str, expected_title: str) -> str:
    cleaned = _strip_code_fences(raw_out)
    m_h1 = re.search(r"(?m)^#\s+Chương\s+\d+.*$", cleaned) or re.search(r"(?m)^#\s+\S+.*$", cleaned)
    if m_h1:
        cleaned = cleaned[m_h1.start() :].strip()
    elif not cleaned.startswith("# "):
        cleaned = f"{expected_title}\n\n{cleaned}"
    cleaned, _ = _split_body_delta(cleaned)
    return cleaned.strip()


def _run_cli_sync(cmd: list[str], prompt_text: str, cwd: Path, timeout_s: int) -> tuple[int, str, str]:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        cmd,
        input=prompt_text,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_s,
        env=env,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


async def _run_claude_cli(prompt_text: str, *, mode: str, cwd: Path) -> str:
    bin_path = _resolve_cli_bin("claude")
    if not bin_path:
        raise FileNotFoundError("Không tìm thấy CLI `claude` trên PATH của user hiện tại.")

    def _exec_with_temp() -> tuple[int, str, str]:
        if mode in ("extract", "blind_write"):
            with tempfile.TemporaryDirectory(prefix="agy-claude-blind-") as td:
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
                if CLAUDE_MODEL:
                    cmd += ["--model", CLAUDE_MODEL]
                if CLAUDE_EFFORT:
                    cmd += ["--effort", CLAUDE_EFFORT]
                return _run_cli_sync(cmd, prompt_text, Path(td), CLI_TIMEOUT_S)

        cmd = [
            bin_path,
            "-p",
            "--tools",
            "Read,Edit",
            "--allowedTools",
            "Read,Edit",
            "--permission-mode",
            "dontAsk",
            "--no-session-persistence",
            "--output-format",
            "text",
        ]
        if CLAUDE_MODEL:
            cmd += ["--model", CLAUDE_MODEL]
        if CLAUDE_EFFORT:
            cmd += ["--effort", CLAUDE_EFFORT]
        return _run_cli_sync(cmd, prompt_text, cwd, CLI_TIMEOUT_S)

    rc, out, err = await asyncio.to_thread(_exec_with_temp)
    if rc != 0:
        detail = (err or out)[:320].replace("\n", " ")
        raise RuntimeError(f"claude CLI exit={rc}: {detail}")
    return out


async def _run_codex_cli(prompt_text: str, *, mode: str, cwd: Path) -> str:
    bin_path = _resolve_cli_bin("codex")
    if not bin_path:
        raise FileNotFoundError("Không tìm thấy CLI `codex` trên PATH của user hiện tại.")

    def _exec_with_temp() -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory(prefix="agy-codex-run-") as td:
            td_path = Path(td)
            out_file = td_path / "last_message.txt"
            sandbox = "read-only" if mode in ("extract", "blind_write") else "workspace-write"
            run_cwd = td_path if mode in ("extract", "blind_write") else cwd
            cmd = [
                bin_path,
                "exec",
                "--sandbox",
                sandbox,
                "--skip-git-repo-check",
                "-C",
                str(run_cwd),
                "-o",
                str(out_file),
            ]
            if CODEX_MODEL:
                cmd += ["-m", CODEX_MODEL]
            cmd.append("-")
            rc, out, err = _run_cli_sync(cmd, prompt_text, run_cwd, CLI_TIMEOUT_S)
            msg = out_file.read_text(encoding="utf-8", errors="replace").strip() if out_file.exists() else out
            return rc, msg, err

    rc, out, err = await asyncio.to_thread(_exec_with_temp)
    if rc != 0:
        detail = (err or out)[:320].replace("\n", " ")
        raise RuntimeError(f"codex CLI exit={rc}: {detail}")
    return out


async def _invoke_with_fallback(
    *,
    phase_label: str,
    mode: str,
    chain: list[str],
    ag_prompt: str,
    cli_prompt: str,
    ag_model: str,
    role_prefix: str,
    cwd: Path,
    dest_path: Path | None = None,
    src_path: Path | None = None,
    expected_title: str = "",
    min_words: int = 800,
    fallback_events: list[str] | None = None,
) -> tuple[str, str]:
    errors_seen: list[str] = []
    budget_exc = globals().get("BudgetExceeded")
    tried_ag_models: set[str] = set()

    for idx, backend in enumerate(chain):
        dest_backup: bytes | None = None
        src_backup: bytes | None = None
        if mode in ("diff_edit", "fix_edit"):
            if dest_path and dest_path.exists():
                dest_backup = dest_path.read_bytes()
            if src_path and src_path.exists():
                src_backup = src_path.read_bytes()

        try:
            if backend in ("antigravity", "antigravity-inherit"):
                m_try = "inherit" if backend == "antigravity-inherit" else ag_model
                if m_try in tried_ag_models:
                    continue
                tried_ag_models.add(m_try)
                res = str(await agent(
                    ag_prompt,
                    schema={"type": "string"},
                    role=f"{role_prefix} ({m_try})",
                    model=m_try,
                ))
                return res, f"antigravity:{m_try}"

            if backend == "claude":
                raw_out = await _run_claude_cli(cli_prompt, mode=mode, cwd=cwd)
                tag = f"claude:{CLAUDE_MODEL or 'default'}"
            elif backend == "codex":
                raw_out = await _run_codex_cli(cli_prompt, mode=mode, cwd=cwd)
                tag = f"codex:{CODEX_MODEL or 'default'}"
            else:
                raise ValueError(f"Unsupported backend: {backend}")

            if mode == "extract":
                cleaned = _strip_code_fences(raw_out)
                if len(cleaned) < 400:
                    raise RuntimeError(f"{tag} trả về Fact Sheet quá ngắn ({len(cleaned)} ký tự).")
                return cleaned, tag

            if mode == "blind_write":
                assert dest_path is not None
                chapter_md = _extract_chapter_markdown(raw_out, expected_title)
                w_cnt = len(chapter_md.split())
                if w_cnt < min_words:
                    raise RuntimeError(f"{tag} trả về bản viết quá ngắn ({w_cnt} < {min_words} chữ).")
                dest_path.write_text(chapter_md.rstrip() + "\n", encoding="utf-8")
                return f"Đã viết mới bằng {tag} ({w_cnt} chữ)", tag

            if mode in ("diff_edit", "fix_edit"):
                assert dest_path is not None
                if src_path and src_backup is not None and src_path.read_bytes() != src_backup:
                    src_path.write_bytes(src_backup)
                    log(f"[GUARD] {phase_label}: {tag} chạm vào file gốc `{src_path.name}` → đã tự khôi phục nguyên bản!")
                if not dest_path.exists():
                    raise RuntimeError(f"{tag} làm mất file đích `{dest_path}`.")
                after_txt = dest_path.read_text(encoding="utf-8")
                after_words = len(after_txt.split())
                prev_words = len(dest_backup.decode("utf-8", errors="replace").split()) if dest_backup else 0
                if "# " not in after_txt[:200] or after_words < max(800, int(prev_words * 0.5)):
                    raise RuntimeError(f"{tag} làm hỏng cấu trúc hoặc cắt cụt `{dest_path.name}` ({prev_words} → {after_words} chữ).")
                return (raw_out or f"Đã vá phẫu thuật bằng {tag}"), tag

            return raw_out, tag

        except Exception as exc:
            if budget_exc and isinstance(exc, budget_exc):
                raise
            if mode in ("diff_edit", "fix_edit"):
                if src_path and src_backup is not None and src_path.exists() and src_path.read_bytes() != src_backup:
                    src_path.write_bytes(src_backup)
                if dest_path and dest_backup is not None:
                    dest_path.write_bytes(dest_backup)
            err_msg = f"{backend} lỗi: {str(exc)[:180]}"
            errors_seen.append(err_msg)
            if idx < len(chain) - 1:
                next_be = chain[idx + 1]
                note = f"{phase_label}: {err_msg} → fallback sang `{next_be}`"
                log(f"[FALLBACK] {note}")
                if fallback_events is not None:
                    fallback_events.append(note)
            else:
                raise RuntimeError(f"{phase_label} thất bại trên mọi backend ({'; '.join(errors_seen)})") from exc

    raise RuntimeError(f"{phase_label}: chuỗi backend rỗng.")


def _load_audit_mod():
    spec = importlib.util.spec_from_file_location("audit_mod_v33_pub", str(AUDIT_PY))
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


async def _process_one_chapter(ch_num: int) -> dict:
    t0 = time.monotonic()
    if ch_num not in ch_by_num:
        raise RuntimeError(f"Không tìm thấy chương {ch_num} trong {ch_dir}")
    src_path = ch_by_num[ch_num]
    vol = audit_mod.detect_volume(src_path.name, cfg)
    raw_old = src_path.read_text(encoding="utf-8")
    old_body, old_delta = _split_body_delta(raw_old)
    old_title_line = next((ln.strip() for ln in old_body.splitlines() if ln.strip().startswith("# ")), f"# Chương {ch_num}")
    old_stats = _stylometric_snapshot(raw_old)

    prev_path = ch_by_num.get(ch_num - 1)
    if prev_path and USE_DRY_RUN_PREV:
        dry_prev = test_dir / f"test-{prev_path.stem}-v3.md"
        if dry_prev.exists():
            prev_path = dry_prev
    prev_ending = _last_n_paragraphs(prev_path.read_text(encoding="utf-8"), n=5) if prev_path else ""
    prev_source_rel = str(prev_path.relative_to(PROJ_DIR)) if prev_path else "(none)"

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
        lo_ex = max(3200, int(old_stats["words"] * 0.85))
        target_range = f"{lo_ex}–{old_stats['words']} chữ"
    else:
        lo = max(min_w, min(int(old_stats["words"] * 0.82), 2600))
        hi = min(soft_max_w, max(lo + 500, old_stats["words"]))
        target_range = f"{lo}–{hi} chữ"

    fallback_events: list[str] = []
    backends_used: dict[str, str] = {}

    extractor_common = f"""Bạn là Thư Ký Trích Xuất Dữ Kiện Canon cho bộ 《{cfg['novelTitle']}》.

Trả về duy nhất một **Blind Fact Sheet SIÊU CÔ ĐỌNG (`800–1.500` chữ, TỐI ĐA `<= 8 KB`)** bằng gạch đầu dòng sắc gọn (KHÔNG viết bài phân tích dài dòng, KHÔNG lặp ý, KHÔNG chép lại 5 đoạn Ch. {ch_num - 1}/{ch_num + 1}).

CẤM chép câu mô tả bản gốc (chỉ trích nguyên văn nếu là bài kinh, mật thư, hoặc 1–2 câu thoại/câu chửi đặc trưng làm nên linh hồn nhân vật).

Chia gọn đúng **5 mục**:
1. **Tiêu đề, POV, Mốc thời gian:** `{old_title_line}`, POV chính, cảnh cắt (nếu có).
2. **Sườn diễn biến từng cảnh (để Pha B tự do diễn xuất thoại & hành động tự nhiên):** Mỗi cảnh 3–6 gạch đầu dòng ngắn gọn gồm hành động, phát hiện, con số và **khóa thứ tự ai báo tin trước – ai chưa biết gì**.
3. **KHO CHI TIẾT LỚN BẮT BUỘC GIỮ (`MUST-KEEP BIG DETAILS`):** Hồi tưởng lớn, mặt nạ/khẩu khí đặc trưng nhân vật, ẩn dụ tâm lý đắt giá, tên tháng dân gian kèm ngoặc số tháng, chủng loại vũ khí/vật liệu/đồ dùng chính xác, đúng phép cộng số người trong đội, danh sách thực thể Loại 1 xuất hiện.
4. **Cầu nối Đầu Vào (Ch. {ch_num - 1}) & Đầu Ra (Ch. {ch_num + 1}) — tối đa 8 dòng:** Việc ĐÃ XONG ở cuối Ch. {ch_num - 1} (cấm lặp), tư thế/đồ cầm/vị trí/giao kèo/điều CHƯA được suy đoán ở cuối Ch. {ch_num}, VÀ **mọi TÊN RIÊNG nhân vật xuất hiện trong 5 đoạn đầu Ch. {ch_num + 1}** vốn đã có mặt trong Ch. {ch_num} (bắt buộc phải nhắc đúng tên trong Ch. {ch_num}!).
5. **KHÓA CẤM BỊA & RANH GIỚI TRI THỨC POV:** Ghi đậm **AI KHÔNG BIẾT TÊN THẬT / THÂN PHẬN / BÍ MẬT CỦA AI** (đặc biệt: nhân vật đang ẩn náu/bị giam KHÔNG được nghe tin đồn ngoài phố hay biết bí mật chỉ Main thấy!), cửa/chốt, tổng số đạn/tiền (phân biệt rõ tổng số vs dự phòng), vết sẹo trái–phải, đại từ theo tuổi (trẻ 12–14t gọi `con bé/cô bé`, cấm `Cô`), và từ hiện đại lạc thời còn sót cần tẩy sạch.

ĐẶC ĐIỂM BẤT BIẾN: {json.dumps(traits_summary, ensure_ascii=False)}
5 ĐOẠN CUỐI CHƯƠNG {ch_num - 1}:
{prev_ending or '(đây là Chương 1)'}
5 ĐOẠN ĐẦU CHƯƠNG {ch_num + 1}:
{next_opening or '(chương cuối hiện có)'}
"""
    extractor_ag_prompt = f"Đọc duy nhất `{src_path}` rồi thực hiện đúng hướng dẫn sau:\n\n{extractor_common}"
    extractor_cli_prompt = (
        f"{extractor_common}\n\n"
        f"---\n## TOÀN VĂN CHƯƠNG {ch_num} GỐC ĐỂ TRÍCH XUẤT (CHỈ TRẢ VỀ FACT SHEET, KHÔNG LỜI DẪN):\n"
        f"{raw_old}\n"
    )

    fact_sheet_path = test_dir / "_fact-sheets" / f"fs-{src_path.stem}.md"
    cached_fs = ""
    if USE_CACHED_FACT_SHEET and fact_sheet_path.is_file():
        _cand_fs = fact_sheet_path.read_text(encoding="utf-8").strip()
        if len(_cand_fs.encode("utf-8")) >= 900:
            cached_fs = _cand_fs

    if cached_fs:
        fact_sheet = cached_fs
        backends_used["extractor"] = f"cache:{fact_sheet_path.name}"
        fs_bytes = len(fact_sheet.encode("utf-8"))
        log(f"Ch.{ch_num} · Pha A SKIP (0 token — nạp cache `{fact_sheet_path.name}`, {fs_bytes:,} bytes · prev={prev_source_rel})")
    else:
        fact_sheet, backends_used["extractor"] = await _invoke_with_fallback(
            phase_label=f"Ch.{ch_num} Pha A",
            mode="extract",
            chain=EXTRACTOR_CHAIN,
            ag_prompt=extractor_ag_prompt,
            cli_prompt=extractor_cli_prompt,
            ag_model=EXTRACTOR_MODEL,
            role_prefix=f"Extractor Ch.{ch_num}",
            cwd=PROJ_DIR,
            fallback_events=fallback_events,
        )
        fs_bytes = len(fact_sheet.encode("utf-8"))
        if SAVE_FACT_SHEET and fs_bytes >= 900:
            fact_sheet_path.parent.mkdir(parents=True, exist_ok=True)
            fact_sheet_path.write_text(fact_sheet.rstrip() + "\n", encoding="utf-8")
        log(f"Ch.{ch_num} · Pha A xong ({fs_bytes:,} bytes · backend={backends_used['extractor']} · prev={prev_source_rel})")

    extra_blk = f"\n## GHI CHÚ BỔ SUNG\n{EXTRA_NOTES}\n" if EXTRA_NOTES else ""
    novelist_common = f"""Bạn là Tiểu Thuyết Gia Việt Nam đang **VIẾT MỚI HOÀN TOÀN TỪ ĐẦU** `{old_title_line}` của bộ 《{cfg['novelTitle']}》.

- **MÙ BẢN CŨ 100%:** TUYỆT ĐỐI KHÔNG đọc `{src_path}`, Sổ Cái hay cẩm nang. Chỉ viết từ Bản Lõi Nóng & Fact Sheet bên dưới.
- **TỰ DO DIỄN XUẤT THOẠI & HÀNH ĐỘNG TỰ NHIÊN:** Mạnh dạn viết đối thoại qua lại sống động, linh động như người thật; dệt đủ 100% Mục 3 (`MUST-KEEP BIG DETAILS`) và tôn trọng tuyệt đối Mục 4–5 (`CANON LOCKS`).
- **CẤM TÔ VẼ CẢNH ĐÃ QUA Ở CHƯƠNG TRƯỚC (*No Backstory Invention*):** Khi nhắc lại sự kiện đã diễn ra ở chương cũ (`Ch. N-2, N-3…`) mà Fact Sheet không ghi chi tiết địa điểm hay lời thoại cụ thể, CHỈ nhắc gọn đúng phạm vi Fact Sheet — TUYỆT ĐỐI KHÔNG tự bịa thêm bối cảnh/động tác/thoại kẻo mâu thuẫn chương trước!
- **GIỮ SẠCH NẠNG TỪ & TỪ LẠC THỜI:** Kìm `khẽ / gọn <= 6` lần/chương; tẩy sạch từ khoa học hiện đại lạc thời.
- **Độ dài mục tiêu (giữ trọn đất diễn, không cắt cụt):** `{target_range}` · **Tiêu đề:** `{old_title_line}`
- **Khóa đại từ kể & xưng hô (trẻ 12–14t gọi `con bé/cô bé`, CẤM gọi `Cô`):**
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
    novelist_ag_prompt = (
        f"{novelist_common}\n\n"
        f"Lưu toàn văn (KHÔNG cần viết `## Continuity Delta`) vào `{dest_path}` (`write_file`, `Overwrite=True`)."
    )
    novelist_cli_prompt = (
        f"{novelist_common}\n\n"
        f"YÊU CẦU ĐẦU RA: Trả về TRỰC TIẾP toàn văn chương bắt đầu bằng `{old_title_line}` "
        f"(KHÔNG lời mở đầu, KHÔNG lời kết báo cáo, KHÔNG bọc trong ```markdown, KHÔNG viết `## Continuity Delta`)."
    )

    _, backends_used["writer"] = await _invoke_with_fallback(
        phase_label=f"Ch.{ch_num} Pha B",
        mode="blind_write",
        chain=WRITER_CHAIN,
        ag_prompt=novelist_ag_prompt,
        cli_prompt=novelist_cli_prompt,
        ag_model=WRITER_MODEL,
        role_prefix=f"Blind Novelist Ch.{ch_num}",
        cwd=PROJ_DIR,
        dest_path=dest_path,
        expected_title=old_title_line,
        min_words=max(1000, int(min_w * 0.55)),
        fallback_events=fallback_events,
    )

    # Pha B.2: PA1 Chuốt Thoại riêng `“...”` (Claude Opus + Gemini High Diff-Guard, 0% trộn giọng kể)
    dialogue_polish_res: dict = {"status": "skipped", "reason": "skip_dialogue_polish"}
    if not SKIP_DIALOGUE_POLISH and DIALOGUE_POLISH_PY.is_file():
        spec_dp = importlib.util.spec_from_file_location("polish_dialogue_hybrid_kit_v34", str(DIALOGUE_POLISH_PY))
        dp_mod = importlib.util.module_from_spec(spec_dp)
        spec_dp.loader.exec_module(dp_mod)

        async def _dp_opus_runner(prompt_text: str) -> tuple[str, str]:
            errs_dp: list[str] = []
            for idx_b, be in enumerate(DIALOGUE_BACKEND_CHAIN):
                try:
                    if be in ("claude", "claude-code", "claude_code"):
                        out = await asyncio.to_thread(
                            dp_mod._call_claude_cli_sync,
                            prompt_text,
                            model=DIALOGUE_CLAUDE_MODEL,
                            effort=DIALOGUE_CLAUDE_EFFORT,
                            timeout_s=min(CLI_TIMEOUT_S, 420),
                        )
                        return out, f"claude:{DIALOGUE_CLAUDE_MODEL}({DIALOGUE_CLAUDE_EFFORT})"
                    if be in ("antigravity", "agy", "native"):
                        out = str(await agent(
                            prompt_text,
                            schema={"type": "string"},
                            role=f"Opus Dialogue Polish Ch.{ch_num} ({DIALOGUE_OPUS_AG_MODEL})",
                            model=DIALOGUE_OPUS_AG_MODEL,
                        ))
                        return out, f"antigravity:{DIALOGUE_OPUS_AG_MODEL}"
                except Exception as exc:
                    err_s = f"{be}: {str(exc)[:140]}"
                    errs_dp.append(err_s)
                    if idx_b < len(DIALOGUE_BACKEND_CHAIN) - 1:
                        note = f"Ch.{ch_num} Pha B.2 (Opus): {err_s} → fallback sang `{DIALOGUE_BACKEND_CHAIN[idx_b + 1]}`"
                        log(f"[FALLBACK] {note}")
                        fallback_events.append(note)
            raise RuntimeError("; ".join(errs_dp) or "Không có backend Opus hợp lệ.")

        async def _dp_guard_runner(prompt_text: str) -> tuple[str, str]:
            out = str(await agent(
                prompt_text,
                schema={"type": "string"},
                role=f"Dialogue Diff-Guard Ch.{ch_num} ({DIALOGUE_GUARD_MODEL})",
                model=DIALOGUE_GUARD_MODEL,
            ))
            return out, f"antigravity:{DIALOGUE_GUARD_MODEL}"

        try:
            dialogue_polish_res = await dp_mod.polish_chapter_dialogue_async(
                chapter_path=dest_path,
                proj_dir=PROJ_DIR,
                dry_run=False,
                skip_guard=SKIP_DIALOGUE_GUARD,
                opus_runner=_dp_opus_runner,
                guard_runner=None if SKIP_DIALOGUE_GUARD else _dp_guard_runner,
            )
            backends_used["dialogueOpus"] = str(dialogue_polish_res.get("opusBackend", "skipped"))
            backends_used["dialogueGuard"] = str(dialogue_polish_res.get("guardBackend", "skipped"))
            if dialogue_polish_res.get("status") == "completed":
                log(
                    f"Ch.{ch_num} · Pha B.2 PA1 xong ({backends_used['dialogueOpus']} + {backends_used['dialogueGuard']}): "
                    f"{dialogue_polish_res.get('applied', 0)}/{dialogue_polish_res.get('totalDialogues', 0)} thoại "
                    f"(Opus={dialogue_polish_res.get('keptClaude', 0)}, Lai={dialogue_polish_res.get('merged', 0)}, "
                    f"Gốc={dialogue_polish_res.get('keptOld', 0)})"
                )
        except Exception as exc:
            note = f"Ch.{ch_num} Pha B.2 PA1 lỗi ({str(exc)[:160]}) → giữ nguyên bản Pha B"
            log(f"[FALLBACK] {note}")
            fallback_events.append(note)
            dialogue_polish_res = {"status": "fallback_skipped", "error": str(exc)[:220]}
            backends_used["dialogueOpus"] = "fallback_skipped"
            backends_used["dialogueGuard"] = "skipped"
    else:
        backends_used["dialogueOpus"] = "skipped"
        backends_used["dialogueGuard"] = "skipped"

    cur_txt = dest_path.read_text(encoding="utf-8")
    cur_body, cur_delta = _split_body_delta(cur_txt)
    if old_delta and not cur_delta:
        dest_path.write_text(cur_body.rstrip() + "\n\n" + old_delta.strip() + "\n", encoding="utf-8")

    pre_audit = _audit_with_real_name(dest_path, src_path.name, vol)
    pre_errs = pre_audit.get("errors", [])
    pre_act_warns = [w for w in pre_audit.get("warnings", []) if ("[g4" in w.lower() or "[g8" in w.lower())]
    if STOP_AFTER_WRITE:
        backends_used["auditor"] = "skipped(stop_after_write)"
        new_stats = _stylometric_snapshot(dest_path.read_text(encoding="utf-8"))
        return {
            "chapter": ch_num,
            "outputFile": str(dest_path.relative_to(PROJ_DIR)),
            "prevSource": prev_source_rel,
            "preset": PRESET or "(custom/default)",
            "srcName": src_path.name,
            "stoppedAfterWrite": True,
            "elapsedSeconds": round(time.monotonic() - t0, 1),
            "factSheetBytes": fs_bytes,
            "backendsUsed": backends_used,
            "dialoguePolish": {k: v for k, v in dialogue_polish_res.items() if k not in ("changes", "rejectedDetails")},
            "fallbackEvents": fallback_events,
            "oldStats": old_stats,
            "newStats": new_stats,
            "canonDiffNote": "Đã dừng sau Pha B + Pre-Audit (stop_after_write=True) chờ Pha C ngoài.",
            "audit": {"wordsWithH1": pre_audit.get("wordsWithH1", 0), "errors": pre_errs, "warnings": pre_audit.get("warnings", []), "fixRounds": 0},
            "sync": None,
        }
    audit_pre_block = ""
    if pre_errs or pre_act_warns:
        audit_pre_block = (
            "\n4. **SỬA SẠCH LỖI 14 CỔNG TỰ ĐỘNG (gộp trong lượt này):**\n"
            f"   - Lỗi đỏ: {json.dumps(pre_errs, ensure_ascii=False)}\n"
            f"   - Cảnh báo G4/G8: {json.dumps(pre_act_warns, ensure_ascii=False)}\n"
        )

    diff_prompt = f"""Bạn là Biên Tập Viên Đối Chiếu Toàn Văn (Full-Original Surgical Diff Auditor).
Đọc **CHỈ 2 FILE NÀY** (tuyệt đối KHÔNG sửa `{src_path}`): bản mới (FILE DUY NHẤT ĐƯỢC SỬA) `{dest_path}` VÀ bản gốc (CHỈ ĐỌC) `{src_path}`.

LUẬT SẮT: **TUYỆT ĐỐI KHÔNG PHÁ VĂN PHONG, NHỊP ĐOẠN VÀ THOẠI SỐNG ĐỘNG CỦA `{dest_path}`!** Giữ nguyên `## Continuity Delta` cuối file. Chỉ vá phẫu thuật trực tiếp trên `{dest_path}`:
1. **Cấy trả CHI TIẾT LỚN / ĐẮT GIÁ bị rơi so với `{src_path}`:** hồi tưởng lớn, câu thoại/khẩu khí đặc trưng nhân vật, ẩn dụ tâm lý đắt giá, tên tháng dân gian kèm ngoặc số tháng, vật phẩm quan trọng — cấy bằng chính giọng văn linh động của `{dest_path}`.
2. **Chặn 100% lỗi Canon, POV Nhân Vật Phụ, Hồi Tưởng Chương Trước, Vật Lý & Nối Chương:**
   - Ranh giới tri thức POV (cả Main lẫn nhân vật phụ đang ẩn náu/bị giam — cấm nghe tin đồn ngoài phố hay biết bí mật chỉ Main thấy!).
   - *No Backstory Invention:* Cắt mọi bối cảnh/địa điểm/thoại tự bịa cho sự kiện đã xảy ra ở chương cũ không có trong `{src_path}`.
   - Mọi TÊN RIÊNG nhân vật xuất hiện trong 5 đoạn đầu `Ch. {ch_num + 1}` mà có mặt trong `{src_path}` BẮT BUỘC phải có trong `{dest_path}`.
   - Soát đúng tổng số đạn/tiền, chủng loại vũ khí/vật liệu/chốt cửa, mốc thời gian tương đối, lỗi vật lý; cắt đoạn diễn lặp cuối `Ch. {ch_num - 1}` và khớp 100% 5 đoạn đầu `Ch. {ch_num + 1}`.
3. **Ngữ pháp, Từ Lạc Thời & TTS:** câu trần thuật thiếu chủ ngữ, lệch đại từ kể theo tuổi (trẻ nhỏ cấm `Cô`), lật vai thoại phá POV, tẩy sạch từ khoa học hiện đại kể cả khi `{src_path}` còn sót, gọt bớt `khẽ/gọn` nếu `> 6` lần, `—`/`*`/`>`/`...` → `…`, từ lặp sát câu.
   - **Câu răn đời (bắt hết):** câu kể (không nằm trong thoại) thuộc một trong hai dạng: (1) câu nói đúc phát biểu quy luật chung, giọng châm ngôn hoặc ví von thành lẽ đời, tách khỏi cảnh vẫn đứng được (vd “Có những món nợ, trả bằng bạc không bao giờ đủ.”), kể cả khi là ý nghĩ nhân vật hay dùng làm lý lẽ; (2) người kể nói thẳng ra ý nghĩa của điều cảnh vừa diễn (vd “Bữa cơm ấy là lời xin lỗi mà cả nhà không ai chịu nói ra.”) → bỏ hẳn, hoặc thay bằng một ý nghĩ cụ thể của nhân vật POV về người, vật, việc trước mắt, hay bằng một hành động; câu là lý lẽ dẫn bước sau thì thay bằng ý nghĩ gọi đích danh người, vật, đừng làm gãy mạch; câu mới không dài hơn câu cũ và không thành câu đúc kết khác. KHÔNG đụng câu thoại, câu tả, câu hành động, câu có vế khái quát nhưng đã neo ngay trong câu vào người có tên hoặc việc POV đang làm, kiến thức kỹ thuật hay luật lệ thế giới nêu như thông tin trần; nghi ngờ thì để nguyên.{audit_pre_block}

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
    diff_note, backends_used["auditor"] = await _invoke_with_fallback(
        phase_label=f"Ch.{ch_num} Pha C",
        mode="diff_edit",
        chain=AUDITOR_CHAIN,
        ag_prompt=diff_prompt + "\n(Sửa bằng `edit_file` rồi gọi `finish`.)",
        cli_prompt=diff_prompt,
        ag_model=AUDITOR_MODEL,
        role_prefix=f"Full Diff Ch.{ch_num}",
        cwd=PROJ_DIR,
        dest_path=dest_path,
        src_path=src_path,
        fallback_events=fallback_events,
    )

    cur_txt2 = dest_path.read_text(encoding="utf-8")
    cur_body2, cur_delta2 = _split_body_delta(cur_txt2)
    if old_delta and not cur_delta2:
        dest_path.write_text(cur_body2.rstrip() + "\n\n" + old_delta.strip() + "\n", encoding="utf-8")

    fix_rounds = 0
    audit_res = {}
    for r_idx in range(MAX_FIX_ROUNDS + 1):
        audit_res = _audit_with_real_name(dest_path, src_path.name, vol)
        errs = audit_res.get("errors", [])
        act_warns = [w for w in audit_res.get("warnings", []) if ("[g4" in w.lower() or "[g8" in w.lower())]
        if (not errs and not act_warns) or r_idx == MAX_FIX_ROUNDS:
            break
        fix_rounds += 1
        r_model = WRITER_MODEL if r_idx > 0 else FIXER_MODEL
        fix_prompt = (
            f"Sửa phẫu thuật sạch lỗi sau trực tiếp trên `{dest_path}` (không phá văn phong linh động, giữ nguyên `## Continuity Delta`, không đụng `{src_path}`):\n"
            f"Errors: {json.dumps(errs, ensure_ascii=False)}\n"
            f"G4/G8: {json.dumps(act_warns, ensure_ascii=False)}"
        )
        _, backends_used[f"fixer_r{fix_rounds}"] = await _invoke_with_fallback(
            phase_label=f"Ch.{ch_num} Fixer R{fix_rounds}",
            mode="fix_edit",
            chain=FIXER_CHAIN,
            ag_prompt=fix_prompt + "\n(Sửa bằng `edit_file` rồi gọi `finish`.)",
            cli_prompt=fix_prompt,
            ag_model=r_model,
            role_prefix=f"Fixer Ch.{ch_num} R{fix_rounds}",
            cwd=PROJ_DIR,
            dest_path=dest_path,
            src_path=src_path,
            fallback_events=fallback_events,
        )

    new_stats = _stylometric_snapshot(dest_path.read_text(encoding="utf-8"))
    return {
        "chapter": ch_num,
        "outputFile": str(dest_path.relative_to(PROJ_DIR)),
        "prevSource": prev_source_rel,
        "preset": PRESET or "(custom/default)",
        "srcName": src_path.name,
        "elapsedSeconds": round(time.monotonic() - t0, 1),
        "factSheetBytes": fs_bytes,
        "backendsUsed": backends_used,
        "dialoguePolish": {k: v for k, v in dialogue_polish_res.items() if k not in ("changes", "rejectedDetails")},
        "fallbackEvents": fallback_events,
        "oldStats": old_stats,
        "newStats": new_stats,
        "canonDiffNote": diff_note[:240],
        "audit": {"wordsWithH1": audit_res.get("wordsWithH1", 0), "errors": audit_res.get("errors", []), "warnings": audit_res.get("warnings", []), "fixRounds": fix_rounds},
        "sync": None,
    }


t_batch_start = time.monotonic()
results_all: list[dict] = []
for i in range(0, len(CHAPTER_LIST), MAX_PARALLEL):
    batch = CHAPTER_LIST[i : i + MAX_PARALLEL]
    phase(
        f"Đợt song song {batch} (max_parallel={MAX_PARALLEL} · "
        f"A={EXTRACTOR_CHAIN[0]}({EXTRACTOR_MODEL}) · B={WRITER_CHAIN[0]}({WRITER_MODEL}) · C={AUDITOR_CHAIN[0]}({AUDITOR_MODEL}))"
    )
    if len(batch) == 1:
        results_all.append(await _process_one_chapter(batch[0]))
    else:
        results_all.extend(await parallel(batch, _process_one_chapter))

if not DRY_RUN:
    phase("Đồng bộ tuần tự sync-novel-chapter.py (0 token)")
    valid_items = [r for r in results_all if len(r["audit"]["errors"]) == 0]
    for idx, item in enumerate(valid_items):
        cli = ["--project", str(PROJ_DIR), "--chapter", item["srcName"], "--audit-gate", "--no-outline", "--json"]
        if idx < len(valid_items) - 1:
            cli.append("--skip-build")
        s_rc, s_out, s_err = _run_py(SYNC_PY, cli)
        item["sync"] = json.loads(s_out) if s_out else {"exitCode": s_rc, "error": s_err}

for r in results_all:
    r.pop("srcName", None)

print(json.dumps({
    "status": "completed",
    "dryRun": DRY_RUN,
    "totalElapsedSeconds": round(time.monotonic() - t_batch_start, 1),
    "tokensUsed": tokens_used() if "tokens_used" in globals() else {},
    "results": results_all,
}, ensure_ascii=False, indent=2))
