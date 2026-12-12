# Tỷ lệ bài đúng màu trong top 10 khi tin đăng không ghi màu

Phân tích ngoài protocol. Chỉ xét câu hỏi có yêu cầu màu. Màu của mỗi bài trong top 10 được chấm theo tin gốc trước khi xóa màu; tỷ lệ đúng màu = bài đúng màu / (bài đúng màu + bài sai màu), bài gốc không ghi màu không được chấm. Chênh lệch so với mức 0 trên dữ liệu đã xóa màu; CI95 bootstrap cặp, p hoán vị dấu hai phía, chưa hiệu chỉnh.

| Tập | Số câu | Còn màu, mức 0 | Đã xóa màu, mức 0 | Mức 0,25 | Chênh lệch 0,25 [CI95] | p | Mức 0,5 | Chênh lệch 0,5 [CI95] | p |
|---|---:|---:|---:|---:|---|---:|---:|---|---:|
| validation_vi | 88 | 0.999 | 0.371 | 0.387 | +0.016 [+0.001, +0.031] | 0.039 | 0.396 | +0.025 [+0.000, +0.050] | 0.047 |
| search_vi | 232 | 0.986 | 0.321 | 0.349 | +0.028 [+0.018, +0.039] | 0.000 | 0.371 | +0.050 [+0.036, +0.065] | 0.000 |
| search_en | 136 | 0.989 | 0.361 | 0.385 | +0.023 [+0.012, +0.036] | 0.000 | 0.399 | +0.038 [+0.022, +0.055] | 0.000 |
| photo_vi | 226 | 0.991 | 0.443 | 0.456 | +0.013 [+0.006, +0.020] | 0.000 | 0.462 | +0.019 [+0.009, +0.029] | 0.000 |

Số bài đúng màu trung bình trong top 10 (còn màu mức 0 → xóa màu mức 0 → 0,25 → 0,5):

- validation_vi: 9.53 → 3.05 → 3.20 → 3.27
- search_vi: 9.36 → 2.56 → 2.78 → 2.95
- search_en: 9.52 → 2.94 → 3.13 → 3.26
- photo_vi: 9.40 → 3.46 → 3.57 → 3.61

Script: `tools/web_coefficients/search/posthoc_no_colour_match.py`.
