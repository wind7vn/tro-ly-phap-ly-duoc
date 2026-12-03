---
name: them-luat
description: >-
  Thêm hoặc cập nhật văn bản pháp luật mới (file PDF kể cả bản scan, file Word .docx, file text
  hoặc văn bản dán trực tiếp) vào kho tra cứu của dự án, tự động OCR, chuẩn hóa theo Điều/Khoản,
  cập nhật mục lục và chỉ mục tìm kiếm để các lệnh /tra-luat, /xu-phat, /ho-so, /gpp, /soan-van-ban
  dùng được ngay. Dùng lệnh /them-luat hoặc kích hoạt khi người dùng muốn nạp thêm Thông tư, Nghị
  định, Luật, Quyết định mới vào dự án.
---

# Thêm Văn bản Pháp luật Mới vào Kho Dự án (`/them-luat`)

Skill này giúp người dùng **không biết lập trình** tự thêm bất kỳ văn bản pháp luật mới nào (Luật, Nghị định, Thông tư, Quyết định, Công văn hướng dẫn...) chỉ bằng cách gửi file hoặc dán nội dung. Toàn bộ quá trình OCR, tách `Chương / Điều / Phụ lục` và cập nhật chỉ mục tìm kiếm đều do AI tự chạy ngầm.

## Quy trình tương tác từng bước (Guided Workflow)

### Bước 1: Tiếp nhận tài liệu đầu vào
1. **Nếu người dùng gửi kèm file / đường dẫn file** (`.pdf`, `.docx`, `.txt`, `.md`): dùng ngay file đó.
2. **Nếu người dùng dán trực tiếp nội dung văn bản vào khung chat**: lưu tạm vào `raw/<ten-file>.txt` rồi nạp bình thường.
3. **Nếu người dùng chỉ gõ `/them-luat` trống (chưa gửi file hay nội dung)**:
   - Chạy ngầm kiểm tra xem trong thư mục `raw/` có file mới nào chưa nạp vào kho không:
     ```bash
     python3 .agents/skills/them-luat/scripts/ingest_law.py --scan-raw
     ```
   - Nếu thấy file mới trong `raw/` → hỏi người dùng xác nhận có muốn nạp các file đó không.
   - Nếu chưa thấy file mới nào → hướng dẫn ngắn gọn bằng ngôn ngữ văn phòng (không nói thuật ngữ IT):
     > *"Anh/chị có thể thêm văn bản mới theo 1 trong 3 cách:*
     > *1. Kéo thả file **PDF** (kể cả file scan) hoặc **Word (.docx)** thẳng vào khung chat này.*
     > *2. Copy file vào thư mục **`raw`** trong thư mục dự án rồi nhắn lại **`/them-luat`**.*
     > *3. Hoặc dán trực tiếp nội dung văn bản vào đây."*

### Bước 2: Đọc nhanh trang đầu & nhận diện thông tin pháp lý (chạy ngầm)
```bash
python3 .agents/skills/them-luat/scripts/ingest_law.py --probe "<đường_dẫn_file>"
```
- Nếu thấy text trích xuất bị lỗi dấu tiếng Việt nặng (PDF có lớp OCR sẵn bị hỏng) → chạy lại với cờ `--force-ocr` để OCR sạch lại.
- Đọc kỹ kết quả `--probe` để xác định chính xác:
  - **Loại văn bản & số hiệu** (kiểm tra kỹ nội dung trang 1, **KHÔNG** tin tên file để tránh nhầm Nghị định thành Thông tư!).
  - **Ngày ban hành, ngày có hiệu lực, cơ quan ban hành, trích yếu đầy đủ**.
  - **Văn bản này có thay thế hoặc sửa đổi văn bản nào đang có trong kho không?** (kiểm tra danh sách hiện có bằng `python3 .agents/skills/tra-luat/scripts/search_law.py --list-docs`).
- Chọn thư mục nhóm (`--subdir`) phù hợp:
  - `01-luat-duoc` (Luật Dược & luật sửa đổi)
  - `02-nd-163-2025` (Nghị định hướng dẫn Luật Dược)
  - `03-xu-phat-y-te` (Xử phạt VPHC y tế/dược)
  - `04-gpp-gdp` (Thực hành tốt GPP/GDP/GSP/GMP/GLP)
  - `05-duoc-lam-sang` (Dược lâm sàng)
  - `06-tthc-van-thu` (TTHC, cơ cấu tổ chức, công tác văn thư)
  - `07-van-ban-bo-sung` (Các Thông tư/Nghị định/Quyết định chuyên đề mới khác)

### Bước 3: Nạp văn bản & tự động dựng lại chỉ mục (chạy ngầm)
- Nếu mọi thông tin trên trang 1 đã rõ ràng 100%, **nạp luôn không cần hỏi rườm rà**. Chỉ hỏi lại 1 câu ngắn nếu thiếu ngày hiệu lực hoặc không rõ văn bản có thay thế văn bản cũ nào không.
- Chạy lệnh nạp chuẩn hóa + rebuild toàn bộ `corpus/catalog.yaml` và `corpus/index.sqlite`:
  ```bash
  python3 .agents/skills/them-luat/scripts/ingest_law.py \
    --input "<đường_dẫn_file>" \
    --doc-id "<mã-không-dấu-vd-tt-15-2026-tt-byt>" \
    --subdir "<nhóm-thư-mục>" \
    --doc-type "<Luật|Nghị định|Thông tư|Quyết định|Văn bản hợp nhất>" \
    --doc-number "<số hiệu vd: 15/2026/TT-BYT>" \
    --official-citation "<chuỗi trích dẫn chuẩn đầy đủ>" \
    --short-name "<tên ngắn gọn>" \
    --title "<trích yếu đầy đủ>" \
    --issuing-agency "<cơ quan ban hành>" \
    --issue-date "<YYYY-MM-DD>" \
    --effective-date "<YYYY-MM-DD>" \
    --legal-level <1|2|3|4> \
    --status "active" \
    --supersedes "<số hiệu văn bản bị thay thế nếu có>" \
    --citation-note "<lưu ý hiệu lực/thay thế>"
  ```
  *(Thêm `--force-ocr` nếu bước `--probe` thấy text layer bị lỗi dấu).*

### Bước 4: Đồng bộ tài liệu tham chiếu (nếu có thay đổi quan trọng)
1. **Nếu văn bản mới thay thế hoặc sửa đổi 1 văn bản đang có trong `corpus/`**:
   - Cập nhật trường `status` (`superseded` hoặc `amended`), `amended_by`, `citation_note` trong YAML frontmatter của file cũ trong `corpus/`, rồi chạy lại:
     ```bash
     python3 .agents/skills/them-luat/scripts/ingest_law.py --rebuild-only
     ```
2. **Cập nhật bảng ánh xạ** để mọi skill đều nhận diện văn bản mới ngay lập tức:
   - Thêm 1 dòng vào `.agents/skills/tra-luat/references/citation-rules.md` và `topic-routing.md`.
   - Thêm 1 dòng vào danh sách văn bản cuối file `HUONG-DAN-SU-DUNG.md`.

### Bước 5: Kiểm chứng & báo kết quả ngắn gọn cho người dùng
1. Chạy thử 1 lệnh kiểm chứng (ẩn với người dùng):
   ```bash
   python3 .agents/skills/tra-luat/scripts/search_law.py --doc <doc_id> --dieu 1
   ```
2. Thông báo kết quả thật gọn gàng, dễ hiểu (không hiện code/lệnh Python):
   - **Tên & số hiệu chuẩn** của văn bản vừa thêm, ngày ban hành, ngày hiệu lực.
   - **Số Điều / Phụ lục** đã nhận diện được (và ghi chú nếu có văn bản cũ nào vừa được đánh dấu hết hiệu lực/được sửa đổi).
   - Xác nhận ngay: *"Từ bây giờ anh/chị có thể tra cứu hoặc dùng các lệnh `/tra-luat`, `/xu-phat`, `/ho-so`, `/gpp`, `/soan-van-ban` với văn bản mới này ngay lập tức!"*
   - *(Lưu ý: nếu đây là máy có kết nối GitHub quản trị và người dùng muốn chia sẻ sang máy khác, hỏi nhẹ: "Anh/chị có muốn đẩy bản cập nhật này lên GitHub để máy khác chạy lại lệnh cài đặt là có luôn không?" — chỉ push khi người dùng đồng ý).*
