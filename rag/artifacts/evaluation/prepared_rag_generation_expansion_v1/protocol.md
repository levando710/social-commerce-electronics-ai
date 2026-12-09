# Đánh giá generation mở rộng — chuẩn bị offline, chưa gọi API

Đợt pilot v1 đã dừng vì quota. Giữ nguyên toàn bộ output, request journal và kết quả cũ. Đợt này là protocol mới; không sửa pilot hoặc tự thử lại request cũ. Mục tiêu là mở rộng bằng chứng sinh câu trả lời, không dùng API để thay phần train graph hay chứng minh joint learning tốt hơn.

## Mẫu và đầu vào cố định

- Nguồn: hai file frozen `results_handset_rag_dev_v2/cases.jsonl` và `results_handset_rag_test_v2/cases.jsonl`. Đây là các tập đã xem kết quả truy hồi, không gọi là tập kiểm định độc lập mới.
- Chọn đúng một cách hỏi Việt/intent theo ID `_vi_0`, hoặc `_vi` cho ca từ chối. Không chọn theo câu trả lời/điểm generation. Có 20 nhóm nguồn: 16 retrieval và 4 expected-abstention. Ba nhóm đã được dùng trong pilot vẫn ghi là nguồn cũ, không tuyên bố tất cả đều mới.
- Mỗi nhóm retrieval có ba câu: câu gốc; mô tả màu/vị trí camera nhìn thấy; hỏi có xác nhận được sức khỏe pin 95% và chưa thay màn hình không. Câu thứ ba kiểm khả năng nói thiếu bằng chứng, không cung cấp nhãn tình trạng sản phẩm.
- Bốn nhóm từ chối dùng câu gốc, CONTEXT rỗng. Không giả tạo kết quả truy hồi cho đủ ảnh. Hai arm ở đây là đối chứng không có ảnh, không đưa vào kết luận lợi ích ảnh.
- Mỗi câu có hai arm cùng câu hỏi/text context: text-only và text+image, tối đa hai ảnh thật, một ảnh/sản phẩm theo thứ tự context. Gắn doc_id, image_id, MIME và SHA256. Thiếu/corrupt ảnh ở nhóm retrieval phải dừng preflight, không âm thầm bỏ ảnh.
- Tổng dự kiến: **52 cặp câu hỏi, 104 câu trả lời, tối đa 208 request gồm 104 generation + 104 judge**. Các cặp/câu thiết kế chung nguồn không phải người dùng độc lập.
- Chỉ question/context catalog đi vào prompt. Không dùng future dialogue, target review, gold label hoặc kết quả judge làm đầu vào generator. Đây là kiểm định sinh trên context có sẵn, chưa chạy lại retrieval và chưa phải agent hội thoại nhiều lượt.

## Khi thực thi sau này

Model dự kiến `gemini-2.5-flash`, phải xác nhận model còn dùng được trên project trước khi chốt đợt chạy. Temperature 0, thinking 0, generation tối đa 1.024 output token; judge tối đa 3.072. Không tự đổi model giữa đợt. Nếu cần model khác, tạo protocol/output mới. Không dùng Google Search grounding, không fine-tune Gemini.

Chưa có executor cho đợt mở rộng này. Script `prepare_generation_expansion.py` chỉ chuẩn bị dữ liệu/prompt, không thực hiện HTTP. Bước triển khai tiếp theo là runner đọc manifest và kiểm lại source/image hash, có durable request journal, giới hạn request, ghi usage/thời gian, bảo toàn request đã bắt đầu và dừng ở lỗi đầu tiên. Không tự retry hoặc ghi đè output. Phải có cấu hình ngân sách cụ thể trước lần chạy trả phí; `budget.json` hiện là ước tính, không phải cơ chế khóa chi phí.

Judge nhận đúng bằng chứng generator đã thấy; phân claim supported/unsupported/unknown, quote nguyên văn hoặc image_id hợp lệ. Không coi lời nói thiếu bằng chứng là claim thông số khẳng định. Giữ nguyên output judge kể cả khi nghi sai; kiểm schema/quote/ID không xác minh ngữ nghĩa. Cùng provider chấm vẫn có sai lệch; tạo sheet nhãn người trống để kiểm một mẫu, không tự điền điểm người.

Báo planned/generated/judged, missing/unknown, faithfulness micro và macro, relevance 0/1/2, citation audit và usage thực tế. Câu không có claim xác định không tự cho faithfulness = 1. Tách theo task/cohort, tổng hợp theo nhóm nguồn; không lấy 104 output làm 104 người. Không tính CI hiệu quả người dùng từ các câu thiết kế này. Báo kết quả âm. Kết quả judge không được gọi là độ chính xác thực tế hoặc hallucination rate đã xác minh.

## Chi phí dự kiến

Giá Standard Gemini 2.5 Flash kiểm ngày 08/11/2026: input text/image/video **0,30 USD / triệu token**, output gồm thinking **2,50 USD / triệu token**, theo [Google](https://ai.google.dev/gemini-api/docs/pricing). Không áp giá cached/batch để làm thấp dự toán.

Kịch bản giả định 6.000 input token/request đã bao gồm ảnh, cả generation lẫn judge; dùng hết output cap. Với 208 request, chi phí tính ra **1,43936 USD**, chưa thuế. Đây là giả định lập kế hoạch, không phải đếm token thực tế, báo giá đảm bảo hoặc giới hạn chi tiêu. Input có thể cao hơn, giá/model có thể đổi. Có thể dành khoảng **3 USD cho đợt này** sau khi kiểm payload và runner; không hiểu là đã được phép tự mua dịch vụ hoặc vượt ngân sách.

Mua/nâng tier tại project Gemini API trong AI Studio/Cloud Billing. [Tài liệu billing](https://ai.google.dev/gemini-api/docs/billing) hiện nêu prepay thường tối thiểu 5 USD hoặc tương đương, UI có thể hiển thị mức theo vùng/tài khoản; phải xem mức thực tế trước khi nạp. Không nhầm gói chat Google AI Pro với billing của API project. Chưa đổi billing, chưa mua hoặc gọi API trong công việc chuẩn bị này.

## Ưu tiên ngoài API

1. Runner và phân tích generation theo protocol này; kiểm offline bằng HTTP mock trước khi chạy thật.
2. Protocol agent nhiều lượt riêng, không ghép tương lai của transcript SWAP thành first query và không gọi kiểm thử trạng thái là user study.
3. Tích hợp luồng web → lưu tương tác → đọc hồ sơ → truy hồi/gợi ý; hiện đã có demo/SQLite nhưng chưa có chứng cứ toàn luồng trên web thật của người dùng.
4. Gửi bản thảo chương 1–2 cùng các kết quả âm cho cô góp ý. Không cần chờ thêm lượt train mới để có bản gửi.

Chưa thể khẳng định nâng chất lượng joint chỉ bằng thêm lượt API hay GPU. Mọi thay đổi phương pháp sau khi đã xem test phải báo là phát triển/thăm dò, không tái gắn nhãn thành thử nghiệm xác nhận độc lập.
