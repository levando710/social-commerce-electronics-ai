# Kênh ảnh theo chữ: phân tích bổ sung

Phân tích này nằm ngoài protocol đã khóa của `web_coefficients_v1` và không thuộc họ Holm. Cấu hình gốc là bộ thắng của thí nghiệm (ảnh theo chữ = 0). Cấu hình thay thế giữ mọi hệ số khác và chỉ đổi trọng số ảnh theo chữ. Chênh lệch = thay thế − gốc; CI95 bootstrap cặp, p hoán vị dấu hai phía.

| Ảnh theo chữ | Tập | Số câu | NDCG@10 gốc | NDCG@10 thay thế | Chênh lệch [CI95] | p | Recall@10 gốc → thay thế |
|---|---|---:|---:|---:|---|---:|---|
| 0.25 | validation_vi | 300 | 0.2085 | 0.2124 | +0.0038 [-0.0087, +0.0170] | 0.5618 | 0.3233 → 0.3433 |
| 0.25 | search_vi | 780 | 0.2272 | 0.2217 | -0.0055 [-0.0121, +0.0013] | 0.1152 | 0.3462 → 0.3474 |
| 0.25 | search_en | 780 | 0.1442 | 0.1462 | +0.0019 [-0.0033, +0.0076] | 0.4964 | 0.2282 → 0.2282 |
| 0.25 | photo_vi | 735 | 0.3994 | 0.3981 | -0.0013 [-0.0059, +0.0032] | 0.5693 | 0.5810 → 0.5823 |
| 0.5 | validation_vi | 300 | 0.2085 | 0.2146 | +0.0060 [-0.0105, +0.0232] | 0.4895 | 0.3233 → 0.3500 |
| 0.5 | search_vi | 780 | 0.2272 | 0.2192 | -0.0080 [-0.0177, +0.0018] | 0.1075 | 0.3462 → 0.3385 |
| 0.5 | search_en | 780 | 0.1442 | 0.1442 | -0.0000 [-0.0072, +0.0074] | 0.9918 | 0.2282 → 0.2231 |
| 0.5 | photo_vi | 735 | 0.3994 | 0.3961 | -0.0033 [-0.0095, +0.0026] | 0.2797 | 0.5810 → 0.5823 |

Câu hỏi có ràng buộc màu và câu hỏi về ngoại hình:

| Ảnh theo chữ | Tập | Nhóm | Số câu | NDCG@10 gốc → thay thế | Recall@10 gốc → thay thế |
|---|---|---|---:|---|---|
| 0.25 | validation_vi | màu | 88 | 0.1722 → 0.1888 | 0.2841 → 0.3182 |
| 0.25 | validation_vi | ngoại hình | 75 | 0.0839 → 0.1033 | 0.1600 → 0.2000 |
| 0.25 | search_vi | màu | 232 | 0.2051 → 0.2004 | 0.3276 → 0.3276 |
| 0.25 | search_vi | ngoại hình | 195 | 0.1278 → 0.1294 | 0.2256 → 0.2256 |
| 0.25 | search_en | màu | 136 | 0.1458 → 0.1459 | 0.2353 → 0.2279 |
| 0.25 | search_en | ngoại hình | 195 | 0.0674 → 0.0662 | 0.1333 → 0.1231 |
| 0.25 | photo_vi | màu | 226 | 0.4129 → 0.4099 | 0.6416 → 0.6327 |
| 0.25 | photo_vi | ngoại hình | 190 | 0.3528 → 0.3553 | 0.5526 → 0.5526 |
| 0.5 | validation_vi | màu | 88 | 0.1722 → 0.2003 | 0.2841 → 0.3182 |
| 0.5 | validation_vi | ngoại hình | 75 | 0.0839 → 0.1180 | 0.1600 → 0.2000 |
| 0.5 | search_vi | màu | 232 | 0.2051 → 0.2042 | 0.3276 → 0.3319 |
| 0.5 | search_vi | ngoại hình | 195 | 0.1278 → 0.1330 | 0.2256 → 0.2256 |
| 0.5 | search_en | màu | 136 | 0.1458 → 0.1396 | 0.2353 → 0.2132 |
| 0.5 | search_en | ngoại hình | 195 | 0.0674 → 0.0595 | 0.1333 → 0.1077 |
| 0.5 | photo_vi | màu | 226 | 0.4129 → 0.4063 | 0.6416 → 0.6372 |
| 0.5 | photo_vi | ngoại hình | 190 | 0.3528 → 0.3511 | 0.5526 → 0.5579 |

Thời gian chạy 3.7 phút. Script: `tools/web_coefficients/search/posthoc_image_weight.py`.
