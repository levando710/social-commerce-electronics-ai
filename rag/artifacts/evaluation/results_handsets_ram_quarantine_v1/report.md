# Thực nghiệm RecSys với dữ liệu bổ sung

User: 10405; catalog: 1002; train: 11403; validation: 152; test: 152.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.1842 | 0.0931 |
| graph_multimodal | 0.1206 ± 0.0201 | 0.0660 ± 0.0099 |
| graph_multimodal_gcl | 0.1513 ± 0.0342 | 0.0741 ± 0.0160 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
