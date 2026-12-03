#!/usr/bin/env python3
"""
Local legal search & citation tool for this project's pharmacy/health law corpus.
Uses SQLite FTS5 (corpus/index.sqlite) with both accented & unaccented Vietnamese search.
Zero external dependencies (Python 3 stdlib only).
"""

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

# Resolve workspace root relative to this script:
# .agents/skills/tra-cuu-phap-ly-duoc/scripts/search_law.py -> workspace root is 4 parents up
SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = SCRIPT_DIR.parents[3]
DB_PATH = WORKSPACE_ROOT / "corpus" / "index.sqlite"


def strip_accents(text: str) -> str:
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def connect_db() -> sqlite3.Connection:
    if not DB_PATH.exists():
        print(f"ERROR: Không tìm thấy chỉ mục pháp lý tại {DB_PATH}", file=sys.stderr)
        sys.exit(1)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def cmd_list_docs(conn: sqlite3.Connection):
    rows = conn.execute(
        "SELECT doc_id, doc_number, short_name, effective_date, legal_level, status, supersedes, citation_note, file_path "
        "FROM documents ORDER BY legal_level, doc_id"
    ).fetchall()
    print(f"=== DANH MỤC {len(rows)} TÀI LIỆU PHÁP LÝ TRONG CORPUS DỰ ÁN ===\n")
    for r in rows:
        sup = json.loads(r["supersedes"] or "[]")
        print(f"- doc_id: {r['doc_id']}")
        print(f"  Số hiệu: {r['doc_number']} | Hiệu lực: {r['effective_date']} | Trạng thái: {r['status']}")
        print(f"  Tên: {r['short_name']}")
        if sup:
            print(f"  Thay thế/Bãi bỏ: {', '.join(sup)}")
        print(f"  Lưu ý trích dẫn: {r['citation_note']}")
        print(f"  File: {r['file_path']}\n")


def cmd_toc(conn: sqlite3.Connection, doc_id: str):
    doc = conn.execute("SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
    if not doc:
        print(f"Không tìm thấy doc_id='{doc_id}'. Chạy --list-docs để xem danh sách.", file=sys.stderr)
        sys.exit(1)
    print(f"=== MỤC LỤC: {doc['short_name']} ({doc['doc_number']}) ===")
    print(f"Trích dẫn chuẩn: {doc['official_citation']}")
    print(f"Lưu ý: {doc['citation_note']}\n")
    rows = conn.execute(
        "SELECT section_type, section_num, chapter, title, start_line, end_line, page_start, page_end "
        "FROM sections WHERE doc_id = ? ORDER BY id",
        (doc_id,),
    ).fetchall()
    last_chap = None
    for r in rows:
        if r["chapter"] != last_chap:
            last_chap = r["chapter"]
            print(f"\n[{last_chap}]")
        print(f"  ({r['section_type']}:{r['section_num']}) {r['title']}  [L{r['start_line']}-L{r['end_line']}, tr.{r['page_start']}-{r['page_end']}]")


def print_section(row: sqlite3.Row, doc: sqlite3.Row, full: bool = True, max_chars: int = 1800):
    print("=" * 88)
    print(f"TRÍCH DẪN CHUẨN : {row['citation_str']}")
    print(f"DOC_ID / MỤC    : {row['doc_id']} | {row['section_type']}={row['section_num']} | {row['chapter']}")
    print(f"NGUỒN FILE      : {row['file_path']}#L{row['start_line']}-L{row['end_line']} (PDF trang {row['page_start']}-{row['page_end']})")
    print(f"HIỆU LỰC        : {doc['effective_date']} | Trạng thái: {doc['status']}")
    if doc["citation_note"]:
        print(f"LƯU Ý PHÁP LÝ   : {doc['citation_note']}")
    print("-" * 88)
    content = row["content"]
    if not full and len(content) > max_chars:
        print(content[:max_chars].rstrip() + f"\n\n... [Đã rút gọn, tổng {len(content)} ký tự. Dùng --doc {row['doc_id']} --dieu {row['section_num']} để xem toàn văn]")
    else:
        print(content)
    print()


def cmd_article(conn: sqlite3.Connection, doc_id: str, article: str):
    art_clean = re.sub(r"^(?:điều|dieu|tthc|thủ tục)\s*", "", article.strip(), flags=re.IGNORECASE)
    if doc_id:
        rows = conn.execute(
            "SELECT * FROM sections WHERE doc_id = ? AND lower(section_num) = lower(?) ORDER BY id",
            (doc_id, art_clean),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM sections WHERE lower(section_num) = lower(?) ORDER BY id",
            (art_clean,),
        ).fetchall()
    if not rows:
        print(f"Không tìm thấy mục/Điều '{article}'" + (f" trong '{doc_id}'" if doc_id else "") + ".")
        sys.exit(0)
    docs_cache = {}
    for r in rows:
        d = docs_cache.setdefault(
            r["doc_id"],
            conn.execute("SELECT * FROM documents WHERE doc_id = ?", (r["doc_id"],)).fetchone(),
        )
        print_section(r, d, full=True)


def build_fts_query(raw_query: str, ascii_mode: bool = False) -> str:
    q = strip_accents(raw_query).lower() if ascii_mode else raw_query.lower()
    tokens = re.findall(r"[0-9a-zàáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]+", q)
    if not tokens:
        return ""
    col = "(title_ascii content_ascii)" if ascii_mode else "(title content)"
    # Use AND between terms for precision
    return " AND ".join(f'"{t}"' for t in tokens)


def cmd_search(conn: sqlite3.Connection, query: str, doc_id: str, sec_type: str, limit: int, full: bool, include_superseded: bool):
    fts_accent = build_fts_query(query, ascii_mode=False)
    fts_ascii = build_fts_query(query, ascii_mode=True)
    if not fts_ascii:
        print("Truy vấn trống.", file=sys.stderr)
        sys.exit(1)

    # Prefer accented match; also search unaccented (covers OCR diacritic glitches & unaccented user queries)
    where_clauses = []
    params = []

    if doc_id:
        where_clauses.append("s.doc_id = ?")
        params.append(doc_id)
    elif not include_superseded:
        # Exclude original 2016 law by default when searching globally (use luat-duoc-hop-nhat + luat-44-2024 instead)
        where_clauses.append("s.doc_id != 'luat-105-2016-qh13'")

    if sec_type:
        where_clauses.append("s.section_type = ?")
        params.append(sec_type)

    where_sql = (" AND " + " AND ".join(where_clauses)) if where_clauses else ""

    def run_fts(match_expr: str, cols_prefix: str):
        sql = f"""
            SELECT s.*, bm25(sections_fts, 0.5, 1.0, 1.0, 5.0, 4.0, 1.0, 1.0) AS score
            FROM sections_fts
            JOIN sections s ON s.id = sections_fts.rowid
            WHERE sections_fts MATCH ? {where_sql}
            ORDER BY score ASC
            LIMIT ?
        """
        return conn.execute(sql, [f"{cols_prefix}: ({match_expr})"] + params + [limit]).fetchall()

    # Try exact phrase first (accented, then ASCII), then token AND (accented, then ASCII)
    results = []
    seen_ids = set()

    def collect(match_expr: str, cols_prefix: str):
        if len(results) >= limit or not match_expr:
            return
        try:
            for r in run_fts(match_expr, cols_prefix):
                if r["id"] not in seen_ids:
                    seen_ids.add(r["id"])
                    results.append(r)
                    if len(results) >= limit:
                        break
        except sqlite3.OperationalError:
            pass

    accent_tokens = re.findall(r"[0-9a-zàáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]+", query.lower())
    ascii_tokens = re.findall(r"[0-9a-z]+", strip_accents(query).lower())
    if len(accent_tokens) >= 2:
        collect('"' + " ".join(accent_tokens) + '"', "{title content}")
    if len(ascii_tokens) >= 2:
        collect('"' + " ".join(ascii_tokens) + '"', "{title_ascii content_ascii}")
    collect(fts_accent, "{title content}")
    collect(fts_ascii, "{title_ascii content_ascii}")

    # If still empty with strict AND, retry with OR on ASCII tokens
    if not results:
        tokens = re.findall(r"[0-9a-z]+", strip_accents(query).lower())
        if len(tokens) > 1:
            or_expr = " OR ".join(f'"{t}"' for t in tokens)
            try:
                results = run_fts(or_expr, "{title_ascii content_ascii}")
            except sqlite3.OperationalError:
                results = []

    if not results:
        print(f"KHÔNG TÌM THẤY kết quả cho truy vấn: '{query}'" + (f" trong '{doc_id}'" if doc_id else "") + ".")
        print("Gợi ý: thử từ khóa ngắn hơn, không dấu, hoặc dùng --list-docs / --toc <doc_id>.")
        return

    print(f"=== KẾT QUẢ TRA CỨU ({len(results)} mục) CHO: '{query}' ===\n")
    docs_cache = {}
    for r in results:
        d = docs_cache.setdefault(
            r["doc_id"],
            conn.execute("SELECT * FROM documents WHERE doc_id = ?", (r["doc_id"],)).fetchone(),
        )
        print_section(r, d, full=full)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Tra cứu chính xác văn bản pháp luật y tế/dược trong corpus dự án."
    )
    parser.add_argument("--list-docs", action="store_true", help="Liệt kê toàn bộ văn bản trong corpus")
    parser.add_argument("--toc", metavar="DOC_ID", help="Xem mục lục (Chương, Điều, TTHC) của 1 văn bản")
    parser.add_argument("--doc", metavar="DOC_ID", help="Lọc theo doc_id (vd: nd-163-2025-nd-cp, nd-90-2026-nd-cp)")
    parser.add_argument("--dieu", "--article", dest="article", metavar="NUM", help="Tra chính xác số Điều / mã TTHC (vd: 33, 53a, B.1, PL-I)")
    parser.add_argument("--query", "-q", metavar="TEXT", help="Tìm kiếm toàn văn (hỗ trợ có dấu & không dấu)")
    parser.add_argument("--type", dest="sec_type", choices=["article", "tthc", "appendix", "toc", "preamble"], help="Lọc theo loại mục")
    parser.add_argument("--limit", "-n", type=int, default=5, help="Số kết quả tối đa (mặc định: 5)")
    parser.add_argument("--full", action="store_true", help="In toàn bộ nội dung không rút gọn")
    parser.add_argument("--include-original-2016", action="store_true", help="Bao gồm cả bản gốc Luật Dược 105/2016 (mặc định ưu tiên bản hợp nhất)")

    args = parser.parse_args()
    conn = connect_db()

    if args.list_docs:
        cmd_list_docs(conn)
    elif args.toc:
        cmd_toc(conn, args.toc)
    elif args.article:
        cmd_article(conn, args.doc, args.article)
    elif args.query:
        cmd_search(conn, args.query, args.doc, args.sec_type, args.limit, args.full, args.include_original_2016)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
