---
name: xu-phat
description: >-
  Tra cứu hành vi vi phạm, tính mức phạt tiền (cá nhân/hộ kinh doanh/tổ chức), hình thức xử phạt
  bổ sung, biện pháp khắc phục hậu quả và thẩm quyền xử phạt vi phạm hành chính lĩnh vực y tế,
  dược, mỹ phẩm, KCB, TBYT, BHYT theo Nghị định 90/2026/NĐ-CP (thay thế NĐ 117/2020 từ 15/5/2026).
  Dùng lệnh /xu-phat hoặc tự động kích hoạt khi hỏi về mức phạt, biên bản vi phạm, kiểm tra/thanh tra.
---

# Tra cứu Xử phạt Vi phạm Hành chính Y tế / Dược (`/xu-phat`)

> **HIỆU LỰC**: **Nghị định số 90/2026/NĐ-CP ngày 30/3/2026** có hiệu lực từ **15/5/2026**, **thay thế hoàn toàn Nghị định 117/2020/NĐ-CP** (Điều 115). Chỉ áp dụng NĐ cũ cho hành vi đã xảy ra **và kết thúc trước 15/5/2026** (Điều 116).

## Quy trình tương tác từng bước (Guided Workflow)

### Bước 1: Thu thập đủ 3 thông tin cốt lõi (chỉ hỏi những mục còn thiếu!)
Trước khi kết luận mức phạt, kiểm tra xem người dùng đã cung cấp đủ 3 dữ kiện chưa:
1. **Hành vi vi phạm cụ thể** (ví dụ: *bán thuốc kê đơn không có đơn, bán lẻ không có GCNĐĐKKDD, không niêm yết giá, kinh doanh thuốc hết hạn...*).
2. **Đối tượng vi phạm**: *Cá nhân / Hộ kinh doanh* hay *Tổ chức / Doanh nghiệp (Công ty TNHH, Cổ phần...)* — **cực kỳ quan trọng** vì hộ kinh doanh chịu mức phạt cá nhân (khoản 3 Điều 2), còn tổ chức bị phạt **gấp 02 lần** (khoản 5 Điều 4).
3. **Thời điểm xảy ra vi phạm**: *Từ ngày 15/5/2026 trở đi / đang diễn ra* hay *đã kết thúc trước 15/5/2026*.

- Nếu người dùng chỉ gõ `/xu-phat` trống hoặc thiếu đối tượng/thời điểm: dùng câu hỏi ngắn gọn (hoặc công cụ `ask_question` dạng chọn nhanh) để hỏi nốt phần còn thiếu.
- Nếu người dùng đã nêu đủ 3 dữ kiện (hoặc chỉ hỏi khung phạt chung): **không hỏi thừa**, tra luôn và ghi rõ cả mức cá nhân/hộ kinh doanh lẫn tổ chức!

### Bước 2: Tra cứu nguyên văn trong `nd-90-2026-nd-cp` (chạy ngầm)
Bản đồ cấu trúc NĐ 90/2026/NĐ-CP:
- Chương I (Điều 1–4): Quy định chung — **Điều 2** (hộ kinh doanh = cá nhân), **Điều 4** (nguyên tắc mức phạt x2 với tổ chức).
- Chương II: Mục 1 Y tế dự phòng (Đ5–37) | Mục 2 KCB (Đ38–51) | **Mục 3 Dược & Mỹ phẩm (Đ52–70)** | Mục 4 TBYT (Đ71–80) | Mục 5 BHYT (Đ81–95) | Mục 6 Dân số (Đ96–102).
- Chương III (Điều 103–114): Thẩm quyền xử phạt (UBND, Giám đốc Sở Y tế, Thanh tra/Kiểm tra, Công an, QLTT...).
- Chương IV (Điều 115–117): Hiệu lực & chuyển tiếp.

```bash
python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-90-2026-nd-cp --query "<mô tả hành vi>" --limit 5
# BẮT BUỘC đọc TOÀN VĂN Điều vi phạm (để không sót khoản tăng nặng, phạt bổ sung & khắc phục hậu quả ở cuối Điều!)
python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-90-2026-nd-cp --dieu <số_Điều>
python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-90-2026-nd-cp --dieu 4
```

### Bước 3: Xuất bảng kết luận chuẩn để lập biên bản / tham mưu
Trình bày gọn gàng bằng tiếng Việt hành chính (ẩn lệnh kỹ thuật), luôn đủ **5 mục**:
1. **Hành vi vi phạm & Căn cứ**: `điểm ... khoản ... Điều ... Nghị định số 90/2026/NĐ-CP ngày 30/3/2026 của Chính phủ`.
2. **Khung phạt tiền áp dụng**: ghi rõ số tiền áp dụng cho đúng đối tượng (nêu rõ căn cứ khoản 3 Điều 2 nếu là hộ kinh doanh, hoặc khoản 5 Điều 4 nếu là tổ chức nhân đôi; kiểm tra khoản tăng nặng 1,5–2 lần đối với thuốc kiểm soát đặc biệt nếu có).
3. **Hình thức xử phạt bổ sung**: trích đúng khoản (hoặc ghi *"Không quy định"*).
4. **Biện pháp khắc phục hậu quả**: trích đúng khoản (hoặc ghi *"Không quy định"*).
5. **Thẩm quyền xử phạt**: trích đúng Điều tại Chương III (Điều 103–114), lưu ý rõ vụ việc có thuộc thẩm quyền **Giám đốc Sở Y tế** hay phải chuyển **Chủ tịch UBND tỉnh**.
