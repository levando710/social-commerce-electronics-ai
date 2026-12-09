# Thực nghiệm RecSys với dữ liệu bổ sung

User: 6000; catalog: 20392; train: 185089; validation: 6000; test: 6000.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.0143 | 0.0061 |
| bm3 | 0.0196 ± 0.0026 | 0.0108 ± 0.0007 |
| graph_text_only | 0.0229 ± 0.0011 | 0.0117 ± 0.0005 |
| lightgcn | 0.0213 ± 0.0026 | 0.0110 ± 0.0014 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
