---
name: kiem-tra
description: >-
  Kiểm tra, rà soát tính hợp pháp của 1 hoặc nhiều file PDF (kể cả bản scan), file Word (.docx)
  hoặc cả thư mục tài liệu (công văn, tờ trình, quyết định, biên bản kiểm tra/xử phạt, hồ sơ TTHC,
  hồ sơ GPP/GDP) so với bộ luật hiện hành trong dự án (Luật Dược 105/2016 + 44/2024, NĐ 163/2025,
  NĐ 90/2026, QĐ 2278/QĐ-BYT, TT 02/2018 & TT 03/2018 đến TT 11/2025, NĐ 131/2020, NĐ 30/2020 và
  QĐ 168/QĐ-UBND Sở Y tế Lâm Đồng). Dùng lệnh /kiem-tra hoặc tự động kích hoạt khi người dùng gửi
  1 hoặc nhiều file PDF/Word yêu cầu kiểm tra xem đã đúng luật chưa.
---

# Kiểm tra & Rà soát Pháp lý 1 hoặc Nhiều File PDF / Word (`/kiem-tra`)

Skill này cho phép người dùng **không biết code** rà soát cùng lúc **1 hoặc hàng loạt file PDF (kể cả file scan), file Word `.docx`, hoặc cả thư mục** để phát hiện lỗi trích luật hết hiệu lực, sai Điều/Khoản/mức phạt, thiếu hồ sơ TTHC, sai thẩm quyền hoặc sai thể thức văn bản.

## Quy trình kiểm tra hàng loạt (4 bước)

### Bước 1: Thu thập danh sách file cần kiểm tra
1. **Nếu người dùng kéo thả / gửi kèm 1 hoặc nhiều file (hoặc 1 đường dẫn thư mục)**: đưa toàn bộ đường dẫn vào script ở Bước 2.
2. **Nếu người dùng chỉ gõ `/kiem-tra` trống (chưa đính kèm file)**:
   - Chạy ngầm kiểm tra thư mục `can-kiem-tra/` trong dự án:
     ```bash
     python3 .agents/skills/kiem-tra/scripts/extract_audit.py
     ```
   - Nếu `can-kiem-tra/` đang trống → hướng dẫn thật ngắn gọn bằng ngôn ngữ văn phòng:
     > *"Anh/chị có thể kiểm tra 1 hoặc nhiều file PDF/Word cùng lúc theo 1 trong 2 cách:*
     > *1. **Kéo thả trực tiếp** 1 hoặc nhiều file PDF (kể cả bản scan) / Word vào ô chat này rồi nhấn Gửi.*
     > *2. **Copy cả loạt file** vào thư mục **`can-kiem-tra`** trong thư mục dự án rồi gõ lại **`/kiem-tra`**."*

### Bước 2: Trích xuất nội dung & quét lỗi tự động hàng loạt (chạy ngầm)
Chạy script [extract_audit.py](./scripts/extract_audit.py) cho **tất cả các file** trong 1 lần gọi:
```bash
# Kiểm tra nhiều file cụ thể (hoặc truyền đường dẫn 1 thư mục chứa nhiều PDF)
python3 .agents/skills/kiem-tra/scripts/extract_audit.py "<file_1.pdf>" "<file_2.pdf>" ...

# Hoặc quét toàn bộ thư mục can-kiem-tra/
python3 .agents/skills/kiem-tra/scripts/extract_audit.py
```
- Script tự động:
  1. Đọc `.pdf` text, tự chạy OCR tiếng Việt với `.pdf` scan ảnh, đọc `.docx` / `.txt` / `.md`.
  2. Lưu bản text sạch của từng file vào thư mục tạm (in ra đường dẫn `Text đầy đủ: ...`) để đọc chi tiết mà không làm tràn ngữ cảnh.
  3. Quét sẵn các cảnh báo cứng: viện dẫn văn bản hết hiệu lực (`NĐ 54/2017`, `NĐ 88/2023`, `NĐ 117/2020`, `QĐ 2416/2017`, `QĐ 7867/2018`, `QĐ 150/2024`...), gọi nhầm *"Thông tư 131/2020"*, trích cụt *"VBHN TT11"* / *"Luật Dược hợp nhất"*, để trống số/ngày ký, và liệt kê mọi căn cứ pháp lý xuất hiện trong từng file.

### Bước 3: Đối chiếu sâu từng file với kho luật hiện hành (`search_law.py`)
**KHÔNG dừng lại ở kết quả quét sơ bộ!** Với mỗi file, đọc nội dung text đã trích xuất (từ đường dẫn `extracted_text_path`) và dùng `search_law.py` kiểm chứng kỹ **5 tiêu chí**:
```bash
python3 .agents/skills/tra-luat/scripts/search_law.py --doc <doc_id> --dieu <số>
python3 .agents/skills/tra-luat/scripts/search_law.py --query "<từ khóa>" --limit 5
```
1. **Hiệu lực văn bản viện dẫn**: Có trích nhầm văn bản đã bị thay thế/bãi bỏ không? Nếu thuộc diện chuyển tiếp (Điều 127 NĐ 163/2025 hoặc Điều 116 NĐ 90/2026) thì ghi rõ điều kiện được phép dùng.
2. **Đúng Điều / Khoản / Điểm / Con số**: Đối chiếu nguyên văn từng Điều được nêu trong file PDF (mức phạt tiền, hệ số cá nhân/hộ kinh doanh vs. tổ chức tại Điều 2 & Điều 4 NĐ 90/2026, hình thức phạt bổ sung, thời hạn ngày làm việc, mức phí...).
3. **Đầy đủ nội dung theo loại tài liệu**:
   - *Hồ sơ TTHC* → đối chiếu checklist đủ giấy tờ & số hiệu Mẫu Phụ lục theo **QĐ 2278/QĐ-BYT** + **NĐ 163/2025**.
   - *Biên bản / QĐ xử phạt* → đối chiếu đủ hành vi, khung tiền, phạt bổ sung, khắc phục hậu quả & thẩm quyền **NĐ 90/2026**.
   - *Hồ sơ / Biên bản GPP, GDP, Dược lâm sàng* → đối chiếu **TT 02/2018**, **TT 03/2018** *(đến TT 11/2025)*, **NĐ 131/2020**.
4. **Thẩm quyền & Cơ cấu tổ chức**: Đúng cấp thẩm quyền (Sở Y tế vs. Bộ Y tế vs. UBND tỉnh) và đúng tên gọi phòng chuyên môn/đơn vị trực thuộc **Sở Y tế tỉnh Lâm Đồng** theo **Điều 1 QĐ 168/QĐ-UBND ngày 04/7/2025**.
5. **Thể thức & Kỹ thuật trình bày**: Kiểm tra nhanh theo **NĐ 30/2020/NĐ-CP** (Quốc hiệu, số ký hiệu, ngày tháng, thứ bậc sắp xếp căn cứ, thẩm quyền ký `KT.`/`TL.`, nơi nhận).

### Bước 4: Trình bày báo cáo kiểm tra gọn gàng (ẩn chi tiết kỹ thuật)
- **Khi kiểm tra từ 2 file trở lên**, luôn mở đầu bằng **Bảng tổng hợp toàn bộ các file**:
  | STT | Tên file | Loại tài liệu | Đánh giá | Tóm tắt lỗi chính |
  | :--- | :--- | :--- | :--- | :--- |
  | 1 | `...` | ... | Đạt / Cần sửa / Sai luật | ... |
- **Chi tiết từng file có lỗi**: trình bày theo bảng rõ ràng dễ sửa:
  - **Vị trí (Trang mấy / Mục nào)**
  - **Nội dung đang ghi trong PDF**
  - **Lỗi / Chưa đảm bảo luật** (ghi rõ `Điểm ... Khoản ... Điều ... [Số hiệu văn bản]`)
  - **Gợi ý câu chữ sửa lại chuẩn** *(để người dùng copy sửa ngay)*
- **Nếu file PDF có nội dung thuộc lĩnh vực ngoài bộ 12 văn bản của dự án**: nói rõ *"Nội dung này nằm ngoài bộ văn bản tham khảo hiện có của dự án (có thể bổ sung bằng lệnh `/them-luat`)"* thay vì tự suy đoán.
- **Mẹo khi số lượng file lớn (≥ 5 file)**: sau khi tóm tắt xong trên chat, hỏi nhẹ người dùng có muốn lưu thành file báo cáo `bao-cao-kiem-tra.md` trong dự án để dễ in/gửi không.
