# Thực nghiệm cổng gợi ý giá

## Kết quả trên test

Quy tắc đã chọn trả giá cho 100.00% số tin, so với 92.83% với cổng hiện tại. APE trung vị trên các tin được trả giá lần lượt là 14.00% và 12.87%. Mốc đoán trên các tin mà quy tắc đã chọn trả giá có APE trung vị 61.31%.

APE là sai số tuyệt đối chia cho giá rao thật. Mốc đoán là trung vị giá trên train cùng loại hàng, tính sai số trên đúng các tin được trả giá của mỗi quy tắc.

| Loại hàng | Quy tắc | Tin được trả giá | Tỉ lệ | APE mô hình [KTC 95%] | APE đoán [KTC 95%] |
|---|---|---:|---:|---:|---:|
| Tai nghe | Đã chọn | 402/402 | 100.00% | 32.63% [28.33% đến 36.27%] | 75.00% [71.43% đến 81.46%] |
| Tai nghe | Hiện tại | 199/402 | 49.50% | 21.85% [18.40% đến 28.24%] | 69.69% [66.67% đến 71.43%] |
| Laptop | Đã chọn | 1393/1393 | 100.00% | 12.50% [11.75% đến 13.45%] | 49.47% [46.93% đến 51.28%] |
| Laptop | Hiện tại | 1374/1393 | 98.64% | 12.43% [11.73% đến 13.43%] | 48.66% [46.91% đến 51.28%] |
| Điện thoại | Đã chọn | 1761/1761 | 100.00% | 12.78% [12.00% đến 14.13%] | 65.71% [64.42% đến 66.86%] |
| Điện thoại | Hiện tại | 1728/1761 | 98.13% | 12.50% [11.72% đến 13.47%] | 65.71% [64.31% đến 66.67%] |
| Gộp ba loại | Đã chọn | 3556/3556 | 100.00% | 14.00% [13.28% đến 14.50%] | 61.31% [60.00% đến 63.17%] |
| Gộp ba loại | Hiện tại | 3301/3556 | 92.83% | 12.87% [12.24% đến 13.59%] | 60.00% [58.42% đến 61.33%] |

Cổng hiện tại chặn khi không rõ dòng và (không rõ hãng hoặc `2 × số thiếu ≥ số thông số chính`).
Protocol yêu cầu APE trung vị của các tin được trả giá trên test không cao hơn mốc đoán.

## Chọn quy tắc trên validation

Chọn theo từng loại hàng vì số thông số chính khác nhau. Ưu tiên quy tắc chặn đúng tất cả nhóm có APE trung vị của mô hình ≥ mốc đoán. Khi không có quy tắc khớp, ưu tiên tỉ lệ trả giá cao nhất trong số quy tắc có các tin được trả giá với APE trung vị thấp hơn mốc đoán. Nếu đồng hạng, lấy quy tắc ít chặn nhất.

| Loại hàng | Quy tắc được chọn | Cách chọn | Điều kiện trên test |
|---|---|---|---|
| Tai nghe | Không chặn | Trả giá nhiều nhất | Đạt |
| Laptop | Không chặn | Khớp đúng các nhóm | Đạt |
| Điện thoại | Không chặn | Khớp đúng các nhóm | Đạt |

| Loại hàng | Ứng viên | Tỉ lệ trả giá | APE mô hình | APE đoán | Nhóm chặn lệch |
|---|---|---:|---:|---:|---:|
| Tai nghe | Không chặn | 100.00% | 39.69% | 72.22% | 1 |
| Tai nghe | Không rõ dòng và (không rõ hãng hoặc thiếu ≥ 2) | 73.15% | 32.97% | 66.67% | 5 |
| Tai nghe | Không rõ dòng và (không rõ hãng hoặc thiếu ≥ 1) | 47.57% | 25.70% | 66.61% | 6 |
| Tai nghe | Chặn khi không rõ dòng | 36.57% | 20.27% | 64.29% | 7 |
| Laptop | Không chặn | 100.00% | 11.08% | 49.97% | 0 |
| Laptop | Không rõ dòng và (không rõ hãng hoặc thiếu ≥ 3) | 98.89% | 11.05% | 49.74% | 3 |
| Laptop | Không rõ dòng và (không rõ hãng hoặc thiếu ≥ 2) | 98.61% | 11.05% | 49.47% | 4 |
| Laptop | Không rõ dòng và (không rõ hãng hoặc thiếu ≥ 1) | 96.45% | 11.00% | 48.65% | 5 |
| Laptop | Chặn khi không rõ dòng | 77.84% | 10.61% | 46.15% | 6 |
| Điện thoại | Không chặn | 100.00% | 13.41% | 65.88% | 0 |
| Điện thoại | Không rõ dòng và (không rõ hãng hoặc thiếu ≥ 1) | 97.87% | 13.30% | 65.71% | 2 |
| Điện thoại | Chặn khi không rõ dòng | 79.28% | 10.94% | 65.68% | 3 |

## Dữ liệu và đối chiếu

Giữ các dòng `usable` trong CSV sạch và gọi `train_listing_prices.split_of` với `group_id`. Hàm băm SHA-256 chuỗi `seed:group_id` với seed 20261128. Cấu hình chia 70/15/15 theo nhóm gần trùng.

SHA-256 của CSV, metadata và trọng số khớp artifact huấn luyện. Số dòng từng tập và danh sách `ad_id` cùng giá của test khớp hồ sơ đã lưu. `group_id` và `ad_id` không giao giữa các tập. So sánh với hàm web nguyên gốc trên từng tin cho kết quả trùng khi cổng hiện tại trả giá và khớp thông báo khi cổng từ chối.

| Loại hàng | Mô hình web | Train | Validation | Test | Trung vị train (đ) |
|---|---|---:|---:|---:|---:|
| Tai nghe | `title_mae_d8` | 1952 | 391 | 402 | 1,000,000 |
| Laptop | `title_mae_d6` | 6559 | 1435 | 1393 | 9,500,000 |
| Điện thoại | `baseline_median_similar` | 8486 | 1786 | 1761 | 5,800,000 |

## Sai số theo nhóm

`results.json` có đầy đủ các nhóm theo loại hàng, dòng máy, hãng và số thông số thiếu. Dòng và hãng được tính là rõ khi đặc trưng web khác `unknown`. Số thiếu tính theo `WANTED`. Khoảng tin cậy là percentile bootstrap ghép cặp theo dòng với 10.000 lần lấy mẫu, seed 20261211.

Bảng dưới đây liệt kê các nhóm có APE trung vị của mô hình bằng hoặc cao hơn mốc đoán.

| Tập | Loại hàng | Rõ dòng | Rõ hãng | Thiếu | Tin | APE mô hình [KTC 95%] | APE đoán [KTC 95%] |
|---|---|---|---|---:|---:|---:|---:|
| validation | Tai nghe | Có | Có | 2 | 4 | 84.37% [41.53% đến 349.41%] | 40.35% [17.65% đến 104.08%] |
| test | Laptop | Không | Không | 1 | 1 | 17.78% [17.78% đến 17.78%] | 5.56% [5.56% đến 5.56%] |
| test | Điện thoại | Không | Không | 1 | 1 | 80.00% [80.00% đến 80.00%] | 16.00% [16.00% đến 16.00%] |

## Ngưỡng cảnh báo trên test

Web chỉ xét `FEW_SIMILAR=20` khi nhận ra dòng máy. `ROUGH_ERROR=0.25` được so với APE trung vị trong metadata. Bảng dùng giá khi tắt cổng. Hai ngưỡng chỉ dùng để báo cáo.

| Loại hàng | Tin test | APE mô hình [KTC 95%] | APE đoán [KTC 95%] | APE metadata | Web cảnh báo thô |
|---|---:|---:|---:|---:|---|
| Tai nghe | 402 | 32.63% [28.33% đến 36.27%] | 75.00% [71.43% đến 81.46%] | 32.87% | Có |
| Laptop | 1393 | 12.50% [11.75% đến 13.45%] | 49.47% [46.93% đến 51.28%] | 12.46% | Không |
| Điện thoại | 1761 | 12.78% [12.00% đến 14.13%] | 65.71% [64.42% đến 66.86%] | 12.78% | Không |

| Loại hàng | Tin tương tự | Tin test | APE mô hình [KTC 95%] | APE đoán [KTC 95%] |
|---|---|---:|---:|---:|
| Tai nghe | Không rõ dòng | 246 | 44.83% [36.16% đến 51.00%] | 122.22% [88.52% đến 156.58%] |
| Tai nghe | < 20 | 65 | 33.57% [23.60% đến 48.57%] | 66.67% [56.52% đến 74.36%] |
| Tai nghe | ≥ 20 | 91 | 12.41% [11.20% đến 17.09%] | 70.50% [67.74% đến 72.22%] |
| Laptop | Không rõ dòng | 292 | 15.72% [13.85% đến 19.14%] | 61.11% [56.21% đến 67.23%] |
| Laptop | < 20 | 338 | 10.74% [9.53% đến 12.07%] | 46.53% [42.11% đến 51.28%] |
| Laptop | ≥ 20 | 763 | 12.24% [10.88% đến 13.47%] | 47.19% [45.08% đến 49.74%] |
| Điện thoại | Không rõ dòng | 331 | 46.74% [40.00% đến 52.00%] | 81.25% [67.76% đến 97.28%] |
| Điện thoại | < 20 | 522 | 10.42% [9.09% đến 11.76%] | 70.99% [65.71% đến 76.32%] |
| Điện thoại | ≥ 20 | 908 | 10.53% [9.83% đến 11.45%] | 63.17% [61.07% đến 64.85%] |

## Hạn chế

- Nhãn là giá rao. Tập gồm các tin đã qua lọc và giữ các trường có sẵn trong CSV, nên có thể khác bài người bán đang soạn. Tin mới gửi `NEW`, tin đã dùng hoặc qua sửa chữa gửi `GOOD` (web quy về `used`). Tai nghe hỗ trợ cả hai kiểu kết nối dùng lựa chọn `wireless`, phù hợp với thứ tự nhận diện của web.
- CatBoost dùng validation để dừng sớm và chọn mô hình. Hồ sơ huấn luyện đã dùng test để xét xuất mô hình web. Thực nghiệm chọn cổng trên validation.
- Nhóm ít tin cho khoảng tin cậy kém ổn định. Bootstrap lấy mẫu theo dòng trong một tập, nên có thể đánh giá thấp bất định nếu các tin cùng `group_id` tương quan.

Chạy lại từ gốc repo bằng `.venvs/pricing/Scripts/python.exe -B tools/web_coefficients/price_gate/run_price_gate.py`.
