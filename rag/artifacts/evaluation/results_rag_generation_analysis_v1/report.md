# Pilot sinh RAG có/không ảnh — kết quả và giới hạn

Dự kiến 12 câu trả lời; sinh được 9, chấm tự động được 8. Đã bắt đầu 18 request; dừng khi Gemini báo 429/hết quota ngày, không retry. Một probe kết nối trước pilot được ghi riêng.

| Arm | Dự kiến | Sinh được | Judge hợp lệ | Supported / unsupported / unknown | Faithfulness theo judge* |
|---|---:|---:|---:|---|---:|
| text_only | 6 | 5 | 4 | 35 / 2 / 0 | 0.945946 |
| text_image | 6 | 4 | 4 | 40 / 1 / 1 | 0.975610 |

*Tỷ lệ supported trên claim được judge xác định, không tính unknown vào mẫu số; không phải độ chính xác do con người xác nhận. Relevance 0–2 do cùng provider chấm đạt trung bình 2 trên các output hợp lệ, chưa xác nhận bằng người chấm.

Có 4 cặp câu hỏi hoàn chỉnh, thuộc 2 nhóm context; chưa kết luận lợi ích của ảnh từ mẫu nhỏ và các giá trị trên.

## Trường hợp cần xem lại

Judge gắn unsupported cho các câu nói không có thông tin/ảnh để xác định vị trí camera. Ví dụ A51 là context thứ ba, trong khi generator chỉ được gửi ảnh của S20+ và M51; phát biểu không có ảnh A51 cần được người chấm kiểm lại thay vì mặc nhận là hallucination. Không sửa nhãn judge gốc để làm đẹp điểm.

AI đã xem hai ảnh S20+/M51 để đối chiếu: ảnh thứ nhất có mặt trước và mặt sau, ảnh thứ hai là mặt trước. Đây là ghi nhận kiểm tra bằng AI, không phải nhãn người hoặc đánh giá toàn bộ claim.

## Chấm bởi người thật

Mở `../results_rag_generation_pilot_v1/human_review.html`, đọc đúng evidence và điền `manual_answer_labels.csv` trong cùng thư mục. Không lấy điểm judge làm đáp án chuẩn. Cột nhãn người được giữ riêng, không tự điền.

Nine generated and eight judged answers out of twelve planned; keep missing and failed cases in coverage.
Only two of three source groups have both arms judged; no independent user interval.
Judge unsupported flags include statements about missing evidence; these may be judge errors and require human adjudication.
Do not equate same-provider judge faithfulness with factual correctness or a real-world hallucination rate.
Reference/quote validation establishes matching supplied sources, not semantic entailment.
No automatic retries after quota exhaustion; raw outputs and original judgments remain unchanged.