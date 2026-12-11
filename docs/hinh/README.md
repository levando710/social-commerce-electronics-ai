# Hình dùng cho slide và báo cáo

Mọi hình nằm trong thư mục này (đã đưa lên GitHub), mỗi hình có bản **PNG** (chèn vào slide) và, với sơ đồ, bản **SVG** (phóng to không vỡ, sửa được bằng Inkscape hoặc PowerPoint). Đường dẫn bên dưới tính từ thư mục gốc của kho.

## 1. Sơ đồ (thư mục `docs/hinh/so_do/`)

| Hình | Dùng cho slide | Tệp |
|---|---|---|
| Pipeline chatbox: từ thao tác đến câu trả lời | Pipeline chatbox | `docs/hinh/so_do/6a_pipeline_chatbox.png` |
| Pipeline gợi ý: gợi ý bài và gợi ý giá | Pipeline gợi ý | `docs/hinh/so_do/6b_pipeline_goi_y.png` |
| Kiến trúc hệ thống (trình duyệt, backend, PostgreSQL, dịch vụ AI, mô hình ngoài) | Kiến trúc tổng quan | `docs/hinh/so_do/7_kien_truc_he_thong.png` |
| Chức năng của hệ thống (mạng xã hội, thương mại, AI, quản trị) | Danh sách chức năng | `docs/hinh/so_do/9_chuc_nang_he_thong.png` |
| Cơ chế bảo mật và các cơ chế liên quan | Bảo mật | `docs/hinh/so_do/8_bao_mat.png` |
| Tổng quan các tính năng AI | Tổng quan AI | `docs/hinh/so_do/0_tong_quan.png` |
| Lập chỉ mục bài đăng | Chi tiết: lập chỉ mục | `docs/hinh/so_do/1_lap_chi_muc.png` |
| Trợ lý mua sắm (RAG nâng cao, C1) | Chi tiết: tìm kiếm và trợ lý | `docs/hinh/so_do/2_tro_ly.png` |
| Cảnh báo thông số nghi vấn | Chi tiết: cảnh báo | `docs/hinh/so_do/3_canh_bao.png` |
| Gợi ý bài đăng (giảm dần theo thời gian, đa dạng hóa) | Chi tiết: hệ gợi ý | `docs/hinh/so_do/4_goi_y_bai.png` |
| Gợi ý giá | Chi tiết: định giá | `docs/hinh/so_do/5_goi_y_gia.png` |

Mã vẽ lại: `docs/hinh/so_do/ve_so_do.py` (sơ đồ 0 đến 5 và 7 đến 9) , `docs/hinh/so_do/ve_chatbox_theo_luong.py` (sơ đồ 6a) và `docs/hinh/so_do/ve_goi_y_theo_luong.py` (sơ đồ 6b, dùng hàm trong `ve_luong.py`) và `docs/hinh/so_do/ve_pipeline_tong_the.py` (sơ đồ 6 cũ). Chạy `python -X utf8 <tệp>` rồi hình mới nằm cùng thư mục. Cần Chrome hoặc Edge để chụp SVG thành PNG.

## 2. Hình của quyển báo cáo (thư mục `docs/hinh/bao_cao/`)

| Chương | Hình | Tệp |
|---|---|---|
| 1 | Phát biểu bài toán | `docs/hinh/bao_cao/chuong1/phat_bieu_bai_toan.png` |
| 2 | Kiến trúc tổng thể của mô hình nghiên cứu (có nhánh đồ thị, đây là **mô hình nghiên cứu**, không phải bản chạy trên web) | `docs/hinh/bao_cao/chuong2/kien_truc_tong_the.png` |
| 3 | Kiến trúc hệ thống | `docs/hinh/bao_cao/chuong3/kien_truc.png` |
| 3 | Ca sử dụng tổng quát | `docs/hinh/bao_cao/chuong3/uc_tong_quat.png` |
| 3 | Ca sử dụng của trợ lý | `docs/hinh/bao_cao/chuong3/uc_tro_ly.png` |
| 3 | Sơ đồ cơ sở dữ liệu PostgreSQL (rút gọn) | `docs/hinh/bao_cao/chuong3/csdl.png` |
| 3 | Lớp phân tích | `docs/hinh/bao_cao/chuong3/lop_phan_tich.png` |
| 3 | Thực thể thiết kế: bán hàng; xã hội và tư vấn | `docs/hinh/bao_cao/chuong3/thuc_the_thiet_ke_ban_hang.png`, `docs/hinh/bao_cao/chuong3/thuc_the_thiet_ke_xa_hoi_tu_van.png` |
| 3 | Tuần tự: hỏi trợ lý (phân tích); chat (thiết kế); đồng bộ chỉ mục | `docs/hinh/bao_cao/chuong3/tt_hoi_tro_ly_phan_tich.png`, `tt_chat_thiet_ke.png`, `tt_dong_bo_chi_muc.png` (cùng thư mục) |
| 2 | Kết quả cũ: C3 (HR@10), C5 (chênh lệch), độ thưa, C1 theo loại câu | `docs/hinh/bao_cao/thuc_nghiem/*.png` |

Hai hình lớp thiết kế (`lop_thiet_ke_ai`, `lop_thiet_ke_spring`) còn nhắc đồ thị gợi ý nên **chưa đưa vào**; cần vẽ lại trước khi dùng.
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
| `kiem_tra_cau_tra_loi.json` | 40 câu hỏi qua trợ lý: bao nhiêu câu trả lời qua kiểm tra, bao nhiêu quay về câu mẫu | `webapp/scripts/measure_answer_validation.py` |

Mô tả cách đo và cách đọc kết quả: `webapp/docs/DANH_GIA_THUC_NGHIEM.md`.

## 5. Ảnh chụp màn hình

Ảnh chụp mới (06/12/2026) từ hệ thống đang chạy, trong `docs/hinh/man_hinh/`:

| Ảnh | Nội dung |
|---|---|
| `tro_ly_man_hinh_dep.png` | Trợ lý trả lời "điện thoại màn hình đẹp": thẻ điều kiện, nhãn "Đã xác minh" |
| `tro_ly_choi_game.png` | "máy chơi game khỏe dưới 20 triệu", bằng chứng đối chiếu đang mở |
| `tro_ly_huong_dan.png` | Câu hỏi hướng dẫn, trả lời từ tài liệu |
| `bang_tin.png` | Bảng tin có "Gợi ý cho bạn" |
| `dang_bai_goi_y_gia.png` | Form đăng bài với khung "Giá gợi ý từ AI" |
| `cho_tim_kiem.png` | Trang Chợ (tìm kiếm) |
| `quan_tri_tong_quan.png`, `quan_tri_tai_lieu.png`, `quan_tri_bao_cao.png`, `quan_tri_nhat_ky.png` | Trang quản trị |

Ảnh cũ (27/11) còn trong `docs/hinh/man_hinh_cu/`. Chụp lại: mở frontend `http://localhost:3000`, dùng tài khoản demo.

## 6. Notebook Kaggle

| Việc | Đường dẫn |
|---|---|
| Notebook trên Kaggle | `https://www.kaggle.com/code/lvnb22dccn214/techswap-tinh-nang-ai` (riêng tư, cần chia sẻ cho người xem) |
| Bộ dữ liệu chứa mã `ai_service` | `lvnb22dccn214/techswap-demo-ai` (riêng tư) |
| Nguồn của notebook trong kho | `docs/kaggle_demo/notebook_nguon.py`; dựng và chạy thử bằng `docs/kaggle_demo/dung_notebook.py`; bản đã chạy, xem được ngay trên GitHub: `docs/kaggle_demo/techswap-tinh-nang-ai_da_chay.ipynb` |
