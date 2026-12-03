---
name: tra-luat
description: >-
  Tra cứu nhanh và kiểm chứng trích dẫn đúng Điều/Khoản/Điểm của Luật Dược (105/2016 + 44/2024),
  Nghị định 163/2025/NĐ-CP và toàn bộ văn bản pháp luật y tế/dược trong dự án. Dùng lệnh /tra-luat
  hoặc tự động kích hoạt khi người dùng hỏi quy định pháp lý, kiểm tra hiệu lực, hoặc đối chiếu sửa đổi.
---

# Tra cứu & Kiểm chứng Pháp lý Dược (`/tra-luat`)

## Quy trình tương tác cho người dùng (Guided Workflow)

### Bước 0: Hỏi làm rõ (chỉ khi người dùng gõ `/tra-luat` trống hoặc hỏi quá chung chung)
- Nếu người dùng chỉ gõ `/tra-luat` mà chưa nêu nội dung: hỏi ngắn gọn *"Anh/chị cần tra quy định về nội dung nào (ví dụ: điều kiện kinh doanh chuỗi nhà thuốc, thương mại điện tử, thuốc kiểm soát đặc biệt, giá thuốc, quảng cáo thuốc...)?"*
- Nếu câu hỏi đã rõ ý: **bỏ qua Bước 0**, đi thẳng vào Bước 1.

### Bước 1: Định tuyến văn bản cần tra
- Tham khảo [topic-routing.md](./references/topic-routing.md) hoặc chạy:
  ```bash
  python3 .agents/skills/tra-luat/scripts/search_law.py --list-docs
  python3 .agents/skills/tra-luat/scripts/search_law.py --toc luat-duoc-hop-nhat
  ```

### Bước 2: Truy xuất nguyên văn qua `search_law.py` (chạy ngầm, không hiển thị lệnh cho người dùng)
```bash
# Tìm theo từ khóa trên toàn bộ văn bản đang hiệu lực
python3 .agents/skills/tra-luat/scripts/search_law.py --query "<từ khóa>" --limit 5

# Lọc theo một văn bản cụ thể
python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-163-2025-nd-cp --query "<từ khóa>" --limit 5

# Tra đích danh nguyên văn 1 Điều (không rút gọn)
python3 .agents/skills/tra-luat/scripts/search_law.py --doc luat-duoc-hop-nhat --dieu 42
```
> Nếu kết quả tìm kiếm bị rút gọn, **bắt buộc** chạy lại với `--doc <doc_id> --dieu <số>` hoặc `--full` để đọc đủ các khoản/điểm/ngoại lệ trước khi kết luận.

### Bước 3: Kiểm tra sửa đổi, bổ sung & thứ bậc hiệu lực
1. **Luật Dược**: đọc nội dung hiện hành tại `luat-duoc-hop-nhat`, đối chiếu [amendment-map.md](./references/amendment-map.md) xem Điều đó có bị **Luật 44/2024/QH15** sửa đổi/bổ sung/bãi bỏ không.
2. **Thứ bậc**: `Luật > Nghị định > Thông tư > Quyết định`; văn bản sau ưu tiên hơn văn bản trước cùng cấp.
3. **Văn bản hết hiệu lực**: tuân thủ [citation-rules.md](./references/citation-rules.md) — tuyệt đối không trích NĐ 54/2017, NĐ 88/2023, NĐ 117/2020, QĐ 2416/2017, QĐ 7867/2018, QĐ 150/2024 (trừ trường hợp chuyển tiếp).

### Bước 4: Trình bày câu trả lời dễ đọc cho người dùng văn phòng
- Trình bày ngắn gọn theo bố cục: **1. Kết luận nhanh → 2. Quy định chi tiết → 3. Căn cứ pháp lý chuẩn**.
- Ghi đầy đủ `Điểm ... Khoản ... Điều ... [Số hiệu văn bản] ngày ...` theo [citation-rules.md](./references/citation-rules.md).
- **Không** hiện tên script Python, `doc_id` hay đường dẫn kỹ thuật `corpus/...` trừ khi người dùng hỏi kiểm tra nguồn file.

## Tài liệu tham chiếu
- [citation-rules.md](./references/citation-rules.md) — Bảng số hiệu chính thức & chuẩn trích dẫn.
- [topic-routing.md](./references/topic-routing.md) — Định tuyến chủ đề → văn bản & Chương/Điều.
- [amendment-map.md](./references/amendment-map.md) — 49 khoản sửa đổi, bổ sung, bãi bỏ của Luật 44/2024/QH15.
