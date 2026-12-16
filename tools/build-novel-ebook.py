#!/usr/bin/env python3
"""Biên dịch các chương đã viết của bất kỳ bộ tiểu thuyết nào thành file Ebook .epub
tối ưu cho điện thoại (đọc & nghe TTS tiếng Việt trên iOS/Android).

Cách chạy:
  Windows:
    py -3 tools/build-novel-ebook.py --project novels/01-ten-bo --author "Bút Danh"
  macOS/Linux:
    python3 tools/build-novel-ebook.py --project novels/01-ten-bo --author "Bút Danh"
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
EXPORTS_DIR = REPO_ROOT / "exports"

_audit_spec = importlib.util.spec_from_file_location("audit_novel_chapter", TOOLS_DIR / "audit-novel-chapter.py")
assert _audit_spec and _audit_spec.loader
_audit = importlib.util.module_from_spec(_audit_spec)
_audit_spec.loader.exec_module(_audit)


def count_words_vn(text: str) -> int:
    return len(re.findall(r"\S+", text))


def strip_continuity_delta(raw: str) -> str:
    """Cắt bỏ phần Continuity Delta cuối chương để TTS không đọc ghi chú kỹ thuật."""
    parts = re.split(r"\n---\s*\n+##\s+Continuity Delta", raw, maxsplit=1, flags=re.I)
    body = parts[0]
    body = re.sub(r"\n##\s+Continuity Delta.*$", "", body, flags=re.S | re.I)
    return body.strip()


def md_inline_to_xhtml(text: str) -> str:
    tokens: list[str] = []

    def _stash(val: str) -> str:
        idx = len(tokens)
        tokens.append(val)
        return f"\x00TOK{idx}\x00"

    def _bold_italic(m: re.Match) -> str:
        inner = html.escape(m.group(1), quote=False)
        return _stash(f"<strong><em>{inner}</em></strong>")

    def _bold(m: re.Match) -> str:
        sub_tokens: list[str] = []

        def _sub_italic(im: re.Match) -> str:
            idx = len(sub_tokens)
            sub_tokens.append(f"<em>{html.escape(im.group(1), quote=False)}</em>")
            return f"\x01SUB{idx}\x01"

        inner = re.sub(r"\*([^*\n]+?)\*", _sub_italic, m.group(1))
        inner = html.escape(inner, quote=False)
        for idx, val in enumerate(sub_tokens):
            inner = inner.replace(f"\x01SUB{idx}\x01", val)
        return _stash(f"<strong>{inner}</strong>")

    def _italic(m: re.Match) -> str:
        inner = html.escape(m.group(1), quote=False)
        return _stash(f"<em>{inner}</em>")

    def _code(m: re.Match) -> str:
        inner = html.escape(m.group(1), quote=False)
        return _stash(f"<code>{inner}</code>")

    s = re.sub(r"(?<!\*)\*\*\*([^*\n]+?)\*\*\*(?!\*)", _bold_italic, text)
    s = re.sub(r"\*\*(.+?)\*\*(?!\*)", _bold, s)
    s = re.sub(r"\*([^*\n]+?)\*", _italic, s)
    s = re.sub(r"`(.+?)`", _code, s)
    s = html.escape(s, quote=False)
    for idx, val in enumerate(tokens):
        s = s.replace(f"\x00TOK{idx}\x00", val)
    return s


def validate_chapter_tts_hygiene(md_body: str, title: str, dialogue_style: str = "quotes") -> list[str]:
    """Kiểm tra vệ sinh dấu câu, thoại, Markdown sạch và ngắt nghỉ TTS tiếng Việt."""
    warnings: list[str] = []
    valid_endings = (".", "?", "!", "…", "”", "’", ":", '"')
    for line_no, raw_line in enumerate(md_body.splitlines(), start=1):
        s = raw_line.strip()
        if not s:
            continue
        if s.startswith("#") or s in ("---", "***", "* * *"):
            continue
        check_s = s[1:].strip() if s.startswith(">") else s
        if not check_s:
            continue
        if dialogue_style == "quotes" and check_s.startswith("—"):
            warnings.append(f"[{title} · dòng {line_no}] Còn dòng bắt đầu bằng gạch đầu dòng '—'")
        if check_s.count("“") != check_s.count("”"):
            warnings.append(
                f"[{title} · dòng {line_no}] Lệch cặp dấu ngoặc kép '“' ({check_s.count('“')}) vs '”' ({check_s.count('”')})"
            )
        if "**" in check_s:
            warnings.append(f"[{title} · dòng {line_no}] Còn định dạng in đậm '**' trong văn xuôi truyện")
        if "`" in check_s:
            warnings.append(f"[{title} · dòng {line_no}] Còn dấu backtick '`' trong văn xuôi truyện")
        rendered = md_inline_to_xhtml(check_s)
        if "*" in rendered:
            warnings.append(f"[{title} · dòng {line_no}] Còn sót ký tự '*' sau khi chuyển XHTML")
        plain = re.sub(r"[*_`]+$", "", check_s).rstrip()
        if plain and not plain.endswith(valid_endings):
            warnings.append(
                f"[{title} · dòng {line_no}] Đoạn kết thúc thiếu dấu ngắt câu TTS (kết bằng {plain[-12:]!r})"
            )
    return warnings


def md_chapter_to_xhtml(md_body: str, fallback_title: str) -> tuple[str, str, int]:
    lines = md_body.splitlines()
    title = fallback_title
    paragraphs: list[str] = []
    quote_buf: list[str] = []

    def _flush_quote() -> None:
        if not quote_buf:
            return
        inner = "\n      ".join(f"<p>{md_inline_to_xhtml(q)}</p>" for q in quote_buf)
        paragraphs.append(f'<blockquote class="quote-block">\n      {inner}\n    </blockquote>')
        quote_buf.clear()

    for line in lines:
        s = line.strip()
        if not s:
            _flush_quote()
            continue
        if s.startswith(">"):
            q_text = s[1:].strip()
            if q_text:
                quote_buf.append(q_text)
            continue
        _flush_quote()
        if s.startswith("# "):
            title = re.sub(r"[*_`]", "", s[2:].strip())
            continue
        if s.startswith("## "):
            sub = md_inline_to_xhtml(s[3:].strip())
            paragraphs.append(f'<h2 class="subhead">{sub}</h2>')
            continue
        if s in ("---", "***", "* * *"):
            paragraphs.append('<hr class="scene-break" />')
            continue
        if s.startswith(("“", '"', "—")):
            paragraphs.append(f'<p class="dialogue">{md_inline_to_xhtml(s)}</p>')
            continue
        paragraphs.append(f"<p>{md_inline_to_xhtml(s)}</p>")

    _flush_quote()

    word_count = count_words_vn(md_body)
    safe_title = html.escape(title, quote=True)
    body_html = "\n    ".join(paragraphs)
    xhtml = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="vi" lang="vi">
<head>
  <meta charset="utf-8" />
  <title>{safe_title}</title>
  <link rel="stylesheet" type="text/css" href="style.css" />
</head>
<body>
  <section class="chapter" aria-label="{safe_title}">
    <h1 class="chapter-title">{html.escape(title, quote=False)}</h1>
    {body_html}
  </section>
</body>
</html>
'''
    return title, xhtml, word_count


def build_css() -> str:
    return '''body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  line-height: 1.72;
  margin: 0;
  padding: 4% 5%;
  font-size: 1em;
}
h1.chapter-title {
  font-size: 1.35em;
  line-height: 1.35;
  margin: 0.4em 0 1.2em;
  padding-bottom: 0.45em;
  border-bottom: 1px solid #888;
}
h2.subhead {
  font-size: 1.1em;
  margin: 1.3em 0 0.6em;
}
p {
  margin: 0 0 0.9em;
  text-indent: 1.4em;
  text-align: left;
}
p.dialogue {
  text-indent: 0;
  margin: 0 0 1em;
}
blockquote.quote-block {
  margin: 1.15em 0.6em;
  padding: 0.55em 0.95em;
  border-left: 3px solid #9b7a46;
  font-style: italic;
  opacity: 0.92;
}
blockquote.quote-block p {
  text-indent: 0;
  margin: 0 0 0.45em;
}
blockquote.quote-block p:last-child {
  margin-bottom: 0;
}
hr.scene-break {
  border: 0;
  border-top: 1px solid #888;
  width: 32%;
  margin: 1.6em auto;
  opacity: 0.55;
}
.cover-wrap {
  text-align: center;
  padding: 6% 4%;
}
.meta-note {
  font-size: 0.9em;
  text-indent: 0;
  opacity: 0.8;
  margin-top: 1.2em;
}
'''


def build_cover_xhtml(
    book_title: str,
    subtitle: str,
    author: str,
    total_words: int,
    chapter_count: int,
    header_badge: str,
) -> str:
    t = html.escape(book_title, quote=False)
    sub = html.escape(subtitle, quote=False)
    auth = html.escape(author, quote=False)
    badge = html.escape(header_badge, quote=False)
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="vi" lang="vi">
<head>
  <meta charset="utf-8" />
  <title>{t}</title>
  <link rel="stylesheet" type="text/css" href="style.css" />
</head>
<body>
  <div class="cover-wrap">
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 840" style="max-width:100%; height:auto;">
      <rect width="600" height="840" fill="#12141a" />
      <rect x="28" y="28" width="544" height="784" fill="none" stroke="#d6a259" stroke-width="2" />
      <rect x="40" y="40" width="520" height="760" fill="none" stroke="#5b4628" stroke-width="1" />
      <circle cx="300" cy="270" r="88" fill="none" stroke="#d6a259" stroke-width="2.5" />
      <circle cx="300" cy="270" r="56" fill="#2a1616" stroke="#c75454" stroke-width="1.8" />
      <line x1="300" y1="150" x2="300" y2="390" stroke="#d6a259" stroke-width="1.5" />
      <line x1="180" y1="270" x2="420" y2="270" stroke="#d6a259" stroke-width="1.5" />
      <text x="300" y="105" text-anchor="middle" font-size="18" fill="#9b968d" letter-spacing="4">{badge}</text>
      <text x="300" y="468" text-anchor="middle" font-size="38" font-weight="700" fill="#d6a259">{t}</text>
      <text x="300" y="518" text-anchor="middle" font-size="20" fill="#e9e4da">{sub}</text>
      <text x="300" y="655" text-anchor="middle" font-size="17" fill="#9b968d">{chapter_count} chương · ~{total_words:,} chữ</text>
      <text x="300" y="730" text-anchor="middle" font-size="20" font-weight="600" fill="#e9e4da">Tác giả: {auth}</text>
    </svg>
    <p class="meta-note">Bản Ebook tối ưu cho điện thoại và trình đọc văn bản thành giọng nói (TTS tiếng Việt).</p>
  </div>
</body>
</html>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Universal Vietnamese TTS-Ready Novel EPUB Builder")
    parser.add_argument(
        "--project",
        type=Path,
        default=None,
        help="Thư mục dự án tiểu thuyết (vd: novels/01-ten-bo; bỏ trống nếu novels/ chỉ có 1 bộ)",
    )
    parser.add_argument("--title", default=None, help="Ghi đè tên truyện")
    parser.add_argument("--subtitle", default=None, help="Phụ đề hiển thị trên bìa sách")
    parser.add_argument("--author", default=None, help="Tên/bút danh tác giả")
    parser.add_argument("--volume", default=None, help="Chỉ xuất 1 Quyển cụ thể (vd: Q1)")
    parser.add_argument("--description", default=None, help="Mô tả ngắn cho metadata EPUB")
    parser.add_argument("--output", type=Path, default=None, help="Đường dẫn file .epub đầu ra (mặc định: exports/<slug>.epub)")
    args = parser.parse_args()

    proj_dir = _audit.resolve_project_dir(args.project, for_init=False)
    cfg, _ = _audit.load_config(proj_dir)
    dialogue_style = str(cfg.get("tts", {}).get("dialogueStyle", "quotes"))

    prog_name = cfg["paths"].get("progressJson", "tien-do.json")
    progress_path = proj_dir / prog_name
    progress = json.loads(progress_path.read_text(encoding="utf-8")) if progress_path.exists() else {}
    meta = progress.get("meta", {})

    book_title = args.title or meta.get("tenTruyen") or cfg.get("novelTitle") or proj_dir.name
    author = args.author or meta.get("tacGia") or "Tác Giả"

    # Lấy danh sách chương từ tien-do.json, nếu trống thì fallback quét thẳng thư mục chuong/
    chapter_entries: list[tuple[Path, str]] = []
    for ch in progress.get("chapters", []):
        if args.volume and str(ch.get("volume", "")).upper() != args.volume.upper():
            continue
        rel = ch.get("file", "")
        if not rel:
            continue
        fpath = proj_dir / rel
        if fpath.exists():
            chapter_entries.append((fpath, ch.get("title", f"Chương {ch.get('number', 1)}")))

    if not chapter_entries:
        ch_dir = proj_dir / cfg["paths"].get("chaptersDir", "chuong")
        glob_pat = cfg["paths"].get("chapterGlob", "q*-c*.md")
        if ch_dir.exists():
            for fp in sorted(ch_dir.glob(glob_pat), key=lambda p: _audit.chapter_sort_key(p, cfg)):
                if args.volume:
                    vol_num = _audit.detect_volume(fp.name, cfg)
                    if f"Q{vol_num}" != args.volume.upper():
                        continue
                chapter_entries.append((fp, fp.stem))

    all_warnings: list[str] = []
    chapters_out: list[dict] = []
    for fpath, fallback_title in chapter_entries:
        raw = fpath.read_text(encoding="utf-8")
        clean_body = strip_continuity_delta(raw)
        title, xhtml, wc = md_chapter_to_xhtml(clean_body, fallback_title)
        all_warnings.extend(validate_chapter_tts_hygiene(clean_body, title, dialogue_style=dialogue_style))
        idx = len(chapters_out) + 1
        chapters_out.append({
            "id": f"ch{idx:03d}",
            "href": f"ch{idx:03d}.xhtml",
            "title": title,
            "xhtml": xhtml,
            "words": wc,
        })

    if not chapters_out:
        raise SystemExit("Không tìm thấy chương nào đã viết trong tien-do.json hoặc chuong/*.md")

    if all_warnings:
        print("CANH BAO VE SINH TTS / DAU CAU:")
        for w in all_warnings:
            print(f"  - {w}")

    total_words = sum(c["words"] for c in chapters_out)
    vol_label = args.volume.upper() if args.volume else f"TỔNG HỢP"
    header_badge = f"{vol_label} · CHƯƠNG 1–{len(chapters_out)}"
    subtitle = args.subtitle or f"Bản đọc & TTS tiếng Việt (Ch. 1–{len(chapters_out)})"
    description = (
        args.description
        or f"Tiểu thuyết 《{book_title}》 ({len(chapters_out)} chương · ~{total_words:,} chữ) tối ưu đọc và nghe TTS tiếng Việt."
    )
    book_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"novel-writing-kit/{proj_dir.name}/{vol_label}"))
    modified_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    cover_xhtml = build_cover_xhtml(book_title, subtitle, author, total_words, len(chapters_out), header_badge)

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", proj_dir.name).strip("-").lower() or "novel"
    if args.volume:
        slug = f"{slug}-{args.volume.lower()}"
    out_epub = args.output.resolve() if args.output else (EXPORTS_DIR / f"{slug}.epub")

    nav_items = "\n        ".join(
        f'<li><a href="{c["href"]}">{html.escape(c["title"], quote=False)}</a></li>'
        for c in chapters_out
    )
    nav_xhtml = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="vi" lang="vi">
<head>
  <meta charset="utf-8" />
  <title>Mục Lục</title>
  <link rel="stylesheet" type="text/css" href="style.css" />
</head>
<body>
  <nav epub:type="toc" id="toc">
    <h1 class="chapter-title">Mục Lục — {html.escape(book_title, quote=False)}</h1>
    <ol>
      <li><a href="cover.xhtml">Bìa Sách</a></li>
      {nav_items}
    </ol>
  </nav>
</body>
</html>
'''

    ncx_points = "\n    ".join(
        f'''<navPoint id="nav-{c["id"]}" playOrder="{i + 2}">
      <navLabel><text>{html.escape(c["title"], quote=False)}</text></navLabel>
      <content src="{c["href"]}" />
    </navPoint>'''
        for i, c in enumerate(chapters_out)
    )
    toc_ncx = f'''<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="urn:uuid:{book_uuid}" />
    <meta name="dtb:depth" content="1" />
    <meta name="dtb:totalPageCount" content="0" />
    <meta name="dtb:maxPageNumber" content="0" />
  </head>
  <docTitle><text>{html.escape(book_title, quote=False)}</text></docTitle>
  <navMap>
    <navPoint id="nav-cover" playOrder="1">
      <navLabel><text>Bìa Sách</text></navLabel>
      <content src="cover.xhtml" />
    </navPoint>
    {ncx_points}
  </navMap>
</ncx>
'''

    manifest_ch = "\n    ".join(
        f'<item id="{c["id"]}" href="{c["href"]}" media-type="application/xhtml+xml" />'
        for c in chapters_out
    )
    spine_ch = "\n    ".join(f'<itemref idref="{c["id"]}" />' for c in chapters_out)
    content_opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" xml:lang="vi" unique-identifier="BookId">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="BookId">urn:uuid:{book_uuid}</dc:identifier>
    <dc:title>{html.escape(book_title, quote=False)} — {html.escape(subtitle, quote=False)}</dc:title>
    <dc:creator>{html.escape(author, quote=False)}</dc:creator>
    <dc:language>vi</dc:language>
    <dc:description>{html.escape(description, quote=False)}</dc:description>
    <meta property="dcterms:modified">{modified_iso}</meta>
  </metadata>
  <manifest>
    <item id="style" href="style.css" media-type="text/css" />
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav" />
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbxml+ncx" />
    <item id="cover" href="cover.xhtml" media-type="application/xhtml+xml" properties="svg" />
    {manifest_ch}
  </manifest>
  <spine toc="ncx">
    <itemref idref="cover" />
    <itemref idref="nav" />
    {spine_ch}
  </spine>
</package>
'''

    container_xml = '''<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml" />
  </rootfiles>
</container>
'''

    out_epub.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_epub, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", content_opf.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/toc.ncx", toc_ncx.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", build_css().encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/cover.xhtml", cover_xhtml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for c in chapters_out:
            zf.writestr(f"OEBPS/{c['href']}", c["xhtml"].encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)

    print(f"OK: Generated {out_epub} ({out_epub.stat().st_size} bytes, {len(chapters_out)} chapters, {total_words} words)")


if __name__ == "__main__":
    main()
