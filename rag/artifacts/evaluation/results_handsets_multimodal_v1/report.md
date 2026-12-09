# Thực nghiệm RecSys với dữ liệu bổ sung

User: 10405; catalog: 1002; train: 11403; validation: 152; test: 152.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.1842 | 0.0931 |
| bm3 | 0.2544 ± 0.0325 | 0.1371 ± 0.0215 |
| graph_multimodal | 0.1272 ± 0.0266 | 0.0661 ± 0.0153 |
| graph_multimodal_gcl | 0.1579 ± 0.0263 | 0.0833 ± 0.0167 |
| graph_text_only | 0.1184 ± 0.0174 | 0.0613 ± 0.0110 |
| vbpr | 0.2303 ± 0.0228 | 0.1300 ± 0.0177 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
