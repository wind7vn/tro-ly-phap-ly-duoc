#!/usr/bin/env python3
"""
Self-contained legal document ingestion & index rebuilder for `/them-luat`.
Supports:
  - Text PDFs (pypdf / pdftotext) with Vietnamese font-bug cleanup
  - Scanned PDFs (auto-compiles bundled macOS Apple Vision `pdf_ocr.swift` on macOS,
    or falls back to `tesseract`/`pdftoppm` if installed)
  - Word `.docx` files (pure Python stdlib zipfile + XML — zero pip dependencies!)
  - Plain `.txt` and `.md` files

Single Source of Truth:
  - Every `corpus/**/*.md` file has YAML frontmatter.
  - `--rebuild-only` (and every ingest) regenerates BOTH `corpus/catalog.yaml` and
    `corpus/index.sqlite` (SQLite FTS5 accented + unaccented) directly from `corpus/**/*.md`.
"""

import argparse
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE = SCRIPT_DIR.parents[3]
CORPUS_DIR = WORKSPACE / "corpus"
RAW_DIR = WORKSPACE / "raw"
OCR_SWIFT = SCRIPT_DIR / "pdf_ocr.swift"
OCR_BIN_CACHE = Path(tempfile.gettempdir()) / "tro_ly_phap_ly_pdf_ocr"

FONT_FIXES = {
    "\u01a3": "ư",
    "\u01a2": "Ư",
    "\uf0b7": "-",
    "\uf02d": "-",
    "\u00a0": " ",
}


def strip_accents(text: str) -> str:
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def slugify(text: str) -> str:
    s = strip_accents(text).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:64] or "van-ban-moi"


def clean_text(text: str) -> str:
    for k, v in FONT_FIXES.items():
        text = text.replace(k, v)
    text = re.sub(
        r"(?i)TH[ƯU]\s*VI[ỆEÊ]N\s*PH[ÁA]P\s*LU[ẬA]T\*?.*?(?:ThuVienPhapLuat\.Vn|$)",
        "",
        text,
    )
    text = re.sub(r"(?i)-?3930\s*3279\s*[#*]\s*www\.\s*ThuVienPhapLuat\.Vn", "", text)
    text = re.sub(r"(?m)^\s*\d*\s*CÔNG BÁO/Số\s+.*$", "", text)
    text = re.sub(r"(?m)^\s*\.\s*(Điều\s+\d+)", r"\1", text)
    text = re.sub(r"(?m)^\s*[ĐD]i[ềêểệễe]u\s+(\d+[a-z]?)\s*\.", r"Điều \1.", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def ensure_macos_ocr_binary() -> Path:
    if platform.system() != "Darwin":
        raise RuntimeError("Apple Vision OCR chỉ khả dụng trên macOS.")
    if not OCR_SWIFT.exists():
        raise RuntimeError(f"Thiếu file nguồn OCR: {OCR_SWIFT}")
    if not OCR_BIN_CACHE.exists() or OCR_BIN_CACHE.stat().st_mtime < OCR_SWIFT.stat().st_mtime:
        if not shutil.which("swiftc"):
            raise RuntimeError("Không tìm thấy `swiftc` để biên dịch công cụ OCR macOS.")
        print("[OCR] Đang biên dịch công cụ Apple Vision OCR (chỉ chạy 1 lần)...", file=sys.stderr)
        subprocess.run(
            [
                "swiftc", "-O", str(OCR_SWIFT), "-o", str(OCR_BIN_CACHE),
                "-framework", "PDFKit", "-framework", "Vision", "-framework", "AppKit",
            ],
            check=True,
        )
    return OCR_BIN_CACHE


def extract_docx(path: Path) -> str:
    """Extract text from .docx using pure Python stdlib (no python-docx needed)."""
    with zipfile.ZipFile(path, "r") as z:
        xml_bytes = z.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paras = []
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        line = "".join(texts).strip()
        if line:
            paras.append(line)
    return "<!-- PAGE 1 -->\n" + "\n".join(paras)


def extract_pdf(path: Path, max_pages: int = None, force_ocr: bool = False) -> tuple[str, str]:
    """
    Extract text from PDF. Auto-detects text PDF vs scanned PDF.
    Returns (extracted_text, method_used).
    """
    text_chunks = []
    total_pages = 0
    avg_chars = 0.0

    if not force_ocr:
        # Try pypdf first
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            total_pages = len(reader.pages)
            limit = min(total_pages, max_pages) if max_pages else total_pages
            sample_idx = sorted(set([0, min(1, limit - 1), limit // 2]))
            sample_lens = [len((reader.pages[i].extract_text() or "").strip()) for i in sample_idx]
            avg_chars = sum(sample_lens) / max(len(sample_lens), 1)
            if avg_chars >= 120:
                for i in range(limit):
                    t = (reader.pages[i].extract_text() or "").strip()
                    text_chunks.append(f"\n<!-- PAGE {i + 1} -->\n{t}\n")
                return clean_text("".join(text_chunks)), f"pypdf-text ({limit}/{total_pages} trang)"
        except ImportError:
            pass

        # Fallback: pdftotext CLI
        if shutil.which("pdftotext"):
            args = ["pdftotext", "-layout"]
            if max_pages:
                args += ["-f", "1", "-l", str(max_pages)]
            args += [str(path), "-"]
            res = subprocess.run(args, capture_output=True, text=True)
            if res.returncode == 0 and len(res.stdout.strip()) >= 120:
                pages = res.stdout.split("\x0c")
                out = []
                for idx, p in enumerate(pages, 1):
                    if p.strip():
                        out.append(f"\n<!-- PAGE {idx} -->\n{p.strip()}\n")
                return clean_text("".join(out)), f"pdftotext ({len(out)} trang)"

    # Needs OCR! Try macOS Apple Vision first
    if platform.system() == "Darwin" and shutil.which("swiftc"):
        ocr_bin = ensure_macos_ocr_binary()
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
            tmp_out = tf.name
        try:
            end_p = str(max_pages) if max_pages else "9999"
            workers = "1" if max_pages and max_pages <= 3 else "6"
            subprocess.run(
                [str(ocr_bin), str(path), tmp_out, "1", end_p, workers, "165"],
                check=True,
            )
            txt = Path(tmp_out).read_text(encoding="utf-8")
            return clean_text(txt), f"macos-vision-ocr (1..{end_p})"
        finally:
            if os.path.exists(tmp_out):
                os.unlink(tmp_out)

    # Fallback: tesseract + pdftoppm on Linux/Windows
    if shutil.which("pdftoppm") and shutil.which("tesseract"):
        with tempfile.TemporaryDirectory() as td:
            cmd = ["pdftoppm", "-png", "-r", "180"]
            if max_pages:
                cmd += ["-f", "1", "-l", str(max_pages)]
            cmd += [str(path), os.path.join(td, "page")]
            subprocess.run(cmd, check=True)
            imgs = sorted(Path(td).glob("page-*.png"))
            out = []
            for idx, img in enumerate(imgs, 1):
                r = subprocess.run(
                    ["tesseract", str(img), "stdout", "-l", "vie+eng"],
                    capture_output=True, text=True,
                )
                out.append(f"\n<!-- PAGE {idx} -->\n{r.stdout.strip()}\n")
            return clean_text("".join(out)), f"tesseract-ocr ({len(imgs)} trang)"

    raise RuntimeError(
        "File PDF này là bản scan ảnh nhưng máy chưa có công cụ OCR tự động (macOS Vision hoặc tesseract+pdftoppm). "
        "Hãy cài `pypdf` / `tesseract` (gói ngôn ngữ `vie`) hoặc chuyển PDF sang Word/Text trước."
    )


def extract_any_file(path: Path, max_pages: int = None, force_ocr: bool = False) -> tuple[str, str]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_pdf(path, max_pages=max_pages, force_ocr=force_ocr)
    elif ext == ".docx":
        return clean_text(extract_docx(path)), "docx-stdlib"
    elif ext in (".txt", ".md"):
        raw = path.read_text(encoding="utf-8")
        if "<!-- PAGE " not in raw:
            raw = "<!-- PAGE 1 -->\n" + raw
        return clean_text(raw), f"plain-{ext[1:]}"
    else:
        raise RuntimeError(f"Chưa hỗ trợ định dạng '{ext}'. Hỗ trợ: .pdf, .docx, .txt, .md")


def guess_metadata(sample_text: str, filename: str) -> dict:
    """Heuristically extract Vietnamese legal metadata from the opening pages."""
    head = sample_text[:3500]
    m_num = re.search(
        r"Số\s*[:\.]?\s*([0-9]+/[0-9]{4}/[A-ZĐ\-]+|[0-9]+/QĐ-[A-ZĐ\-]+|[0-9]+/TT-[A-ZĐ\-]+|[0-9]+/NĐ-CP|[0-9]+/QH\d+)",
        head,
        re.IGNORECASE,
    )
    doc_number = m_num.group(1).strip() if m_num else ""

    m_date = re.search(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})", head, re.IGNORECASE)
    issue_date = f"{m_date.group(3)}-{int(m_date.group(2)):02d}-{int(m_date.group(1)):02d}" if m_date else ""

    doc_type, legal_level, issuing_agency = "Văn bản pháp luật", 4, ""
    if re.search(r"\bLUẬT\b", head):
        doc_type, legal_level, issuing_agency = "Luật", 1, "Quốc hội"
    elif re.search(r"\bNGHỊ ĐỊNH\b", head) or "NĐ-CP" in doc_number.upper():
        doc_type, legal_level, issuing_agency = "Nghị định", 2, "Chính phủ"
    elif re.search(r"\bTHÔNG TƯ\b", head) or "TT-" in doc_number.upper():
        doc_type, legal_level, issuing_agency = "Thông tư", 3, "Bộ Y tế"
    elif re.search(r"\bQUYẾT ĐỊNH\b", head) or "QĐ-" in doc_number.upper():
        doc_type, legal_level = "Quyết định", 4
        if "LÂM ĐỒNG" in head.upper():
            issuing_agency = "Ủy ban nhân dân tỉnh Lâm Đồng"
        elif "BỘ Y TẾ" in head.upper():
            issuing_agency = "Bộ Y tế"

    doc_id = slugify(doc_number) if doc_number else slugify(Path(filename).stem)
    return {
        "suggested_doc_id": doc_id,
        "suggested_doc_type": doc_type,
        "suggested_doc_number": doc_number,
        "suggested_issue_date": issue_date,
        "suggested_issuing_agency": issuing_agency,
        "suggested_legal_level": legal_level,
    }


def format_markdown_body(raw_text: str) -> str:
    """Format Chương / Mục / Điều / Phụ lục headings cleanly."""
    lines = raw_text.splitlines()
    out = []
    in_appendix = False
    seen_articles = set()
    last_art_num = 0

    # Pre-scan max article number
    all_art_nums = [int(m.group(1)) for m in re.finditer(r"(?m)^\s*Điều\s+(\d+)[a-z]?\s*\.", raw_text)]
    max_art = max(all_art_nums) if all_art_nums else 0

    for line in lines:
        stripped = line.strip()
        if re.match(r"^(PHỤ LỤC|Phụ lục)\s+[IVXLCDM\d]+\b", stripped) and (
            max_art == 0 or (last_art_num >= max(1, max_art - 2) and len(stripped) < 120)
        ):
            in_appendix = True
            out.append(f"\n## {stripped}")
            continue
        if not in_appendix and re.match(r"^(CHƯƠNG|Chương)\s+[IVXLCDM\d]+\b", stripped):
            out.append(f"\n## {stripped}")
            continue
        if not in_appendix and re.match(r"^(MỤC|Mục)\s+\d+\b", stripped):
            out.append(f"\n### {stripped}")
            continue
        m_art = re.match(r"^Điều\s+(\d+)([a-z]?)\s*\.(.*)$", stripped)
        if not in_appendix and m_art:
            art_int = int(m_art.group(1))
            art_key = m_art.group(1) + m_art.group(2)
            rest = m_art.group(3).strip()
            if art_key not in seen_articles and art_int >= last_art_num and art_int <= last_art_num + 10:
                seen_articles.add(art_key)
                last_art_num = art_int
                out.append(f"\n#### Điều {art_key}. {rest}".rstrip())
                continue
        out.append(line)
    return "\n".join(out) + "\n"


def yaml_escape(val) -> str:
    if isinstance(val, list):
        if not val:
            return "[]"
        return "\n" + "\n".join(f'  - "{str(x).replace(chr(34), chr(39))}"' for x in val)
    if isinstance(val, int):
        return str(val)
    return f'"{str(val).replace(chr(34), chr(39))}"'


def build_frontmatter(meta: dict) -> str:
    order = [
        "doc_id", "doc_type", "doc_number", "official_citation", "short_name",
        "title", "issuing_agency", "issue_date", "effective_date", "legal_level",
        "status", "source_pdf", "citation_note", "supersedes", "amended_by",
    ]
    lines = ["---"]
    for k in order:
        lines.append(f"{k}: {yaml_escape(meta.get(k, ''))}")
    lines.append("---\n")
    return "\n".join(lines)


def parse_frontmatter(md_path: Path) -> tuple[dict, int]:
    """Minimal stdlib YAML frontmatter parser compatible with corpus/*.md."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"Thiếu YAML frontmatter trong {md_path}")
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        raise ValueError(f"Frontmatter không đóng trong {md_path}")

    meta = {}
    cur_list_key = None
    for raw in lines[1:end_idx]:
        if re.match(r"^\s*-\s+", raw) and cur_list_key:
            item = re.sub(r"^\s*-\s+", "", raw).strip().strip('"').strip("'")
            meta[cur_list_key].append(item)
            continue
        cur_list_key = None
        if ":" not in raw:
            continue
        k, v = raw.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v == "[]":
            meta[k] = []
        elif v == "":
            meta[k] = []
            cur_list_key = k
        elif re.fullmatch(r"\d+", v):
            meta[k] = int(v)
        else:
            meta[k] = v.strip('"').strip("'")
    return meta, end_idx + 1


def parse_sections_from_markdown(md_path: Path, meta: dict, body_start_idx: int) -> list[dict]:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    rel_path = str(md_path.relative_to(WORKSPACE))
    current_chapter = ""
    current_page = 1
    headings = []

    for idx in range(body_start_idx, len(lines)):
        line = lines[idx]
        m_page = re.search(r"<!-- PAGE (\d+) -->", line)
        if m_page:
            current_page = int(m_page.group(1))
            continue

        if line.startswith("## "):
            h = line[3:].strip()
            if re.match(r"^(CHƯƠNG|Chương)\s+", h):
                chap_title = ""
                for nxt in range(idx + 1, min(len(lines), idx + 5)):
                    ns = lines[nxt].strip()
                    if ns and not ns.startswith("<!--") and not ns.startswith("#"):
                        chap_title = ns
                        break
                current_chapter = f"{h} - {chap_title}" if chap_title else h
            elif re.match(r"^(PHỤ LỤC|Phụ lục)\s+", h):
                current_chapter = h
                m_pl = re.match(r"^(?:PHỤ LỤC|Phụ lục)\s+([IVXLCDM\d]+)", h)
                pl_num = m_pl.group(1) if m_pl else "1"
                headings.append((idx, "appendix", f"PL-{pl_num}", current_chapter, h, current_page))
            elif h.startswith("PHẦN I."):
                current_chapter = h
                headings.append((idx, "toc", "PHAN-I", h, h, current_page))
            elif h.startswith("PHẦN II."):
                current_chapter = h
        elif line.startswith("### "):
            h = line[4:].strip()
            if re.match(r"^[AB]\.\s*Thủ tục", h, re.I):
                current_chapter = h
        elif line.startswith("#### "):
            h = line[5:].strip()
            m_art = re.match(r"^Điều\s+(\d+[a-z]?)\.\s*(.*)$", h)
            m_tthc = re.match(r"^TTHC\s+([AB]\.\d+):\s*(.*)$", h)
            if m_art:
                headings.append((idx, "article", m_art.group(1), current_chapter, h, current_page))
            elif m_tthc:
                headings.append((idx, "tthc", m_tthc.group(1), current_chapter, h, current_page))

    if not headings:
        headings.append((body_start_idx, "document", "FULL", "", meta.get("short_name", meta["doc_id"]), 1))

    sections = []
    if headings[0][0] > body_start_idx + 5:
        p_text = "\n".join(lines[body_start_idx:headings[0][0]]).strip()
        if len(p_text) > 100:
            sections.append({
                "doc_id": meta["doc_id"],
                "section_type": "preamble",
                "section_num": "0",
                "chapter": "Phần mở đầu / Căn cứ ban hành",
                "title": f"Phần mở đầu - {meta.get('short_name', meta['doc_id'])}",
                "content": p_text,
                "file_path": rel_path,
                "start_line": body_start_idx + 1,
                "end_line": headings[0][0],
                "page_start": 1,
                "page_end": headings[0][5],
                "citation_str": f"{meta['official_citation']} (Phần mở đầu)",
            })

    for h_i, (line_idx, sec_type, sec_num, chapter, title, page_start) in enumerate(headings):
        end_idx = headings[h_i + 1][0] if h_i + 1 < len(headings) else len(lines)
        block_text = "\n".join(lines[line_idx:end_idx]).strip()
        pages_in_block = [int(x) for x in re.findall(r"<!-- PAGE (\d+) -->", block_text)]
        page_end = max(pages_in_block) if pages_in_block else page_start

        if sec_type == "article":
            citation = f"Điều {sec_num} {meta['official_citation']}"
        elif sec_type == "tthc":
            citation = f"Thủ tục {sec_num} ({chapter}) ban hành kèm theo {meta['official_citation']}"
        elif sec_type == "appendix":
            citation = f"{title} ban hành kèm theo {meta['official_citation']}"
        else:
            citation = f"{title} - {meta['official_citation']}"

        sections.append({
            "doc_id": meta["doc_id"],
            "section_type": sec_type,
            "section_num": sec_num,
            "chapter": chapter,
            "title": title,
            "content": block_text,
            "file_path": rel_path,
            "start_line": line_idx + 1,
            "end_line": end_idx,
            "page_start": page_start,
            "page_end": page_end,
            "citation_str": citation,
        })
    return sections


def rebuild_catalog_and_index() -> tuple[int, int]:
    """Rebuild corpus/catalog.yaml and corpus/index.sqlite from all corpus/**/*.md files."""
    md_files = sorted(CORPUS_DIR.glob("*/*.md"))
    catalog_entries = []
    all_sections = []

    for md_path in md_files:
        meta, body_start = parse_frontmatter(md_path)
        sections = parse_sections_from_markdown(md_path, meta, body_start)
        all_sections.extend(sections)
        entry = dict(meta)
        entry["file_path"] = str(md_path.relative_to(WORKSPACE))
        entry["section_count"] = len(sections)
        catalog_entries.append(entry)

    # Sort catalog nicely by legal_level then file_path
    catalog_entries.sort(key=lambda m: (int(m.get("legal_level", 9)), m["file_path"]))

    # Write catalog.yaml
    lines = [
        "# Danh mục chuẩn hóa bộ văn bản pháp lý dự án (Project-local corpus)",
        "# Tự động đồng bộ từ frontmatter của các file trong corpus/**/*.md.",
        "documents:",
    ]
    for m in catalog_entries:
        lines.append(f'  - doc_id: "{m["doc_id"]}"')
        for k in [
            "file_path", "doc_type", "doc_number", "official_citation",
            "short_name", "title", "issuing_agency", "issue_date",
            "effective_date", "legal_level", "status", "source_pdf",
            "section_count", "citation_note", "supersedes", "amended_by",
        ]:
            val = m.get(k, [] if k in ("supersedes", "amended_by") else "")
            if isinstance(val, list):
                if not val:
                    lines.append(f"    {k}: []")
                else:
                    lines.append(f"    {k}:")
                    for item in val:
                        lines.append(f'      - "{str(item).replace(chr(34), chr(39))}"')
            elif isinstance(val, int):
                lines.append(f"    {k}: {val}")
            else:
                lines.append(f'    {k}: "{str(val).replace(chr(34), chr(39))}"')
    (CORPUS_DIR / "catalog.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Build SQLite FTS5
    db_path = CORPUS_DIR / "index.sqlite"
    tmp_db = CORPUS_DIR / "index.sqlite.tmp"
    if tmp_db.exists():
        tmp_db.unlink()
    conn = sqlite3.connect(str(tmp_db))
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE documents (
            doc_id TEXT PRIMARY KEY,
            file_path TEXT,
            doc_type TEXT,
            doc_number TEXT,
            official_citation TEXT,
            short_name TEXT,
            title TEXT,
            issuing_agency TEXT,
            issue_date TEXT,
            effective_date TEXT,
            legal_level INTEGER,
            status TEXT,
            source_pdf TEXT,
            citation_note TEXT,
            supersedes TEXT,
            amended_by TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE sections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT,
            section_type TEXT,
            section_num TEXT,
            chapter TEXT,
            title TEXT,
            title_ascii TEXT,
            content TEXT,
            content_ascii TEXT,
            file_path TEXT,
            start_line INTEGER,
            end_line INTEGER,
            page_start INTEGER,
            page_end INTEGER,
            citation_str TEXT
        )
    """)
    cur.execute("""
        CREATE VIRTUAL TABLE sections_fts USING fts5(
            doc_id, section_num, chapter, title, title_ascii, content, content_ascii,
            content='sections', content_rowid='id', tokenize='unicode61 remove_diacritics 0'
        )
    """)

    for m in catalog_entries:
        cur.execute(
            "INSERT INTO documents VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                m["doc_id"], m["file_path"], m.get("doc_type", ""), m.get("doc_number", ""),
                m.get("official_citation", ""), m.get("short_name", ""), m.get("title", ""),
                m.get("issuing_agency", ""), m.get("issue_date", ""), m.get("effective_date", ""),
                int(m.get("legal_level", 4)), m.get("status", "active"), m.get("source_pdf", ""),
                m.get("citation_note", ""),
                json.dumps(m.get("supersedes", []), ensure_ascii=False),
                json.dumps(m.get("amended_by", []), ensure_ascii=False),
            ),
        )

    for s in all_sections:
        cur.execute(
            """INSERT INTO sections (
                doc_id, section_type, section_num, chapter, title, title_ascii,
                content, content_ascii, file_path, start_line, end_line,
                page_start, page_end, citation_str
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                s["doc_id"], s["section_type"], s["section_num"], s["chapter"],
                s["title"], strip_accents(s["title"]).lower(),
                s["content"], strip_accents(s["content"]).lower(),
                s["file_path"], s["start_line"], s["end_line"],
                s["page_start"], s["page_end"], s["citation_str"],
            ),
        )

    cur.execute("INSERT INTO sections_fts(sections_fts) VALUES('rebuild')")
    cur.execute("CREATE INDEX idx_sections_doc_num ON sections(doc_id, section_type, section_num)")
    conn.commit()
    conn.close()
    tmp_db.replace(db_path)
    return len(catalog_entries), len(all_sections)


def cmd_scan_raw():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    known_sources = set()
    for md in CORPUS_DIR.glob("*/*.md"):
        meta, _ = parse_frontmatter(md)
        src = meta.get("source_pdf", "")
        if src:
            known_sources.add(Path(src).name)
    # Also mark known NĐ 163 signed duplicates as already covered
    known_sources.update({
        "02. NĐ 163_2025_ND-CP_29062025-signed.pdf",
        "02. NĐ 163_2025_ND-CP_29062025_2-signed.pdf",
    })
    supported = {".pdf", ".docx", ".txt", ".md"}
    new_files = [
        p for p in sorted(RAW_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in supported and p.name not in known_sources
    ]
    if not new_files:
        print("Không thấy file mới nào trong thư mục `raw/` chưa được nạp vào `corpus/`.")
        return
    print(f"Tìm thấy {len(new_files)} file mới trong `raw/` chưa nạp vào `corpus/`:")
    for p in new_files:
        print(f"  - raw/{p.name} ({p.stat().st_size / 1024:.1f} KB)")


def cmd_probe(file_path: Path, force_ocr: bool):
    if not file_path.exists():
        print(f"ERROR: Không tìm thấy file: {file_path}", file=sys.stderr)
        sys.exit(1)
    txt, method = extract_any_file(file_path, max_pages=2, force_ocr=force_ocr)
    guess = guess_metadata(txt, file_path.name)
    print(f"=== KIỂM TRA NHANH FILE: {file_path} ===")
    print(f"Phương thức đọc : {method}")
    print(f"Gợi ý metadata  : {json.dumps(guess, ensure_ascii=False, indent=2)}")
    print("\n--- TRÍCH ĐOẠN TRANG ĐẦU (2500 ký tự) ---")
    print(txt[:2500])


def cmd_ingest(args):
    src_path = Path(args.input).expanduser().resolve()
    if not src_path.exists():
        print(f"ERROR: Không tìm thấy file: {src_path}", file=sys.stderr)
        sys.exit(1)

    print(f"[1/4] Đang đọc/OCR tài liệu: {src_path.name} ...", file=sys.stderr)
    raw_text, method = extract_any_file(src_path, force_ocr=args.force_ocr)
    print(f"      -> Hoàn tất trích xuất ({method}, {len(raw_text)} ký tự)", file=sys.stderr)

    # Copy original to raw/ if outside workspace (gitignored, kept locally for reference)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rel_src = f"raw/{src_path.name}"
    if src_path.parent != RAW_DIR.resolve():
        dest_raw = RAW_DIR / src_path.name
        if not dest_raw.exists():
            shutil.copy2(src_path, dest_raw)

    doc_id = slugify(args.doc_id)
    subdir = args.subdir or "07-van-ban-bo-sung"
    out_dir = CORPUS_DIR / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{doc_id}.md"

    supersedes = [x.strip() for x in (args.supersedes or "").split(",") if x.strip()]
    amended_by = [x.strip() for x in (args.amended_by or "").split(",") if x.strip()]

    meta = {
        "doc_id": doc_id,
        "doc_type": args.doc_type,
        "doc_number": args.doc_number,
        "official_citation": args.official_citation,
        "short_name": args.short_name or f"{args.doc_type} {args.doc_number}",
        "title": args.title,
        "issuing_agency": args.issuing_agency,
        "issue_date": args.issue_date,
        "effective_date": args.effective_date or args.issue_date,
        "legal_level": args.legal_level,
        "status": args.status,
        "source_pdf": rel_src,
        "citation_note": args.citation_note or f"Ban hành ngày {args.issue_date}, hiệu lực từ {args.effective_date or args.issue_date}.",
        "supersedes": supersedes,
        "amended_by": amended_by,
    }

    print(f"[2/4] Đang chuẩn hóa Markdown -> {out_path.relative_to(WORKSPACE)} ...", file=sys.stderr)
    md_content = build_frontmatter(meta) + format_markdown_body(raw_text)
    out_path.write_text(md_content, encoding="utf-8")

    print("[3/4] Đang đồng bộ corpus/catalog.yaml và rebuild corpus/index.sqlite ...", file=sys.stderr)
    doc_count, sec_count = rebuild_catalog_and_index()

    # Count sections of newly added doc
    new_meta, body_start = parse_frontmatter(out_path)
    new_secs = parse_sections_from_markdown(out_path, new_meta, body_start)
    art_cnt = sum(1 for s in new_secs if s["section_type"] == "article")
    app_cnt = sum(1 for s in new_secs if s["section_type"] == "appendix")

    print("[4/4] HOÀN TẤT NẠP VĂN BẢN MỚI!")
    print(f"  - doc_id        : {doc_id}")
    print(f"  - Trích dẫn     : {meta['official_citation']}")
    print(f"  - File chuẩn hóa: {out_path.relative_to(WORKSPACE)}")
    print(f"  - Đã tách mục   : {art_cnt} Điều, {app_cnt} Phụ lục (tổng {len(new_secs)} mục)")
    print(f"  - Toàn kho luật : {doc_count} tài liệu, {sec_count} mục đã lập chỉ mục trong corpus/index.sqlite")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Nạp văn bản pháp luật mới vào corpus & rebuild index.sqlite")
    parser.add_argument("--scan-raw", action="store_true", help="Quét thư mục raw/ tìm file mới chưa nạp vào corpus")
    parser.add_argument("--probe", metavar="FILE", help="Đọc nhanh 2 trang đầu & gợi ý metadata của 1 file mới")
    parser.add_argument("--rebuild-only", action="store_true", help="Đồng bộ lại catalog.yaml và index.sqlite từ toàn bộ corpus/**/*.md")
    parser.add_argument("--input", metavar="FILE", help="Đường dẫn file văn bản mới (.pdf, .docx, .txt, .md)")
    parser.add_argument("--force-ocr", action="store_true", help="Ép chạy OCR (dùng khi PDF có text layer bị vỡ dấu tiếng Việt)")

    parser.add_argument("--doc-id", help="Mã văn bản không dấu (vd: tt-11-2025-tt-byt)")
    parser.add_argument("--subdir", default="07-van-ban-bo-sung", help="Thư mục nhóm trong corpus/")
    parser.add_argument("--doc-type", default="Thông tư", help="Loại văn bản (Luật / Nghị định / Thông tư / Quyết định / Văn bản hợp nhất)")
    parser.add_argument("--doc-number", help="Số hiệu văn bản (vd: 11/2025/TT-BYT)")
    parser.add_argument("--official-citation", help="Chuỗi trích dẫn chuẩn đầy đủ")
    parser.add_argument("--short-name", help="Tên ngắn gọn")
    parser.add_argument("--title", help="Trích yếu đầy đủ của văn bản")
    parser.add_argument("--issuing-agency", default="Bộ Y tế", help="Cơ quan ban hành")
    parser.add_argument("--issue-date", default="", help="Ngày ban hành (YYYY-MM-DD)")
    parser.add_argument("--effective-date", default="", help="Ngày có hiệu lực (YYYY-MM-DD)")
    parser.add_argument("--legal-level", type=int, default=3, help="Thứ bậc: 1=Luật, 2=Nghị định, 3=Thông tư, 4=Quyết định")
    parser.add_argument("--status", default="active", help="active | consolidated_reference | amended | superseded")
    parser.add_argument("--citation-note", default="", help="Lưu ý quan trọng khi trích dẫn")
    parser.add_argument("--supersedes", default="", help="Danh sách văn bản bị thay thế, cách nhau dấu phẩy")
    parser.add_argument("--amended-by", default="", help="Danh sách văn bản sửa đổi, cách nhau dấu phẩy")

    args = parser.parse_args()

    if args.scan_raw:
        cmd_scan_raw()
    elif args.probe:
        cmd_probe(Path(args.probe).expanduser().resolve(), args.force_ocr)
    elif args.rebuild_only:
        docs, secs = rebuild_catalog_and_index()
        print(f"Đã đồng bộ xong: {docs} tài liệu, {secs} mục trong corpus/catalog.yaml & corpus/index.sqlite.")
    elif args.input:
        required = ["doc_id", "doc_number", "official_citation", "title"]
        missing = [k for k in required if not getattr(args, k)]
        if missing:
            print(f"ERROR: Thiếu tham số bắt buộc: {', '.join('--' + m.replace('_', '-') for m in missing)}", file=sys.stderr)
            sys.exit(1)
        cmd_ingest(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
