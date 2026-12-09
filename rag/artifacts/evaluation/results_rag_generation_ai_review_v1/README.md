# Rà soát pilot generation bởi AI (không phải nhãn người)

Người chấm: Claude (AI), ngày 2026-11-09, theo yêu cầu của chủ dự án. **Đây không phải nhãn người** và không được ghi vào cột `human_*` hay báo là human evaluation.

- Đối tượng: 9 câu trả lời đã sinh trong `results_rag_generation_pilot_v1` (3 ca chưa sinh được vì quota nên không chấm).
- Phương pháp: đọc câu trả lời, đối chiếu bằng chứng đúng như đã gửi cho mô hình, xem 4 ảnh catalog đã gửi. Số claim là đếm thủ công, xấp xỉ.
- Không độc lập: người chấm đã xem cờ của judge tự động trước khi chấm; chỉ một người chấm; không có độ đồng thuận giữa người chấm.
- Cùng họ mô hình với bên sinh và judge nên có thể chia sẻ thiên lệch.
- Không sửa pilot, journal hay `manual_answer_labels.csv`. Chủ dự án có thể tự chấm lại và điền `human_*` ở file gốc.

## Phát hiện chính
- Cả 3 cờ 'unsupported' của judge đều rơi vào câu từ chối đúng (nói thiếu bằng chứng): judge tự động hạ điểm sai các câu từ chối.
- Judge bỏ sót lỗi thật: M51 'cả hai biến thể 128GB', và nhận xét pin M51 không có bằng chứng.
- Vì vậy chênh lệch faithfulness text_only so với text_image trong pilot (0,854 so với 0,958) không đáng tin; không dùng làm bằng chứng ảnh cải thiện chất lượng.
