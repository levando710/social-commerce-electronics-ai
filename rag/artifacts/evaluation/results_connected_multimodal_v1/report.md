# Thực nghiệm RecSys với dữ liệu bổ sung

User: 1546; catalog: 4435; train: 6259; validation: 1228; test: 1229.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.0724 | 0.0395 |
| bm3 | 0.0865 ± 0.0086 | 0.0583 ± 0.0037 |
| graph_multimodal | 0.0900 ± 0.0019 | 0.0583 ± 0.0028 |
| graph_multimodal_gcl | 0.0635 ± 0.0016 | 0.0446 ± 0.0014 |
| graph_text_only | 0.1012 ± 0.0005 | 0.0667 ± 0.0017 |
| lightgcn | 0.1028 ± 0.0023 | 0.0693 ± 0.0019 |
| vbpr | 0.0735 ± 0.0046 | 0.0414 ± 0.0034 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
