#!/usr/bin/env python3
"""
Batch document extractor & automated legal red-flag pre-scanner for `/kiem-tra`.
Supports checking 1 or MANY files (.pdf including scans, .docx, .txt, .md) or entire folders.

Reuses extraction + OCR helpers from `.agents/skills/them-luat/scripts/ingest_law.py`.
Outputs:
  - Per-file metadata (page count, extraction method, detected document type)
  - Automated red flags (superseded laws, misnamed laws, blank numbers/dates, outdated org names)
  - Extracted legal citations (`Điều X ... Luật/Nghị định/Thông tư/Quyết định ...`) for verification
  - Saved clean text files in a temporary audit folder so AI can read full text of any flagged file.
"""

import argparse
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
WORKSPACE = SCRIPT_DIR.parents[3]
INGEST_SCRIPT = WORKSPACE / ".agents" / "skills" / "them-luat" / "scripts" / "ingest_law.py"
INBOX_DIR = WORKSPACE / "can-kiem-tra"

SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md"}

# Superseded / repealed legal documents to flag immediately
SUPERSEDED_RULES = [
    (
        r"\b54/2017/NĐ-CP\b|\b54/2017/ND-CP\b",
        "HẾT HIỆU LỰC (từ 01/7/2025)",
        "Nghị định 54/2017/NĐ-CP đã bị thay thế bởi Nghị định 163/2025/NĐ-CP (Điều 129), chỉ còn áp dụng chuyển tiếp Điều 127 cho hồ sơ nộp trước 01/7/2025.",
    ),
    (
        r"\b88/2023/NĐ-CP\b|\b88/2023/ND-CP\b",
        "HẾT HIỆU LỰC (từ 01/7/2025)",
        "Nghị định 88/2023/NĐ-CP đã bị thay thế bởi Nghị định 163/2025/NĐ-CP (điểm d khoản 2 Điều 129).",
    ),
    (
        r"\b155/2018/NĐ-CP\b|\b155/2018/ND-CP\b",
        "BÃI BỎ PHẦN DƯỢC (từ 01/7/2025)",
        "Chương II và khoản 4 Điều 21 Nghị định 155/2018/NĐ-CP đã hết hiệu lực theo điểm c khoản 2 Điều 129 NĐ 163/2025/NĐ-CP.",
    ),
    (
        r"\b117/2020/NĐ-CP\b|\b117/2020/ND-CP\b",
        "HẾT HIỆU LỰC (từ 15/5/2026)",
        "Nghị định 117/2020/NĐ-CP đã bị thay thế hoàn toàn bởi Nghị định 90/2026/NĐ-CP (Điều 115), chỉ còn áp dụng chuyển tiếp Điều 116 cho hành vi kết thúc trước 15/5/2026.",
    ),
    (
        r"\b124/2021/NĐ-CP\b|\b124/2021/ND-CP\b",
        "BÃI BỎ PHẦN Y TẾ (từ 15/5/2026)",
        "Điều 2 và khoản 1 Điều 3 Nghị định 124/2021/NĐ-CP đã hết hiệu lực theo điểm b khoản 2 Điều 115 NĐ 90/2026/NĐ-CP.",
    ),
    (
        r"\b371/2025/NĐ-CP\b|\b371/2025/ND-CP\b",
        "BÃI BỎ ĐIỀU 2 (từ 15/5/2026)",
        "Điều 2 Nghị định 371/2025/NĐ-CP đã hết hiệu lực theo điểm c khoản 2 Điều 115 NĐ 90/2026/NĐ-CP.",
    ),
    (
        r"\b2416/QĐ-BYT\b|\b2416/QD-BYT\b|\b7867/QĐ-BYT\b|\b7867/QD-BYT\b|\b150/QĐ-BYT\b|\b150/QD-BYT\b",
        "BỊ BÃI BỎ (từ 01/7/2025)",
        "Các QĐ công bố TTHC cũ (2416/2017, 7867/2018, 150/2024) đã bị bãi bỏ bởi Quyết định 2278/QĐ-BYT (2025).",
    ),
    (
        r"\b110/2004/NĐ-CP\b|\b09/2010/NĐ-CP\b",
        "HẾT HIỆU LỰC (từ 05/3/2020)",
        "Đã bị thay thế bởi Nghị định 30/2020/NĐ-CP ngày 05/3/2020 về công tác văn thư.",
    ),
]

# Common citation / naming mistakes
NAMING_RULES = [
    (
        r"Thông tư\s*(?:số\s*)?131/2020|TT\s*131/2020",
        "NHẦM LOẠI VĂN BẢN",
        "131/2020/NĐ-CP là NGHỊ ĐỊNH của Chính phủ (ngày 02/11/2020), KHÔNG phải Thông tư!",
    ),
    (
        r"Luật Dược hợp nhất|VBHN\s*TT\s*11|VBHN\s*TT\s*02|VBHN\s*TT\s*03",
        "TRÍCH DẪN CHƯA ĐÚNG CHUẨN VBHN",
        "Văn bản hợp nhất không thay thế văn bản gốc khi trích dẫn chính thức; phải ghi số hiệu gốc kèm các văn bản sửa đổi, bổ sung.",
    ),
]


def load_ingest_module():
    spec = importlib.util.spec_from_file_location("ingest_law", str(INGEST_SCRIPT))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def collect_target_files(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    if not inputs:
        if INBOX_DIR.exists():
            inputs = [str(INBOX_DIR)]
        else:
            return []

    for raw_item in inputs:
        p = Path(raw_item).expanduser()
        if not p.is_absolute():
            p = (WORKSPACE / p).resolve()
        else:
            p = p.resolve()

        if not p.exists():
            print(f"[CẢNH BÁO] Không tìm thấy đường dẫn: {raw_item}", file=sys.stderr)
            continue
        if p.is_file():
            if p.suffix.lower() in SUPPORTED_EXTS and p.name.upper() != "README.TXT":
                files.append(p)
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                if (
                    child.is_file()
                    and child.suffix.lower() in SUPPORTED_EXTS
                    and child.name.upper() != "README.TXT"
                    and not child.name.startswith(".")
                ):
                    files.append(child)

    # Deduplicate preserving order
    seen = set()
    uniq = []
    for f in files:
        if f not in seen:
            seen.add(f)
            uniq.append(f)
    return uniq


def find_page_for_offset(text: str, pos: int) -> int:
    pages = list(re.finditer(r"<!-- PAGE (\d+) -->", text[:pos]))
    return int(pages[-1].group(1)) if pages else 1


def detect_doc_kind(text: str) -> str:
    head = text[:2000].upper()
    if re.search(r"(?m)^\s*BIÊN BẢN\b", head) or ("BIÊN BẢN" in head[:600] and ("VI PHẠM" in head or "KIỂM TRA" in head)):
        return "Biên bản kiểm tra / vi phạm hành chính"
    if re.search(r"(?m)^\s*QUYẾT ĐỊNH\s*$", head) and "XỬ PHẠT" in head[:900]:
        return "Quyết định xử phạt VPHC"
    if re.search(r"(?m)^\s*ĐƠN ĐỀ NGHỊ\b", head) or "PHIẾU TIẾP NHẬN" in head[:600] or "GIẤY XÁC NHẬN THỜI GIAN THỰC HÀNH" in head[:600]:
        return "Hồ sơ TTHC / Biểu mẫu đề nghị"
    if re.search(r"(?m)^\s*TỜ TRÌNH\s*$", head):
        return "Tờ trình hành chính"
    if re.search(r"(?m)^\s*QUYẾT ĐỊNH\s*$", head):
        return "Quyết định hành chính"
    if re.search(r"(?m)^\s*BÁO CÁO\s*$", head):
        return "Báo cáo"
    if re.search(r"(?m)^\s*THÔNG BÁO\s*$", head):
        return "Thông báo"
    if re.search(r"(?m)^\s*KẾ HOẠCH\s*$", head):
        return "Kế hoạch"
    if "V/V" in head[:900] or "KÍNH GỬI" in head[:900]:
        return "Công văn hành chính"
    return "Tài liệu / Văn bản khác"


def scan_red_flags(text: str) -> dict:
    flags = []

    # 1. Superseded laws
    for pattern, severity, detail in SUPERSEDED_RULES:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            page = find_page_for_offset(text, m.start())
            snippet = " ".join(text[max(0, m.start() - 45):min(len(text), m.end() + 65)].split())
            flags.append({
                "category": "Hiệu lực văn bản",
                "severity": severity,
                "match": m.group(0),
                "page": page,
                "snippet": snippet,
                "note": detail,
            })

    # 2. Naming / citation format mistakes
    for pattern, severity, detail in NAMING_RULES:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            page = find_page_for_offset(text, m.start())
            snippet = " ".join(text[max(0, m.start() - 45):min(len(text), m.end() + 65)].split())
            flags.append({
                "category": "Tên gọi / Cách trích dẫn",
                "severity": severity,
                "match": m.group(0),
                "page": page,
                "snippet": snippet,
                "note": detail,
            })

    # 3. Blank number / date on page 1 (draft / unsigned check)
    head = text[:1600]
    if re.search(r"Số\s*:\s*(?:\.{2,}|\s{3,})/", head):
        flags.append({
            "category": "Thể thức / Tính hoàn chỉnh",
            "severity": "CHƯA ĐIỀN SỐ VĂN BẢN",
            "match": "Số: .../...",
            "page": 1,
            "snippet": "Phần Số ký hiệu ở trang 1 đang để trống (bản dự thảo hoặc chưa vào số).",
            "note": "Kiểm tra lại trước khi ban hành chính thức theo NĐ 30/2020/NĐ-CP.",
        })
    if re.search(r"ngày\s+(?:\.{2,}|\s{2,})\s*tháng\s+(?:\.{2,}|\s{2,})\s*năm", head, re.IGNORECASE):
        flags.append({
            "category": "Thể thức / Tính hoàn chỉnh",
            "severity": "CHƯA ĐIỀN NGÀY BAN HÀNH",
            "match": "ngày ... tháng ... năm ...",
            "page": 1,
            "snippet": "Phần ngày tháng năm ban hành ở trang 1 đang để trống.",
            "note": "Cần điền đủ ngày tháng năm theo NĐ 30/2020/NĐ-CP (ngày 01-09 và tháng 01-02 phải ghi thêm số 0 phía trước).",
        })

    # 4. Extract all legal citations present for AI cross-verification against corpus
    cit_patterns = [
        r"(?:điểm\s+[a-zđ]\s+)?(?:khoản\s+\d+\s+)?Điều\s+\d+[a-z]?\s+(?:Luật|Nghị định|Thông tư|Quyết định)[^\n;,\.]{0,70}",
        r"(?:Luật|Nghị định|Thông tư|Quyết định)\s+(?:số\s+)?\d+/\d{4}/[A-ZĐ0-9\-]+",
        r"Quyết định\s+(?:số\s+)?\d+/QĐ-[A-ZĐ]+",
    ]
    citations_found = []
    seen_cit = set()
    for pat in cit_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            val = " ".join(m.group(0).split())
            k = val.lower()
            if k not in seen_cit:
                seen_cit.add(k)
                citations_found.append({
                    "citation": val,
                    "page": find_page_for_offset(text, m.start()),
                })

    # Deduplicate flags by (severity, match, page)
    uniq_flags = []
    seen_f = set()
    for f in flags:
        key = (f["severity"], f["match"].lower(), f["page"])
        if key not in seen_f:
            seen_f.add(key)
            uniq_flags.append(f)

    return {
        "flags": uniq_flags,
        "citations_found": citations_found[:40],
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Trích xuất & quét nhanh lỗi pháp lý cho 1 hoặc nhiều file PDF/Word/Text."
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        help="Danh sách file hoặc thư mục cần kiểm tra (nếu bỏ trống sẽ tự quét thư mục `can-kiem-tra/`)",
    )
    parser.add_argument("--force-ocr", action="store_true", help="Ép chạy OCR cho file PDF")
    parser.add_argument("--max-pages", type=int, default=None, help="Giới hạn số trang mỗi file (mặc định: toàn bộ)")
    parser.add_argument("--dump-text", action="store_true", help="In toàn bộ nội dung text trích xuất (phù hợp khi kiểm tra 1-2 file ngắn)")
    parser.add_argument("--out-dir", help="Thư mục lưu file text trích xuất để AI đọc chi tiết từng file")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Xuất kết quả dạng JSON")
    args = parser.parse_args()

    files = collect_target_files(args.inputs)
    if not files:
        print("KHÔNG TÌM THẤY FILE CẦN KIỂM TRA.")
        print(f"Gợi ý: thả 1 hoặc nhiều file PDF/Word vào `{INBOX_DIR}` hoặc truyền trực tiếp đường dẫn file.")
        sys.exit(0)

    ingest = load_ingest_module()
    out_dir = Path(args.out_dir) if args.out_dir else Path(tempfile.mkdtemp(prefix="audit_pdf_"))
    out_dir.mkdir(parents=True, exist_ok=True)

    report = []
    for idx, fpath in enumerate(files, 1):
        print(f"[{idx}/{len(files)}] Đang đọc: {fpath.name} ...", file=sys.stderr)
        try:
            text, method = ingest.extract_any_file(fpath, max_pages=args.max_pages, force_ocr=args.force_ocr)
            pages = len(re.findall(r"<!-- PAGE \d+ -->", text)) or 1
            kind = detect_doc_kind(text)
            scan = scan_red_flags(text)
            txt_out = out_dir / f"{idx:02d}_{fpath.stem}.txt"
            txt_out.write_text(text, encoding="utf-8")
            report.append({
                "index": idx,
                "file_name": fpath.name,
                "file_path": str(fpath),
                "extracted_text_path": str(txt_out),
                "method": method,
                "pages": pages,
                "chars": len(text),
                "detected_kind": kind,
                "red_flags": scan["flags"],
                "citations_found": scan["citations_found"],
                "preview": text[:1200],
                "error": None,
            })
        except Exception as e:
            report.append({
                "index": idx,
                "file_name": fpath.name,
                "file_path": str(fpath),
                "extracted_text_path": None,
                "method": "error",
                "pages": 0,
                "chars": 0,
                "detected_kind": "Lỗi đọc file",
                "red_flags": [],
                "citations_found": [],
                "preview": "",
                "error": str(e),
            })

    if args.as_json:
        print(json.dumps({"out_dir": str(out_dir), "total_files": len(report), "files": report}, ensure_ascii=False, indent=2))
        return

    print(f"=== KẾT QUẢ QUÉT SƠ BỘ {len(report)} FILE (Text lưu tại: {out_dir}) ===\n")
    for item in report:
        print("=" * 88)
        print(f"[{item['index']}/{len(report)}] FILE: {item['file_name']}")
        if item["error"]:
            print(f"  LỖI ĐỌC FILE: {item['error']}\n")
            continue
        print(f"  Loại tài liệu : {item['detected_kind']} | Số trang: {item['pages']} | Cách đọc: {item['method']}")
        print(f"  Text đầy đủ   : {item['extracted_text_path']} ({item['chars']} ký tự)")
        if item["red_flags"]:
            print(f"  CẢNH BÁO TỰ ĐỘNG ({len(item['red_flags'])} lỗi):")
            for fl in item["red_flags"]:
                print(f"    - [Tr.{fl['page']}] {fl['severity']} ({fl['category']}): '{fl['match']}'")
                print(f"      Đoạn trích: ...{fl['snippet']}...")
                print(f"      Ghi chú   : {fl['note']}")
        else:
            print("  CẢNH BÁO TỰ ĐỘNG: Chưa thấy lỗi viện dẫn văn bản hết hiệu lực (vẫn cần AI đọc chi tiết đối chiếu nội dung!).")
        if item["citations_found"]:
            cits = ", ".join(f"{c['citation']} (tr.{c['page']})" for c in item["citations_found"][:15])
            print(f"  CÁC CĂN CỨ PHÁP LÝ ĐƯỢC TRÍCH TRONG FILE ({len(item['citations_found'])}): {cits}")
        if args.dump_text:
            print("\n--- NỘI DUNG TRÍCH XUẤT ---")
            print(Path(item["extracted_text_path"]).read_text(encoding="utf-8"))
        print()


if __name__ == "__main__":
    main()
