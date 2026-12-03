---
name: gpp
description: >-
  Tra cứu tiêu chuẩn, nguyên tắc, checklist đánh giá đáp ứng và duy trì định kỳ GPP (nhà thuốc,
  quầy thuốc, tủ thuốc trạm y tế xã — Thông tư 02/2018/TT-BYT hợp nhất đến TT 11/2025/TT-BYT),
  GDP (cơ sở bán buôn/phân phối — Thông tư 03/2018/TT-BYT hợp nhất đến TT 11/2025/TT-BYT) và
  tổ chức, hoạt động Dược lâm sàng (Nghị định 131/2020/NĐ-CP và Thông tư 31/2012/TT-BYT).
  Dùng lệnh /gpp hoặc tự động kích hoạt khi hỏi về điều kiện GPP, GDP, chấm điểm tồn tại hoặc dược lâm sàng.
---

# Tiêu chuẩn Thực hành tốt (GPP / GDP) & Dược lâm sàng (`/gpp`)

## Các văn bản chuẩn & lưu ý trích dẫn
| Phạm vi | `doc_id` | Chuẩn trích dẫn |
| :--- | :--- | :--- |
| **GPP — Cơ sở bán lẻ thuốc** | `vbhn-tt-02-2018-gpp` | **Thông tư số 02/2018/TT-BYT ngày 22/01/2018** *(sửa đổi, bổ sung bởi TT 12/2020/TT-BYT, TT 29/2020/TT-BYT và **TT 11/2025/TT-BYT** ngày 16/5/2025)*. Phụ lục I-1a/II-2a (Nhà thuốc), I-1b/II-2b (Quầy thuốc), I-1c/II-2c (Tủ thuốc TYT xã). |
| **GDP — Cơ sở phân phối / bán buôn** | `vbhn-tt-03-2018-gdp` | **Thông tư số 03/2018/TT-BYT ngày 09/02/2018** *(sửa đổi, bổ sung bởi TT 09/2020/TT-BYT, TT 29/2020/TT-BYT và **TT 11/2025/TT-BYT** ngày 16/5/2025)*. |
| **Dược lâm sàng (ưu tiên)** | `nd-131-2020-nd-cp` | **Nghị định số 131/2020/NĐ-CP ngày 02/11/2020 của Chính phủ** *(KHÔNG gọi là Thông tư 131!)*. |
| **Dược lâm sàng bệnh viện (bổ trợ)** | `tt-31-2012-tt-byt` | **Thông tư số 31/2012/TT-BYT ngày 20/12/2012 của Bộ trưởng Bộ Y tế** *(nếu có điểm khác NĐ 131/2020 thì ưu tiên áp dụng NĐ 131/2020)*. |

## Quy trình tương tác từng bước (Guided Workflow)

### Bước 1: Hỏi loại hình cơ sở (chỉ khi người dùng gõ `/gpp` trống hoặc chưa nói rõ loại cơ sở)
Nếu thiếu loại cơ sở, dùng `ask_question` chọn nhanh 1 trong 4 nhóm:
1. **Nhà thuốc (GPP)** — Phụ lục I-1a & II-2a
2. **Quầy thuốc / Tủ thuốc trạm y tế xã (GPP)** — Phụ lục I-1b/1c & II-2b/2c
3. **Cơ sở bán buôn / phân phối thuốc (GDP)** — Thông tư 03/2018
4. **Dược lâm sàng trong cơ sở khám bệnh, chữa bệnh** — Nghị định 131/2020 & TT 31/2012

### Bước 2: Tra cứu nguyên văn trong `corpus/` (chạy ngầm)
```bash
# Tra GPP / GDP
python3 .agents/skills/tra-luat/scripts/search_law.py --doc vbhn-tt-02-2018-gpp --query "<từ khóa>" --limit 5
python3 .agents/skills/tra-luat/scripts/search_law.py --doc vbhn-tt-03-2018-gdp --query "<từ khóa>" --limit 5

# Tra Dược lâm sàng
python3 .agents/skills/tra-luat/scripts/search_law.py --doc nd-131-2020-nd-cp --query "<từ khóa>" --limit 5
python3 .agents/skills/tra-luat/scripts/search_law.py --doc tt-31-2012-tt-byt --query "<từ khóa>" --limit 3
```
- Nếu người dùng hỏi thêm *"không đạt tiêu chuẩn này có bị phạt không?"* → kết hợp tra thêm `nd-90-2026-nd-cp` (Mục 3 Chương II, Điều 52–70) theo skill `/xu-phat`.

### Bước 3: Trình bày kết quả dễ kiểm tra thực tế
- Xuất dưới dạng **bảng tiêu chuẩn / checklist** rõ ràng (cột: *Hạng mục | Yêu cầu bắt buộc | Điểm trừ / Phân loại tồn tại (nếu có) | Căn cứ*), ẩn hoàn toàn lệnh kỹ thuật.
- Luôn ghi đầy đủ tên văn bản gốc + các Thông tư sửa đổi đến **TT 11/2025/TT-BYT** (không ghi cụt *"VBHN TT11"*).
