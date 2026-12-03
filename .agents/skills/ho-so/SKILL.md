---
name: ho-so
description: >-
  Tra cứu thành phần hồ sơ, biểu mẫu, trình tự thực hiện, thời hạn giải quyết, phí/lệ phí
  và thẩm quyền giải quyết 48 thủ tục hành chính mới lĩnh vực dược theo Quyết định 2278/QĐ-BYT
  (2025), Nghị định 163/2025/NĐ-CP và cơ cấu Sở Y tế tỉnh Lâm Đồng (QĐ 168/QĐ-UBND). Dùng lệnh
  /ho-so hoặc tự động kích hoạt khi hỏi về hồ sơ CCHN dược, cấp phép nhà thuốc/quầy thuốc/bán buôn,
  xuất nhập khẩu thuốc, mua thuốc kiểm soát đặc biệt, quảng cáo thuốc, công bố giá thuốc.
---

# Tra cứu Hồ sơ & Thủ tục Hành chính Dược (`/ho-so`)

> **HIỆU LỰC**: Áp dụng **Quyết định số 2278/QĐ-BYT (2025)** (48 TTHC mới: 11 cấp Tỉnh + 37 cấp Trung ương) và **Nghị định số 163/2025/NĐ-CP ngày 29/6/2025** (hiệu lực từ **01/7/2025**). Đã bãi bỏ NĐ 54/2017, NĐ 88/2023 và các QĐ 2416/2017, 7867/2018, 150/2024.

## Quy trình tương tác từng bước (Guided Workflow)

### Bước 1: Xác định đúng thủ tục (hỏi nhanh nếu người dùng mới gõ `/ho-so` trống)
- Nếu người dùng chỉ gõ `/ho-so` chưa nêu rõ thủ tục, dùng `ask_question` gợi ý các nhóm phổ biến tại Sở Y tế / Bộ Y tế:
  1. Cấp / cấp lại / điều chỉnh **Chứng chỉ hành nghề dược** (Sở Y tế — `B.5`–`B.8`)
  2. Cấp mới / cấp lại / điều chỉnh **Giấy chứng nhận đủ ĐKKDD** (nhà thuốc, quầy thuốc, cơ sở bán buôn — `B.1`, `B.10`)
  3. **Thuốc kiểm soát đặc biệt** (cho phép mua / xuất nhập khẩu — `B.3`, `B.11`, `A.2`, `A.6`–`A.8`...)
  4. **Thủ tục cấp Bộ Y tế** (chuỗi nhà thuốc `A.1`, quảng cáo thuốc `A.16`–`A.17`, công bố giá `A.34`, xuất nhập khẩu...)
- Nếu người dùng đã nêu rõ thủ tục: **bỏ qua Bước 1**, vào thẳng Bước 2.

### Bước 2: Định vị mã TTHC & đọc nguyên văn (chạy ngầm)
1. Tra bảng 48 thủ tục tại [tthc-catalog.md](./references/tthc-catalog.md) để lấy đúng mã (`B.1`–`B.11` cho cấp Tỉnh / Sở Y tế; `A.1`–`A.37` cho cấp Trung ương / Bộ Y tế).
2. Chạy tra cứu nguyên văn:
   ```bash
   # Đọc toàn văn TTHC theo mã (vd: B.1, B.5, B.10, A.16)
   python3 .agents/skills/tra-luat/scripts/search_law.py --doc qd-2278-qd-byt-2025 --dieu B.1

   # Kiểm tra TTHC đã bị bãi bỏ (Phần I mục 2)
   python3 .agents/skills/tra-luat/scripts/search_law.py --doc qd-2278-qd-byt-2025 --dieu PHAN-I

   # Đối chiếu điều khoản chi tiết & biểu mẫu trong NĐ 163/2025
   python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-163-2025-nd-cp --query "<tên thủ tục>" --limit 3
   python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-163-2025-nd-cp-phu-luc --query "<tên mẫu>" --limit 3
   ```
3. Nếu hồ sơ nộp tại **Sở Y tế tỉnh Lâm Đồng**, đối chiếu thêm `qd-168-qd-ubnd-2025` (đầu mối chuyên môn: **Phòng Nghiệp vụ Dược**, khoản 2 Điều 1 QĐ 168/QĐ-UBND ngày 04/7/2025).

### Bước 3: Xuất Checklist hồ sơ rõ ràng, dễ đối chiếu khi tiếp nhận/nộp
Trình bày sạch đẹp bằng tiếng Việt văn phòng (ẩn lệnh kỹ thuật), đủ **7 mục**:
1. **Tên thủ tục & Cơ quan giải quyết** (ghi rõ cấp Sở Y tế hay Bộ Y tế; nêu rõ **Phòng Nghiệp vụ Dược** nếu tại Sở Y tế Lâm Đồng).
2. **Cách thức nộp hồ sơ** (trực tuyến / trực tiếp / bưu chính).
3. **Checklist thành phần hồ sơ** (kẻ bảng hoặc checkbox rõ ràng: *Tên giấy tờ | Số lượng | Bản chính hay bản sao | Số hiệu Mẫu Phụ lục NĐ 163/2025*).
4. **Trình tự thực hiện** (Bước 1 → Bước 2 → Bước 3...).
5. **Thời hạn giải quyết** (nêu rõ cả thời hạn thông báo sửa đổi, bổ sung và thời hạn trả kết quả).
6. **Phí, lệ phí** (nêu rõ số tiền theo QĐ 2278 hoặc *"Không quy định"*).
7. **Căn cứ pháp lý chuẩn**: dẫn đồng thời **Điều ... NĐ 163/2025/NĐ-CP**, **Thủ tục ... QĐ 2278/QĐ-BYT (2025)** (và Điều ... Luật Dược nếu cần).

## Tài liệu tham chiếu
- [tthc-catalog.md](./references/tthc-catalog.md) — Danh mục đầy đủ 48 TTHC mới (11 cấp Tỉnh + 37 cấp Trung ương).
