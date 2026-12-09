# Thực nghiệm RecSys với dữ liệu bổ sung

User: 8203; catalog: 3799; train: 43763; validation: 8203; test: 8203.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.0474 | 0.0234 |
| bm3 | 0.0547 ± 0.0008 | 0.0263 ± 0.0006 |
| graph_multimodal | 0.0552 ± 0.0008 | 0.0276 ± 0.0007 |
| graph_multimodal_gcl | 0.0462 ± 0.0013 | 0.0233 ± 0.0009 |
| graph_text_only | 0.0557 ± 0.0025 | 0.0274 ± 0.0006 |
| lightgcn | 0.0542 ± 0.0004 | 0.0269 ± 0.0002 |
| vbpr | 0.0316 ± 0.0013 | 0.0157 ± 0.0006 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
