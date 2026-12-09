# Hướng dẫn cho nhóm: duyệt truy vấn và tìm ảnh (web_vi_study_v1)

Giao thức đã đóng băng ngày 2026-12-09. Không sửa `config/experiments/web_vi_study_v1.json`, `catalog.json`, `cards.json`.

## Việc 1. Duyệt 200 truy vấn bằng CSV

File: `review_queries.csv` (mở bằng Excel hoặc Google Sheets, mã hoá UTF-8).

| Cột | Ý nghĩa |
|---|---|
| qid, split, group, type | Mã câu, tập (validation/test), nhóm hàng, loại câu |
| target_id, target_title, target_color, target_price, target_condition | Bài đích để đối chiếu |
| query_draft | Bản mô hình viết, **không sửa** |
| query_final | **Bản bạn sửa**. Mặc định bằng bản nháp |
| edited | Để trống, script tự tính |
| reviewer | Tên người duyệt dòng đó |
| note | Ghi chú nếu có |

Cách duyệt mỗi dòng, chỉ sửa cột `query_final`:
1. Đọc câu, nhìn bài đích. Câu có đúng với bài đó không (màu, thông số, hãng, tình trạng)? Sai sự thật so với bài thì sửa.
2. Câu có giống cách người mua thật gõ vào ô tìm kiếm không? Gượng hoặc quá dài thì viết lại cho tự nhiên.
3. Giữ đúng loại câu:
   - specification: có số kèm đơn vị hoặc tính năng rõ (ram 8gb, màn 6.1 inch, chống ồn).
   - appearance: nói về màu hoặc hình dáng.
   - brand: có tên hãng, không có tên mẫu máy.
   - need: nói nhu cầu bằng lời thường, không có chữ số.
4. Không được dùng: tên mẫu máy (iPhone 13 Pro, Galaxy S23, WH-1000XM5...), và không chép 5 từ liền nhau từ tiêu đề hoặc mô tả bài.
5. Không cần sửa thì để nguyên.

Xong thì lưu CSV (giữ tên `review_queries.csv`, giữ UTF-8), rồi gọi Claude chạy:
`py -X utf8 webapp/scripts/web_vi_study.py review_import`
Script kiểm tra lại các luật trên và tạo `queries_final.json`. Nếu có dòng vi phạm, nó in ra danh sách và không ghi gì.

## Việc 2. Tìm 30 ảnh cho truy vấn có ảnh

File: `photo_sheet.csv`. Mỗi dòng là một truy vấn ảnh: hãng, mẫu máy, màu của bài đích, tên file đề xuất, gợi ý từ khoá tìm.

Mỗi ảnh phải thoả:
- **Đúng mẫu máy** ghi trong cột `model` (không phải đời khác: iPhone 14 khác iPhone 14 Pro, Galaxy Buds2 Pro khác Galaxy Buds2). Màu nên khớp cột `color_of_the_post`; nếu không tìm được màu đó thì ghi vào cột ghi chú.
- **Không trùng ảnh nào đang có trên web.** Ảnh trên web lấy từ Amazon và oppo.com, nên **không lấy ảnh từ Amazon hay oppo.com**, và không dùng lại ảnh đã tải lên bài đăng.
- **Khác nhau từng dòng.** Các dòng cùng mẫu máy (ví dụ JBL Tune 510BT có 3 dòng, iPhone 14 có 2 dòng, Galaxy A54 có 2 dòng) phải dùng ảnh khác nhau, tốt nhất khác góc chụp.
- Chỉ một sản phẩm trong ảnh, thấy rõ cả sản phẩm, không bị cắt. Không ghép nhiều ảnh, không chữ quảng cáo hoặc logo cửa hàng phủ lên ảnh, không ảnh mờ.
- Định dạng JPG hoặc PNG, cạnh dài tối thiểu 600 px.

Ảnh cần chụp hoặc tìm theo nhóm:
- Điện thoại (12 ảnh): mặt lưng hoặc cả hai mặt, thấy cụm camera và màu máy.
- Laptop (9 ảnh): mở nắp góc chéo 3/4, thấy màn hình, bàn phím và logo.
- Tai nghe (9 ảnh): cả sản phẩm, nền trơn; tai true wireless thì kèm hộp sạc.

Nguồn tìm, theo thứ tự nên thử:
1. **Tự chụp** nếu mượn được máy thật (chắc chắn không trùng web, không vướng bản quyền). Ưu tiên tai nghe và điện thoại phổ biến trong nhóm.
2. **Wikimedia Commons** (commons.wikimedia.org): ảnh giấy phép mở của nhiều mẫu máy. Ghi lại giấy phép và URL.
3. **Trang sản phẩm hoặc trang báo chí của hãng**: Samsung, Apple Newsroom, Sony, Dell, HP, Lenovo, ASUS, JBL, Xiaomi. Không dùng oppo.com.
4. **Trang đánh giá thiết bị** (GSMArena, Notebookcheck, RTINGS, Tom's Guide...): ảnh thật, nhiều góc, thường dễ tìm ảnh khác nhau cho cùng mẫu máy.
5. Cửa hàng bán lẻ khác (Thế Giới Di Động, FPT Shop, CellphoneS...) khi các nguồn trên không có. Không dùng Amazon.

Ảnh chỉ để chạy thí nghiệm nội bộ, không đăng lại lên web hay repo công khai. Vì vậy **đừng commit thư mục ảnh vào git**; chỉ commit `photo_sheet.csv` đã điền.

Điền mỗi dòng trong `photo_sheet.csv`:
- `photo_source`: một trong `tự chụp`, `Wikimedia`, `trang hãng`, `trang đánh giá`, `cửa hàng`.
- `source_url_or_who_took_it`: URL trang chứa ảnh, hoặc tên người chụp.
- `optional_text`: một câu ngắn đi kèm ảnh nếu muốn (ví dụ "bản màu đen"); để trống cũng được. Không ghi tên mẫu máy.
- `done`: `x` khi xong.

Đặt ảnh vào thư mục `photos/` ở máy bạn, đặt tên đúng cột `file_name`.

## Việc 3. Gán nhãn audit (sau, khi có kết quả)

Hai người gán nhãn độc lập 40 câu test, chấm 0/1/2, không biết kết quả đến từ cấu hình nào. Nhãn do người chấm, không để mô hình điền. Claude tạo phiếu mù khi có kết quả.
