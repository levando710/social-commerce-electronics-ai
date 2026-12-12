# Kênh ảnh theo chữ khi tin thiếu màu theo tỷ lệ thật của Chợ Tốt

Phân tích ngoài protocol đã khóa của `web_coefficients_v1`. Mỗi tin bị xóa màu (ô màu và từ chỉ màu trong tiêu đề, mô tả) với xác suất bằng tỷ lệ tin Chợ Tốt cùng loại không ghi màu ở đâu: điện thoại 10,7%, laptop 73,6%, tai nghe 27,5%. Các hệ số khác giữ đúng lựa chọn của protocol.

**Luật chọn (ghi trước khi chạy):** chọn trên validation tiếng Việt theo NDCG@10 trung bình trong các mức 0; 0,25; 0,5; 1. Chỉ thay mức 0,25 đang dùng khi mức tốt nhất hơn 0,25 với CI95 cặp nằm trên 0. Tập test chạy một lần sau khi đã chọn và không làm đổi lựa chọn. CI95 bootstrap cặp, p hoán vị dấu hai phía, chưa hiệu chỉnh.

| Ngôn ngữ | Loại | Số tin | Tin bị xóa màu |
|---|---|---:|---:|
| vi | dien-thoai | 572 | 62 (10.8%) |
| vi | laptop | 921 | 648 (70.4%) |
| vi | tai-nghe | 1507 | 418 (27.7%) |
| en | dien-thoai | 980 | 104 (10.6%) |
| en | laptop | 2587 | 1851 (71.6%) |
| en | tai-nghe | 5289 | 1479 (28.0%) |

**Kết quả chọn:** mức tốt nhất trên validation là 0.5; hệ số được chọn: **0.25**.

| Tập | Số câu | NDCG@10 mức 0 | 0,25 | 0,5 | 1 | 0,25 − 0 [CI95] | p | 0,5 − 0,25 [CI95] | p | 1 − 0,25 [CI95] | p |
|---|---:|---:|---:|---:|---:|---|---:|---|---:|---|---:|
| validation_vi | 300 | 0.2048 | 0.2046 | 0.2070 | 0.2023 | -0.0002 [-0.0123, +0.0123] | 0.974 | +0.0024 [-0.0037, +0.0095] | 0.487 | -0.0023 [-0.0153, +0.0108] | 0.733 |
| search_vi | 780 | 0.2094 | 0.2050 | 0.2015 | 0.1939 | -0.0044 [-0.0109, +0.0022] | 0.191 | -0.0035 [-0.0091, +0.0021] | 0.221 | -0.0111 [-0.0191, -0.0034] | 0.005 |
| search_en | 780 | 0.1350 | 0.1351 | 0.1351 | 0.1341 | +0.0001 [-0.0053, +0.0058] | 0.983 | +0.0001 [-0.0037, +0.0040] | 0.966 | -0.0009 [-0.0070, +0.0054] | 0.773 |
| photo_vi | 735 | 0.3656 | 0.3651 | 0.3629 | 0.3590 | -0.0005 [-0.0043, +0.0033] | 0.802 | -0.0022 [-0.0063, +0.0017] | 0.272 | -0.0062 [-0.0122, -0.0002] | 0.041 |

Tỷ lệ bài đúng màu trong top 10 (chỉ câu hỏi có yêu cầu màu, chấm theo tin gốc):

| Tập | Số câu | Mức 0 | 0,25 | 0,5 | 1 | 0,25 − 0 [CI95] | p | Bài đúng màu/10 (0 → 0,25 → 0,5 → 1) |
|---|---:|---:|---:|---:|---:|---|---:|---|
| validation_vi | 88 | 0.949 | 0.953 | 0.950 | 0.954 | +0.004 [-0.002, +0.011] | 0.311 | 9.30 → 9.34 → 9.32 → 9.32 |
| search_vi | 232 | 0.927 | 0.928 | 0.932 | 0.934 | +0.001 [-0.001, +0.004] | 0.390 | 9.03 → 9.05 → 9.07 → 9.10 |
| search_en | 136 | 0.946 | 0.948 | 0.949 | 0.950 | +0.002 [+0.000, +0.006] | 0.500 | 9.36 → 9.38 → 9.38 → 9.39 |
| photo_vi | 226 | 0.931 | 0.933 | 0.934 | 0.936 | +0.002 [-0.001, +0.005] | 0.157 | 9.07 → 9.08 → 9.08 → 9.10 |

Thời gian chạy 4.8 phút. Script: `tools/web_coefficients/search/posthoc_colour_realistic.py`.
