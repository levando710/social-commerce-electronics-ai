# Hình dùng cho slide và báo cáo

Mọi hình nằm trong thư mục này (đã đưa lên GitHub), mỗi hình có bản **PNG** (chèn vào slide) và, với sơ đồ, bản **SVG** (phóng to không vỡ, sửa được bằng Inkscape hoặc PowerPoint). Đường dẫn bên dưới tính từ thư mục gốc của kho.

## 1. Sơ đồ (thư mục `docs/hinh/so_do/`)

| Hình | Dùng cho slide | Tệp |
|---|---|---|
| Pipeline tổng thể: từ chuẩn bị offline đến đầu ra | Pipeline duy nhất | `docs/hinh/so_do/6_pipeline_tong_the.png` |
| Kiến trúc hệ thống (trình duyệt, backend, PostgreSQL, dịch vụ AI, mô hình ngoài) | Kiến trúc tổng quan | `docs/hinh/so_do/7_kien_truc_he_thong.png` |
| Chức năng của hệ thống (mạng xã hội, thương mại, AI, quản trị) | Danh sách chức năng | `docs/hinh/so_do/9_chuc_nang_he_thong.png` |
| Cơ chế bảo mật và các cơ chế liên quan | Bảo mật | `docs/hinh/so_do/8_bao_mat.png` |
| Tổng quan các tính năng AI | Tổng quan AI | `docs/hinh/so_do/0_tong_quan.png` |
| Lập chỉ mục bài đăng | Chi tiết: lập chỉ mục | `docs/hinh/so_do/1_lap_chi_muc.png` |
| Trợ lý mua sắm (simple RAG, C1) | Chi tiết: tìm kiếm và trợ lý | `docs/hinh/so_do/2_tro_ly.png` |
| Cảnh báo thông số nghi vấn | Chi tiết: cảnh báo | `docs/hinh/so_do/3_canh_bao.png` |
| Gợi ý bài đăng (giảm dần theo thời gian, đa dạng hóa) | Chi tiết: hệ gợi ý | `docs/hinh/so_do/4_goi_y_bai.png` |
| Gợi ý giá | Chi tiết: định giá | `docs/hinh/so_do/5_goi_y_gia.png` |

Mã vẽ lại: `docs/hinh/so_do/ve_so_do.py` (sơ đồ 0 đến 5 và 7 đến 9) và `docs/hinh/so_do/ve_pipeline_tong_the.py` (sơ đồ 6). Chạy `python -X utf8 <tệp>` rồi hình mới nằm cùng thư mục. Cần Chrome hoặc Edge để chụp SVG thành PNG.

## 2. Cơ sở dữ liệu và ca sử dụng (thư mục `docs/hinh/he_thong/`)

| Hình | Dùng cho slide | Tệp |
|---|---|---|
| Sơ đồ cơ sở dữ liệu PostgreSQL (rút gọn) | Cơ sở dữ liệu | `docs/hinh/he_thong/csdl.png` |
| Ca sử dụng tổng quát | Chức năng | `docs/hinh/he_thong/uc_tong_quat.png` |
| Ca sử dụng của trợ lý | Trợ lý | `docs/hinh/he_thong/uc_tro_ly.png` |

Mã nguồn PlantUML nằm cạnh mỗi hình (`.puml`).

## 3. Biểu đồ thực nghiệm (thư mục `docs/hinh/`)

| Hình | Nội dung | Số liệu từ | Tệp |
|---|---|---|---|
| C1: tỷ lệ thỏa mọi yêu cầu | So 5 hệ trên 200 câu test | báo cáo kết quả truy hồi C1, C2 | `docs/hinh/c1_ty_le_thoa.png` |
| Từng kênh tìm | Recall@10 của BM25, BM25F, MiniLM, e5, CLIP | cùng báo cáo | `docs/hinh/c2_tung_kenh.png` |
| Tiếng Anh và tiếng Việt | Recall@10 | cùng báo cáo | `docs/hinh/tieng_viet_so_voi_tieng_anh.png` |
| Định giá | Sai số giữa so với mốc trung vị | báo cáo giải thích AI | `docs/hinh/dinh_gia_sai_so.png` |
| Gợi ý mô phỏng | Hit@10 của 5 phương pháp, 300 người dùng giả lập | `webapp/docs/ket_qua/mo_phong_goi_y.json` | `docs/hinh/goi_y_mo_phong.png` |
| Độ phủ danh mục mẫu máy | Bài khớp một mẫu và thông số điền thêm | `webapp/docs/ket_qua/danh_muc_phu.json` | `docs/hinh/danh_muc_do_phu.png` |

Mã vẽ lại: `docs/hinh/ve_hinh_thuc_nghiem.py`.

## 4. Kết quả đo gốc (thư mục `webapp/docs/ket_qua/`)

| Tệp | Nội dung | Tạo bằng |
|---|---|---|
| `ket_qua_he_thong.json` | 10 kịch bản kiểm thử hệ thống và thời gian tìm, gợi ý giá | `webapp/scripts/e2e_check.py` |
| `mo_phong_goi_y.json` | Mô phỏng người dùng giả lập cho hệ gợi ý | `webapp/scripts/simulate_recommendation.py` |
| `danh_muc_phu.json` | Độ phủ danh mục mẫu máy trên bài của kho demo | `webapp/scripts/measure_catalog_coverage.py` |

Mô tả cách đo và cách đọc kết quả: `webapp/docs/DANH_GIA_THUC_NGHIEM.md`.

## 5. Ảnh chụp màn hình

Chưa có ảnh chụp mới của giao diện. Chụp khi chạy demo (mở frontend ở `http://localhost:3000`): trang Trợ lý (câu "điện thoại màn hình đẹp"), thẻ điều kiện, bảng tin có "Gợi ý cho bạn", form đăng bài có "Gợi ý giá", trang quản trị (tài liệu tri thức). Đặt vào `docs/hinh/man_hinh/`.

## 6. Notebook Kaggle

| Việc | Đường dẫn |
|---|---|
| Notebook trên Kaggle | `https://www.kaggle.com/code/lvnb22dccn214/techswap-tinh-nang-ai` (riêng tư, cần chia sẻ cho người xem) |
| Bộ dữ liệu chứa mã `ai_service` | `lvnb22dccn214/techswap-demo-ai` (riêng tư) |
| Nguồn của notebook trong kho | `docs/kaggle_demo/notebook_nguon.py`; dựng và chạy thử bằng `docs/kaggle_demo/dung_notebook.py`; bản đã chạy, xem được ngay trên GitHub: `docs/kaggle_demo/techswap-tinh-nang-ai_da_chay.ipynb` |
