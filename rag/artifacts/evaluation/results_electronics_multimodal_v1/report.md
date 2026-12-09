# Thực nghiệm RecSys với dữ liệu bổ sung

User: 2380; catalog: 4781; train: 10080; validation: 2038; test: 2038.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.0466 | 0.0205 |
| bm3 | 0.0468 ± 0.0035 | 0.0198 ± 0.0017 |
| graph_multimodal | 0.0538 ± 0.0017 | 0.0233 ± 0.0008 |
| graph_multimodal_gcl | 0.0466 ± 0.0008 | 0.0248 ± 0.0016 |
| graph_text_only | 0.0561 ± 0.0023 | 0.0246 ± 0.0014 |
| lightgcn | 0.0540 ± 0.0051 | 0.0235 ± 0.0022 |
| vbpr | 0.0355 ± 0.0020 | 0.0169 ± 0.0017 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
