# Tìm kiếm theo câu hỏi và lịch sử người dùng — Electronics

Đánh giá câu hỏi đầu tiên; không phải thử nghiệm hội thoại nhiều lượt hoặc đánh giá người dùng thật.

Trọng số lịch sử chọn bằng validation: **1**. Test chỉ chạy sau khi chọn.

| Phương án | Người test | Câu hỏi | HR@10 | NDCG@10 | HR@20 |
|---|---:|---:|---:|---:|---:|
| bm25 | 38 | 76 | 0.2632 | 0.2442 | 0.3289 |
| history_tfidf | 38 | 76 | 0.0263 | 0.0263 | 0.0526 |
| fusion_1 | 38 | 76 | 0.2895 | 0.2608 | 0.3421 |

Mỗi người có hai hội thoại mô phỏng; tính trung bình trong từng người trước khi tính toàn tập.
Nhãn chỉ có một sản phẩm đích, nên không dùng kết quả này để kết luận các sản phẩm khác là sai.

## Giới hạn

- First-query offline evaluation, not an interactive Co-Guiding experiment.
- Single hidden target labels: HR/NDCG measure target recovery, not precision of all recommendations.
- Two simulated personas per user are averaged within user, then across users.
- Catalog includes accessories; metadata snapshot is not historically time-verified.
- No GNN or LLM training in this experiment; no claim of human user benefit.
