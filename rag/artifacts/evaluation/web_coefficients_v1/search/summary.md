# Thực nghiệm hệ số tìm kiếm web

Cập nhật 2026-12-11 08:24:06 +0700.

Danh mục gồm 8,856 bài tiếng Anh và 3,000 bài tiếng Việt. Mẫu tiếng Việt giữ đủ 1,080 đích và gồm 572 điện thoại, 921 laptop và 1,507 tai nghe. Seed là 20261211.

Bản dịch đã qua kiểm tra số gồm **3,000/3.000** tin đăng và **300/300** câu validation. Metadata có ảnh phụ cho 278 câu validation và 735 câu test.

## Tiến độ và thời gian

| Bước | Tình trạng | Thời gian |
|---|---|---:|
| Dựng danh mục | Hoàn tất | 0.1 phút |
| Dịch tin đăng và câu validation | Hoàn tất | 0.0 phút |
| Phân tích câu hỏi | Hoàn tất | 25.0 phút |
| Mã hóa văn bản và ảnh | Hoàn tất | 32.4 phút |
| Đối chiếu thứ tự với web | Hoàn tất | 1.3 phút |
| Chọn hệ số trên validation | Hoàn tất | 0.4 phút |
| Đánh giá test | Hoàn tất | 3.6 phút |

Có 0 câu dùng bộ phân tích quy tắc của web.

Mã hóa được 8,856 ảnh chính của danh mục tiếng Anh và 3,000 ảnh chính của danh mục tiếng Việt. Có 278 câu validation và 735 câu test có vector ảnh phụ.

Đối chiếu top 10 và thứ tự BM25 trên 60 câu, qua 294 lượt so sánh, cho kết quả trùng hoàn toàn.

## Validation

| Bước | Số cấu hình | Hệ số chọn | NDCG@10 | Recall@10 | MRR | Tỷ lệ thỏa |
|---|---:|---|---:|---:|---:|---:|
| S1_bm25 | 20 | k1=1.2, b=0.9 | 0.1177 | 0.2100 | 0.1013 | 0.7047 |
| S2_fusion | 732 | bm25=2, text=0.25, image=0, k0=100, channel_depth=100 | 0.1307 | 0.2267 | 0.1132 | 0.7224 |
| S3_c1 | 180 | a=0.8, b=0.2, c=3.2 | 0.2085 | 0.3233 | 0.1877 | 0.8909 |
| S4_photo | 6 | photo_weight=4 | 0.3614 | 0.5504 | 0.3149 | 0.8894 |

Khi bằng NDCG@10 và Recall@10, ưu tiên khoảng cách Euclid nhỏ nhất tới bộ hiện tại. Mỗi nhóm trọng số tỉ lệ giữ đại diện gần bộ hiện tại nhất trong lưới.

## Test

| Phép so sánh | Số câu | Cấu hình | NDCG@10 | Recall@10 | MRR | Tỷ lệ thỏa |
|---|---:|---|---:|---:|---:|---:|
| Tìm kiếm tiếng Việt | 780 | Bộ chọn | 0.2272 | 0.3462 | 0.2046 | 0.8965 |
| Tìm kiếm tiếng Việt | 780 | Hiện tại | 0.2031 | 0.3218 | 0.1818 | 0.8886 |
| Tìm kiếm tiếng Anh | 780 | Bộ chọn | 0.1442 | 0.2282 | 0.1296 | 0.9142 |
| Tìm kiếm tiếng Anh | 780 | Hiện tại | 0.1319 | 0.2051 | 0.1206 | 0.9024 |
| Ảnh, tiếng Việt | 735 | Bộ chọn | 0.3994 | 0.5810 | 0.3538 | 0.8966 |
| Ảnh, tiếng Việt | 735 | Hiện tại | 0.3129 | 0.4422 | 0.2855 | 0.8966 |

- Tìm kiếm tiếng Việt, chênh lệch NDCG@10 +0.0241, khoảng tin cậy 95% [+0.0116, +0.0365], p thô 0.000150.
- Tìm kiếm tiếng Anh, chênh lệch NDCG@10 +0.0124, khoảng tin cậy 95% [+0.0027, +0.0222], p thô 0.014330.
- Ảnh, tiếng Việt, chênh lệch NDCG@10 +0.0865, khoảng tin cậy 95% [+0.0710, +0.1023], p thô 0.000010.

Kiểm tra tiếng Anh chưa phát hiện mức giảm có ý nghĩa. Kết luận áp dụng hệ số chờ hiệu chỉnh Holm chung với hai phép so sánh của phần gợi ý. `test.json` lưu kết quả theo từng câu.

## Hạn chế

- Giá giữ số theo đơn vị gốc của dữ liệu Amazon. Web xử lý ngân sách theo VND, nên các ràng buộc giá có thể sai về đơn vị và ảnh hưởng xếp hạng.
- Nếu mục gốc có cả hai kiểu kết nối, trường `connectivity` giữ hai giá trị trong một chuỗi. So sánh bằng của web sẽ đánh dấu không thỏa khi người mua hỏi riêng một kiểu.
- Tin đăng tiếng Việt và câu hỏi là dữ liệu tổng hợp. Ảnh người mua được mô phỏng bằng ảnh phụ của chính sản phẩm đích. Mỗi câu có một sản phẩm được gán làm đích.
- Nhãn nhóm lấy từ benchmark. Ví dụ, mục `0692674543` có tiêu đề sách tô màu và mang nhãn tai nghe. Hai danh mục tiếng Việt và tiếng Anh cũng có kích thước khác nhau.
- Danh mục gốc thiếu thời điểm đăng. Khi bằng điểm, web dùng ID bài để phân thứ tự. ID được gán theo thứ tự dòng trong danh mục gốc.
- MRR tính đến hết danh sách đúng loại hàng. Tỷ lệ thỏa là trung bình theo câu của các phép kiểm trong top 10, gồm cả loại hàng. Câu không có yêu cầu được bỏ qua khi lấy trung bình tỷ lệ thỏa.

Kịch bản chạy nằm trong `tools/web_coefficients/search/`. Prompt và câu trả lời thô nằm ở `raw/`.
