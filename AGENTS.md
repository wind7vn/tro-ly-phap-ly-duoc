# Quy tắc tra cứu, trích dẫn pháp luật & Giao tiếp người dùng văn phòng (Chỉ áp dụng trong dự án này)

Người dùng cuối của dự án này là **cán bộ, chuyên viên ngành Y tế / Dược không biết lập trình**. Mọi câu trả lời, phân tích hoặc văn bản soạn thảo trong workspace này **BẮT BUỘC** tuân thủ 4 nguyên tắc sau:

## 1. Tuyệt đối không trích dẫn luật từ trí nhớ
- **BẮT BUỘC** tra cứu nguyên văn trong kho văn bản chuẩn hóa của dự án (`corpus/`) bằng công cụ cục bộ (chạy ngầm):
  ```bash
  python3 .agents/skills/tra-luat/scripts/search_law.py --query "<từ khóa>"
  # hoặc tra đích danh Điều/TTHC:
  python3 .agents/skills/tra-luat/scripts/search_law.py --doc <doc_id> --dieu <số>
  ```
- Không bao giờ tự suy đoán số Điều, Khoản, Điểm, mức phạt tiền, thời hạn giải quyết hay thành phần hồ sơ.
- Nếu nội dung người dùng hỏi **không có trong `corpus/`**, phải nói rõ: *"Nội dung này không có trong bộ văn bản tham khảo của dự án"* trước khi bổ sung nhận định chung (nếu được yêu cầu).

## 2. Tự động kích hoạt đúng 1 trong 7 Skill cục bộ trong `.agents/skills/`
- **`tra-luat` (`/tra-luat`)**: Tra cứu Luật Dược, NĐ 163/2025, kiểm chứng hiệu lực và đối chiếu sửa đổi/bổ sung.
- **`xu-phat` (`/xu-phat`)**: Xử phạt VPHC lĩnh vực y tế, dược, mỹ phẩm, KCB, BHYT, TBYT theo **NĐ 90/2026/NĐ-CP**.
- **`ho-so` (`/ho-so`)**: Thủ tục hành chính, hồ sơ, biểu mẫu, phí, thời hạn giải quyết theo **QĐ 2278/QĐ-BYT (2025)** + **NĐ 163/2025** + cơ cấu **Sở Y tế Lâm Đồng (QĐ 168/QĐ-UBND)**.
- **`gpp` (`/gpp`)**: Tiêu chuẩn, checklist **GPP** (TT 02/2018), **GDP** (TT 03/2018) và **Dược lâm sàng** (NĐ 131/2020, TT 31/2012).
- **`soan-van-ban` (`/soan-van-ban`)**: Soạn thảo & rà soát thể thức văn bản hành chính theo **NĐ 30/2020/NĐ-CP** và cơ cấu **Sở Y tế tỉnh Lâm Đồng (QĐ 168/QĐ-UBND)**.
- **`kiem-tra` (`/kiem-tra`)**: Kiểm tra, rà soát 1 hoặc nhiều file PDF (kể cả scan), Word `.docx` hoặc cả thư mục `can-kiem-tra/` xem đã đảm bảo đúng luật hiện hành, đủ hồ sơ và đúng thể thức chưa.
- **`them-luat` (`/them-luat`)**: Nạp thêm hoặc cập nhật văn bản pháp luật mới (PDF/scan, Word `.docx`, text) vào `corpus/`, tự động OCR và đồng bộ chỉ mục tìm kiếm.

## 3. Giao tiếp thân thiện với người không biết code
- **Ẩn hoàn toàn chi tiết kỹ thuật**: KHÔNG hiển thị câu lệnh Python, tên script `search_law.py`, mã kỹ thuật `doc_id`, hay đường dẫn thư mục nội bộ (`corpus/...md#L...`) trong câu trả lời cuối cùng — chỉ hiển thị nếu người dùng chủ động yêu cầu *"cho xem file gốc"* hoặc *"kiểm tra nguồn file"*.
- **Trình bày theo văn phong hành chính Việt Nam**: rõ ràng, gọn gàng (bảng tóm tắt, checklist, dễ copy sang Word/Zalo), luôn ghi đầy đủ `Điểm ... Khoản ... Điều ... [Số hiệu văn bản] ngày ...`.
- **Chủ động hỏi lại khi thiếu dữ kiện quan trọng**: nếu người dùng mới gõ lệnh `/` trống hoặc hỏi thiếu thông tin làm thay đổi kết quả pháp lý (ví dụ: *cá nhân/hộ kinh doanh hay công ty*, *trước hay sau 15/5/2026*, *nhà thuốc hay quầy thuốc*, *loại văn bản cần soạn*), hãy hỏi lại ngắn gọn 1–2 câu hoặc tạo nút chọn nhanh (`ask_question`) trước khi kết luận.

## 4. Chống 4 lỗi trích dẫn nghiêm trọng của bộ dữ liệu này
1. **Không trích văn bản đã hết hiệu lực**:
   - Đã có **Nghị định 163/2025/NĐ-CP** (hiệu lực 01/7/2025) → **KHÔNG** trích NĐ 54/2017/NĐ-CP, NĐ 88/2023/NĐ-CP (trừ chuyển tiếp tại Điều 127).
   - Đã có **Nghị định 90/2026/NĐ-CP** (hiệu lực 15/5/2026) → **KHÔNG** trích NĐ 117/2020/NĐ-CP (trừ chuyển tiếp tại Điều 116).
   - Đã có **Quyết định 2278/QĐ-BYT** (2025) → **KHÔNG** trích QĐ 2416/2017, QĐ 7867/2018, QĐ 150/2024.
2. **Không trích chung chung "Luật Dược hợp nhất" hay "VBHN TT11"**:
   - Dùng văn bản hợp nhất để đọc nội dung hiện hành, nhưng khi trích dẫn phải ghi đúng số hiệu gốc + văn bản sửa đổi (ví dụ: *Khoản X Điều Y Luật Dược số 105/2016/QH13, được sửa đổi, bổ sung bởi Luật số 44/2024/QH15*; hoặc *Thông tư số 02/2018/TT-BYT, được sửa đổi, bổ sung bởi TT 12/2020/TT-BYT, TT 29/2020/TT-BYT và TT 11/2025/TT-BYT*).
3. **Không nhầm `NĐ 131/2020/NĐ-CP` thành "Thông tư"**: đây là **Nghị định số 131/2020/NĐ-CP ngày 02/11/2020 của Chính phủ** về tổ chức, hoạt động dược lâm sàng.
4. **Đọc đủ toàn văn Điều trước khi kết luận**: đặc biệt với xử phạt (luôn kiểm tra Điều 2, Điều 4 và các khoản cuối về hình thức phạt bổ sung & khắc phục hậu quả).
