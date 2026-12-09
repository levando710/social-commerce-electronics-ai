# Tìm kiếm theo câu hỏi và lịch sử người dùng — bộ mô phỏng điện thoại/phụ kiện

Đánh giá câu hỏi đầu tiên; không phải thử nghiệm hội thoại nhiều lượt hoặc đánh giá người dùng thật.

Trọng số lịch sử chọn bằng validation: **0.5**. Test chỉ chạy sau khi chọn.

| Phương án | Người test | Câu hỏi | HR@10 | NDCG@10 | HR@20 |
|---|---:|---:|---:|---:|---:|
| bm25 | 36 | 72 | 0.1389 | 0.0833 | 0.1806 |
| history_tfidf | 36 | 72 | 0.0556 | 0.0417 | 0.0833 |
| fusion_0.5 | 36 | 72 | 0.1389 | 0.0937 | 0.1944 |

Mỗi người có hai hội thoại mô phỏng; tính trung bình trong từng người trước khi tính toàn tập.
Nhãn chỉ có một sản phẩm đích, nên không dùng kết quả này để kết luận các sản phẩm khác là sai.

## Giới hạn

- First-query offline evaluation, not an interactive Co-Guiding experiment.
- Single hidden target labels: HR/NDCG measure target recovery, not precision of all recommendations.
- Two simulated personas per user are averaged within user, then across users.
- Catalog includes accessories; metadata snapshot is not historically time-verified.
- No GNN or LLM training in this experiment; no claim of human user benefit.
