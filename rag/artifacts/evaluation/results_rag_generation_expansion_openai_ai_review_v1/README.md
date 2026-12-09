# Rà soát AI cho đợt sinh 104 câu (không phải nhãn người)

Người chấm: Claude (AI), 10/11/2026, theo yêu cầu của chủ dự án. **Không phải nhãn người**; không ghi vào cột `human_*` của `manual_answer_labels.csv`.

- **Mẫu:** 30 câu thuộc nhóm truy hồi, 5 câu cho mỗi cặp (loại câu hỏi: gốc, thị giác, pin 95%) × (nhánh chữ, chữ–ảnh). Chọn bằng thứ tự băm cố định theo seed 20261110, không dựa vào điểm judge. Danh sách ở cột `sample_index`.
- **Làm mù:** người chấm không xem kết quả judge tự động trước khi chấm xong; chỉ so sánh sau đó.
- **Cách chấm:** đọc câu trả lời, đối chiếu với đúng bằng chứng văn bản đã gửi cho mô hình (kể cả toàn văn khi cần) và xem ảnh catalog đã gửi cho các ca có nhận định thị giác.
- **Khác nhà cung cấp:** sinh và chấm tự động đều của OpenAI; người chấm ở đây là mô hình khác họ, nhưng vẫn là một mô hình AI, một người chấm, không có độ đồng thuận giữa người chấm.
- **Không độc lập đầy đủ với dự án:** người chấm cũng là trợ lý đã xây dựng quy trình đánh giá.

## Kết quả
- Có ít nhất một lỗi ở **9/30** câu (mẫu 11, 13, 14, 15, 16, 18, 20, 25, 29): ba nhận định bịa không có trong bằng chứng (cổng micro USB cho Nokia 5140 và Motorola W260g; "có thể mở khóa" cho iPhone SE), hai chỗ nói thiếu thông tin trong khi bằng chứng có (RAM của Galaxy S6, màu hồng của Nokia 6111), một chỗ bỏ qua bằng chứng mâu thuẫn (Note 5 vừa Factory Unlocked vừa AT&T locked), và một chi tiết thị giác không kiểm chứng được (viền đồng quanh camera ROG Phone 2).
- Judge tự động **không gắn cờ nhận định sai nào trong cả 9 câu này**; các cờ "unsupported" của judge trong mẫu (12 nhận định) đều là câu từ chối.
- Faithfulness thủ công trung bình 0,952 (chữ) và 0,967 (chữ–ảnh), mỗi nhánh 15 câu: **không có bằng chứng ảnh làm câu trả lời đúng hơn**.
- Mọi ca "pin 95%" và "từ chối" trong mẫu đều đúng.

## Giới hạn
Mẫu 30 câu từ 16 nhóm nguồn thiết kế sẵn; một người chấm AI; điểm số là ước tính đếm tay. Cần người thật kiểm lại ít nhất các câu có lỗi.
