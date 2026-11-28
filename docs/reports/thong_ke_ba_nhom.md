# Thống kê ba nhóm hàng: điện thoại, laptop, tai nghe

Nguồn: metadata và đánh giá của Amazon Reviews 2023 (hai danh mục Electronics và Cell_Phones_and_Accessories). Sản
phẩm được gán nhóm bằng đúng một phần tử trong đường dẫn danh mục của Amazon, không dùng nhận diện theo tiêu đề. Tương
tác tích cực là đánh giá từ 4 sao trở lên.

## 1. Quy mô trong nguồn dữ liệu (gồm cả nhóm dự phòng máy ảnh và TV)

| Nhóm | Sản phẩm trong danh mục | Sản phẩm có tương tác tích cực | Lượt đánh giá | Lượt tích cực | Người dùng tích cực | Người dùng có từ 2 tương tác | Lọc 5-core trong nhóm (tương tác / người dùng / sản phẩm) |
|---|---|---|---|---|---|---|---|
| Điện thoại | 7.609 | 1.177 | 26.167 | 18.987 | 15.585 | 2.545 | 0 / 0 / 0 |
| Laptop | 32.945 | 5.739 | 124.135 | 90.526 | 79.997 | 7.821 | 0 / 0 / 0 |
| Tai nghe | 56.048 | 16.475 | 869.803 | 632.779 | 440.833 | 118.404 | 17.085 / 2.443 / 1.237 |
| Máy ảnh (dự phòng) | 13.345 | 3.357 | 120.033 | 98.077 | 82.075 | 10.363 | 0 / 0 / 0 |
| TV (dự phòng) | 7.358 | 2.856 | 125.615 | 97.643 | 86.970 | 8.755 | 0 / 0 / 0 |

Nếu chỉ huấn luyện trong nội bộ một nhóm thì điện thoại và laptop không còn dữ liệu sau lọc 5-core. Vì vậy mô hình gợi
ý được huấn luyện trên **toàn bộ lịch sử** của người dùng, còn kết quả được **đánh giá riêng theo từng nhóm**. Máy ảnh
và TV không tốt hơn điện thoại và laptop về mặt này nên không thay nhóm.

## 2. Tập dùng để huấn luyện và đánh giá gợi ý

Lấy 4.000 người dùng cho mỗi nhóm (11.916 người dùng sau khi gộp phần trùng), chia theo thời gian: mỗi người một mục
tiêu validation và một mục tiêu test, phần còn lại để huấn luyện.

| Nhóm của sản phẩm | Tương tác huấn luyện | Sản phẩm có trong huấn luyện | Mục tiêu validation | Mục tiêu test | Trong đó sản phẩm chưa có tương tác (cold) |
|---|---|---|---|---|---|
| Điện thoại | 4.935 | 949 | 151 | 185 | 25 |
| Laptop | 5.595 | 2.503 | 122 | 126 | 51 |
| Tai nghe | 11.784 | 4.929 | 712 | 838 | 230 |
| Sản phẩm khác | 178.282 | 91.519 | 10.931 | 10.767 | 4.367 |
| **Toàn bộ** | 200.596 | 99.900 | 11.916 | 11.916 | 4.673 |

Hạn chế cần nêu khi báo cáo:

- Mục tiêu test của điện thoại (185) và laptop (126) ít, nên khoảng tin cậy của hai nhóm này rộng.
- Đây là đánh giá trên catalog đã biết trước (transductive), chia theo thời gian của từng người dùng, không cắt chung một
  mốc thời gian.

## 3. Truy vấn cho thí nghiệm truy hồi (C1, C2)

Catalog tìm kiếm gồm 980 điện thoại, 2.587 laptop và 5.289 tai nghe.

| Phần | Mỗi nhóm | Tổng |
|---|---|---|
| Huấn luyện bộ chọn trọng số | 160 | 480 |
| Validation | 100 | 300 |
| Test | 260 | 780 |

Truy vấn do mô hình ngôn ngữ viết (tổng hợp), **không phải truy vấn của người dùng thật**. Chia đều bốn loại: thông số,
ngoại hình, thương hiệu, nhu cầu.
