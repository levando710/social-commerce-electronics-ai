# Thực nghiệm RecSys với dữ liệu bổ sung

User: 2380; catalog: 4781; train: 8658; validation: 2038; test: 2038.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.0451 | 0.0197 |
| graph_multimodal | 0.0517 ± 0.0040 | 0.0228 ± 0.0020 |
| graph_multimodal_gcl | 0.0432 ± 0.0044 | 0.0216 ± 0.0024 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
