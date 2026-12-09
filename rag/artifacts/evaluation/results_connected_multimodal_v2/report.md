# Thực nghiệm RecSys với dữ liệu bổ sung

User: 1546; catalog: 4435; train: 6259; validation: 1228; test: 1229.

Chọn checkpoint bằng validation; full-catalog ranking, loại item đã thấy, báo cáo cả cold-item.

| Mô hình | HR@10 | NDCG@10 |
|---|---:|---:|
| Pop | 0.0724 | 0.0395 |
| bm3 | 0.0871 ± 0.0088 | 0.0581 ± 0.0036 |
| graph_multimodal | 0.1044 ± 0.0052 | 0.0681 ± 0.0029 |
| graph_multimodal_gcl | 0.0822 ± 0.0085 | 0.0557 ± 0.0050 |
| graph_text_only | 0.0955 ± 0.0057 | 0.0632 ± 0.0027 |
| lightgcn | 0.1028 ± 0.0023 | 0.0693 ± 0.0019 |
| vbpr | 0.0735 ± 0.0046 | 0.0414 ± 0.0034 |

Các baseline là bản triển khai nội bộ, không phải tái lập benchmark chính thức.
Kết quả là dự đoán review tích cực theo từng user; không phải thử nghiệm người dùng thật hay hội thoại tương tác.
Các nhóm user hội thoại và user review bổ sung được báo cáo riêng trong experiment.json.
Thu nhỏ batch không loại bỏ bộ nhớ đồ thị: mỗi batch vẫn lan truyền toàn đồ thị thưa.
Độ lệch chuẩn qua seed không phải khoảng tin cậy theo quần thể người dùng.
