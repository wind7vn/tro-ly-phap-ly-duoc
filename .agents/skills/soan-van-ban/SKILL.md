---
name: soan-van-ban
description: >-
  Soạn thảo hoàn chỉnh hoặc rà soát lỗi thể thức văn bản hành chính (công văn, tờ trình,
  quyết định, báo cáo, biên bản, thông báo, kế hoạch) chuẩn Nghị định 30/2020/NĐ-CP ngày 05/3/2020
  và đúng cơ cấu tổ chức, tên gọi phòng chuyên môn, đơn vị trực thuộc của Sở Y tế tỉnh Lâm Đồng
  theo Quyết định 168/QĐ-UBND ngày 04/7/2025. Dùng lệnh /soan-van-ban hoặc tự động kích hoạt khi
  cần soạn hoặc kiểm tra thể thức văn bản.
---

# Soạn thảo & Rà soát Văn bản Hành chính (`/soan-van-ban`)

## Quy trình tương tác từng bước (Guided Workflow)

### Bước 1: Hỏi nhanh yêu cầu (chỉ khi người dùng gõ `/soan-van-ban` trống hoặc thiếu thông tin)
Nếu người dùng chưa nêu rõ, hỏi ngắn gọn (ưu tiên `ask_question` chọn nhanh):
1. **Bạn muốn làm gì?**: *Soạn mới văn bản* hay *Rà soát lỗi thể thức & căn cứ pháp lý của văn bản có sẵn*?
2. **Loại văn bản**: *Công văn*, *Tờ trình*, *Quyết định*, *Báo cáo*, *Thông báo*, *Biên bản* hay *Kế hoạch*?
3. **Đơn vị ban hành / Phòng tham mưu** *(mặc định: Sở Y tế tỉnh Lâm Đồng — Phòng Nghiệp vụ Dược)* và **nội dung chính / đối tượng nhận**.

### Bước 2: Kiểm chứng thể thức, cơ cấu tổ chức & toàn bộ căn cứ pháp lý (chạy ngầm)
```bash
# 1. Kiểm tra thể thức, ký hiệu, quyền hạn ký (KT./TL./TUQ.) theo NĐ 30/2020/NĐ-CP
python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-30-2020-nd-cp --query "<loại văn bản / thể thức>" --limit 4

# 2. Kiểm tra chính xác tên phòng chuyên môn & đơn vị trực thuộc Sở Y tế tỉnh Lâm Đồng
python3 .agents/skills/tra-luat/scripts/search_law.py --doc qd-168-qd-ubnd-2025 --dieu 1

# 3. Kiểm chứng nguyên văn TẤT CẢ văn bản pháp luật sẽ đưa vào phần "Căn cứ..."
python3 .agents/skills/tra-luat/scripts/search_law.py --query "<chủ đề nội dung văn bản>" --limit 5
```
Các đầu mối chuẩn của **Sở Y tế tỉnh Lâm Đồng** theo **Điều 1 Quyết định số 168/QĐ-UBND ngày 04/7/2025**:
- **7 Phòng chuyên môn**: Văn phòng Sở; Phòng Tổ chức cán bộ; Phòng Kế hoạch - Tài chính; Phòng Nghiệp vụ Y; **Phòng Nghiệp vụ Dược**; Phòng Bảo trợ xã hội - Trẻ em; **Phòng Kiểm tra - Pháp chế**.
- **2 Chi cục**: Chi cục Dân số tỉnh Lâm Đồng; Chi cục An toàn vệ sinh thực phẩm tỉnh Lâm Đồng.
- **Các đơn vị sự nghiệp công lập**: luôn tra nguyên văn Điều 1 `qd-168-qd-ubnd-2025` để ghi đúng chính tả tên Bệnh viện, CDC, Trung tâm Kiểm nghiệm, Trung tâm Y tế khu vực sau sáp nhập (Lâm Đồng – Bình Thuận – Đắk Nông).

### Bước 3: Xuất văn bản hoàn chỉnh chuẩn NĐ 30/2020/NĐ-CP (sẵn sàng copy dán vào Word)
Đảm bảo đầy đủ và đúng kỹ thuật trình bày NĐ 30/2020/NĐ-CP:
1. **Phần đầu**: Cơ quan chủ quản (`ỦY BAN NHÂN DÂN TỈNH LÂM ĐỒNG`) & cơ quan ban hành (`SỞ Y TẾ`), Quốc hiệu & Tiêu ngữ, Số & ký hiệu (vd: `Số: .../SYT-NVD`), Địa danh & ngày tháng năm (`Lâm Đồng, ngày ... tháng ... năm ...`), Tên loại & trích yếu nội dung.
2. **Phần Căn cứ** *(với Quyết định / Tờ trình / Kế hoạch)*: sắp xếp đúng thứ bậc từ cao xuống thấp (`Luật → Nghị định → Thông tư → Quyết định`), ghi **đúng số hiệu, ngày ban hành, cơ quan ban hành, trích yếu** đã kiểm chứng từ `corpus/`, tuyệt đối không viện dẫn văn bản đã hết hiệu lực (NĐ 54/2017, NĐ 117/2020...).
3. **Phần Nội dung**: văn phong hành chính chuẩn mực, rõ ràng, chặt chẽ.
4. **Phần kết**: Chức vụ, thẩm quyền ký (`GIÁM ĐỐC` hoặc `KT. GIÁM ĐỐC / PHÓ GIÁM ĐỐC`), `Nơi nhận` (đúng tên phòng/đơn vị theo QĐ 168/QĐ-UBND) và `Lưu: VT, NVD`.
5. Cuối câu trả lời, kèm một mục nhỏ **"Lưu ý thể thức khi dàn trang Word (NĐ 30/2020)"** (font Times New Roman, cỡ chữ 13–14, căn lề chuẩn) để người không rành văn thư vẫn định dạng chuẩn 100%.
