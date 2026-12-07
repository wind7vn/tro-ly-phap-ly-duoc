# Trợ lý AI Tra cứu Pháp luật Dược & Y tế (Project-Local Skills)

Kho văn bản pháp luật y tế/dược đã được OCR, chuẩn hóa theo từng `Chương / Điều / TTHC`, lập chỉ mục tìm kiếm toàn văn (`SQLite FTS5` hỗ trợ có dấu & không dấu) cùng **5 Skill cục bộ** (chỉ áp dụng trong dự án này, không ảnh hưởng cấu hình global).

👉 **Người dùng văn phòng (không biết code)** xem hướng dẫn chi tiết tại: [HUONG-DAN-SU-DUNG.md](./HUONG-DAN-SU-DUNG.md)

---

## Cài đặt nhanh chỉ với 1 lệnh

### macOS / Linux (mở Terminal và dán lệnh sau)
```bash
curl -fsSL https://raw.githubusercontent.com/wind7vn/tro-ly-phap-ly-duoc/main/setup.sh | bash
```

### Windows (mở PowerShell và dán lệnh sau)
```powershell
irm https://raw.githubusercontent.com/wind7vn/tro-ly-phap-ly-duoc/main/setup.ps1 | iex
```

Sau khi chạy xong, mở **Antigravity → Open Folder → chọn thư mục `tro-ly-phap-ly-duoc`** (trong thư mục người dùng) rồi gõ dấu **`/`** trong ô chat để sử dụng ngay 7 lệnh:

- `/kiem-tra` — Kiểm tra, rà soát **1 hoặc nhiều file PDF / Word** (hoặc cả thư mục `can-kiem-tra/`) xem đã đúng luật hiện hành, đủ hồ sơ và đúng thể thức chưa
- `/tra-luat` — Tra cứu Luật Dược (105/2016 + 44/2024), NĐ 163/2025 & đối chiếu hiệu lực
- `/xu-phat` — Tra cứu mức phạt, phạt bổ sung, khắc phục hậu quả & thẩm quyền theo **NĐ 90/2026/NĐ-CP** (thay thế NĐ 117/2020 từ 15/5/2026)
- `/ho-so` — Tra cứu thành phần hồ sơ, biểu mẫu, lệ phí & thời hạn **48 TTHC mới** theo **QĐ 2278/QĐ-BYT (2025)** + NĐ 163/2025
- `/gpp` — Tiêu chuẩn, checklist **GPP** (TT 02/2018 đến TT 11/2025), **GDP** (TT 03/2018 đến TT 11/2025) & **Dược lâm sàng** (NĐ 131/2020, TT 31/2012)
- `/soan-van-ban` — Soạn thảo & rà soát thể thức văn bản hành chính theo **NĐ 30/2020/NĐ-CP** + cơ cấu **Sở Y tế tỉnh Lâm Đồng (QĐ 168/QĐ-UBND)**
- `/them-luat` — Nạp thêm văn bản pháp luật mới (PDF/scan, Word `.docx`, text) vào kho tra cứu và tự động cập nhật chỉ mục tìm kiếm

---

## Cấu trúc dự án

```text
tro-ly-phap-ly-duoc/
├── AGENTS.md                        # Rule cục bộ: bắt buộc tra từ corpus, chống 4 lỗi trích dẫn sai
├── HUONG-DAN-SU-DUNG.md             # Hướng dẫn sử dụng 100% tiếng Việt văn phòng
├── setup.sh / setup.ps1             # Script cài đặt tự động 1 lệnh (macOS/Linux & Windows)
├── corpus/                          # 13 file Markdown đã chuẩn hóa + catalog.yaml + index.sqlite (679 mục)
└── .agents/skills/                  # 5 Skill cục bộ (/tra-luat, /xu-phat, /ho-so, /gpp, /soan-van-ban)
```
