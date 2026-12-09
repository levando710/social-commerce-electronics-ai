# Cách hiểu và trình bày đồ án bằng lời dễ hiểu

Tài liệu này giúp giải thích luồng xử lý; số liệu/trạng thái mới nhất đọc tại [tiến độ mở rộng](../data_discovery/EXTENSION_PROGRESS_2026_11_08.md). Bản học thuật và công thức nằm ở [chương 1–2](CHUONG_1_2.md). Không dùng ví dụ minh họa bên dưới làm số liệu thực nghiệm.

## Dự án đang giải quyết việc gì

Người dùng vừa muốn tìm sản phẩm đúng nhu cầu hiện tại, vừa muốn nhận gợi ý hợp với những gì họ thường quan tâm. Ví dụ, một người thường xem điện thoại chơi game nhưng hôm nay hỏi mua máy cho mẹ: hệ phải ưu tiên câu hỏi hôm nay, dùng lịch sử để hỗ trợ khi phù hợp. Lịch sử không được tự động lấn át yêu cầu rõ ràng.

Hệ thống cần làm ba việc riêng: tìm được sản phẩm/bằng chứng liên quan; xếp hạng sản phẩm cho từng người; dùng bằng chứng để trả lời. Làm tốt một việc chưa đủ chứng minh cả ba việc tốt.

## Dữ liệu công khai và dữ liệu của người đang dùng web

Amazon cung cấp các tương tác/review cũ để huấn luyện và kiểm tra mô hình offline. Trong nghiên cứu, một review tích cực được dùng như tín hiệu quan tâm; không gọi đó là click hoặc mua hàng đã được xác minh. SWAP/UNIBA cung cấp câu hỏi mô phỏng gắn với user và mục tiêu, không phải toàn bộ hội thoại người thật. VOGUE bổ sung một pilot hội thoại người–người ngoài miền, với quy mô và cách đánh giá khác.

Khi gắn vào web thật, web phải ghi sự kiện xem sản phẩm, click, chat hoặc hành động rõ ràng vào DB của đúng tài khoản/phiên. AI đọc nguồn đó để tạo hồ sơ sở thích; người truy cập mới không tự mang lịch sử của một user Amazon. Một câu hỏi mua hộ cũng không mặc nhiên trở thành sở thích lâu dài.

Hồ sơ không nhất thiết là một đoạn “tiểu sử” viết bằng LLM hoặc bảng chấm điểm mọi loại nhu cầu. Có thể lưu lịch sử gốc và tính vector từ những sản phẩm đã quan tâm, kèm sở thích người dùng khai báo. Vector là biểu diễn để máy so độ gần; lịch sử và nguồn gốc vẫn cần giữ để giải thích và cập nhật.

## Phần nào được train, phần nào chỉ tính vector

MiniLM và CLIP đã được huấn luyện trước bởi bên phát hành. Dự án dùng chúng để biến chữ và ảnh thành vector, giữ nguyên trọng số encoder trong các thí nghiệm hiện tại.

Phần train của đồ án là embedding user/item trên graph, các phép chiếu đặc trưng và query head nhỏ. Graph nối người với sản phẩm đã tương tác, rồi nối sản phẩm với chữ, ảnh và thông số. Quá trình train điều chỉnh các tham số để mục phù hợp được xếp cao hơn. Đây không phải train Gemini, CLIP hay một LLM lớn từ đầu.

GCL tạo hai phiên bản graph bằng cách bỏ ngẫu nhiên một số cạnh lúc học, yêu cầu biểu diễn cùng một đối tượng vẫn tương đồng. Ý tưởng là bớt phụ thuộc vào một vài kết nối. Để biết có hiệu quả thật hay không phải thử cùng model khi bật/tắt GCL và thay đổi lượng dữ liệu; tên phương pháp chưa đủ làm bằng chứng.

## Một câu chat được xử lý thế nào

1. Lấy nội dung câu hỏi và phần lịch sử hợp lệ; hiểu hãng, dung lượng hoặc ràng buộc được nói rõ. Nếu người dùng đổi nhu cầu, loại điều kiện cũ bị mâu thuẫn.
2. Tìm bằng từ khóa BM25 và vector chữ/ảnh. Ghép các danh sách xếp hạng để lấy ứng viên và bằng chứng.
3. Đối chiếu điều kiện với thông số có nguồn. Thiếu thông số giữ là chưa xác minh; không đoán RAM từ dung lượng lưu trữ hoặc từ ảnh.
4. Dùng sở thích để hỗ trợ tìm/xếp hạng khi phù hợp. Chiều ngược lại, nhu cầu chat và evidence có thể điều chỉnh bảng gợi ý ở phiên hiện tại.
5. Generator nhận bằng chứng đã chọn, trả lời và dẫn mã sản phẩm/nguồn. Khi không gọi được API, demo có thể dùng câu tổng hợp theo mẫu; chế độ đó được ghi riêng.

Ảnh catalog có thể hỗ trợ mô tả màu sắc, kiểu dáng hoặc camera nhìn thấy. Nó không đủ chứng minh pin chai, độ bền thực tế, linh kiện bên trong hoặc tình trạng một chiếc máy cũ đang được bán.

## Vì sao phải chia train, validation và test

Train là dữ liệu dùng để học. Validation dùng để chọn cấu hình/checkpoint. Test dùng để đo sau khi đã chọn. Nếu đọc test rồi chỉnh mã nhiều lần cho điểm cao hơn, không còn được gọi đó là đánh giá trên một bài kiểm tra hoàn toàn mới.

Đợt follow-up hiện tại giữ nguyên kết quả cũ, ghi rõ đã từng xem cohort test, và không dùng test để chọn alpha/beta/checkpoint của suite mới. Việc này làm kết luận minh bạch; muốn xác nhận khả năng tổng quát hơn vẫn cần dữ liệu/cohort độc lập.

## Đọc kết quả sao cho đúng

- HR@10: có bao nhiêu trường hợp mục tiêu giữ lại xuất hiện trong 10 kết quả đầu. NDCG@10 còn tính mục tiêu đứng cao hay thấp.
- Chỉ có một target công bố không có nghĩa mọi sản phẩm khác đều không liên quan; relevance chưa chấm đầy đủ là một giới hạn của dữ liệu.
- Faithfulness theo judge: các nhận định được mô hình chấm cho là được context hỗ trợ. Nó khác độ đúng được con người kiểm chứng và khác độ đúng ngoài đời.
- Output bị lỗi API hoặc chưa được chấm vẫn phải báo. Không lấy vài câu thành công rồi gọi toàn hệ thống đúng gần 100%.
- Các câu cùng user hoặc cùng nhóm context có liên quan với nhau. Không coi chúng là nhiều người độc lập để làm khoảng tin cậy trông chắc hơn.

Query head cũ tìm lại train tốt nhưng test rất kém: đó là dấu hiệu học thuộc. Nhánh bổ sung giữ điểm tìm kiếm ngữ nghĩa frozen, chỉ cho graph hiệu chỉnh trong giới hạn. Cần so cả với frozen text và nhánh ngắt gradient để biết lợi ích đến từ đâu. Kết quả mới chỉ được kết luận khi đủ run và đã kiểm chứng checkpoint.

## Những điều có thể nói và phần phải nói rõ giới hạn

Có thể trình bày kiến trúc, code, dữ liệu nguồn, cách chia tập, baseline, checkpoint và các số đo đã chạy thật. Có thể báo một giả thuyết chưa được kết quả ủng hộ; đây vẫn là kết quả nghiên cứu cần giải thích.

Chưa nên nói hệ triệt tiêu mọi ảo giác, xử lý được mọi loại nhiễu xã hội, tốt hơn mọi baseline, nhận biết được tình trạng máy cũ, hoặc đã làm user study khi chưa có dữ liệu/đánh giá tương ứng. Nhãn do AI tạo phải giữ riêng với nhãn người thật.

## Tài liệu dùng khi trao đổi với cô

Ưu tiên gửi/trao đổi bản chương 1–2 đúng cấu trúc, bảng kết quả và giới hạn; chương 2 đã chứa thực nghiệm. Kèm hình SVG/draw.io gốc, file BibTeX và phụ lục lệnh chạy. Gói mã/review được chuẩn bị cục bộ, chưa được tự động công khai hoặc gửi cho ai.

Máy hiện tại đã train được các cấu hình nhỏ trên CPU. GPU có thể giúp những thí nghiệm nặng hơn nhưng không tự chữa lỗi dữ liệu, học thuộc, nhãn thiếu hoặc cách đánh giá chưa đúng. Khi tác vụ thật sự vượt tài nguyên máy, cần giữ checkpoint và báo rõ lỗi/bộ nhớ cần thêm.
