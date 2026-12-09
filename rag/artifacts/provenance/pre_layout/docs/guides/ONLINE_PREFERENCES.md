# Hồ sơ sở thích từ hoạt động của người dùng ứng dụng

## Khởi động

```powershell
.\rag\.venv\Scripts\python.exe -m pip install -r rag/requirements-data.txt
.\rag\.venv\Scripts\python.exe -B rag/scripts/chat_app.py --co-guiding --interaction-db rag/.cache/user_interactions.sqlite
```

Truy cập `http://127.0.0.1:7860`. Chế độ này dùng corpus, chỉ mục và model demo cũ hiện có; chưa thay bằng catalog/model của tập connected mới. Có thể bỏ `--co-guiding` để chạy tìm kiếm legacy và danh sách gợi ý theo sở thích riêng, không nạp model RecSys. CLI vẫn mặc định không ghi lịch sử nếu không truyền `--interaction-db`.

Không phải huấn luyện thêm để bật chức năng này. Thư viện TF-IDF nằm trong `requirements-data.txt`; Gemini chỉ cần thiết khi yêu cầu sinh câu trả lời.

## Dữ liệu được lưu thế nào

- Mỗi trình duyệt có token ngẫu nhiên lưu trong cookie HttpOnly, SameSite=Strict; SQLite lưu token và các sự kiện. Không gán người mới vào user Amazon.
- Bảng `visitors`: định danh ngẫu nhiên và thời gian tạo; không cần tên, địa chỉ hoặc tiểu sử.
- Bảng `events`: visitor, mã sự kiện, loại hành động, sản phẩm/câu hỏi và thời gian server ghi nhận. Cùng mã sự kiện gửi lại không được tính hai lần; tái sử dụng mã cho hành động khác bị từ chối.
- Nút **Đánh dấu đã xem**, **Thích/Bỏ thích**, **Lưu/Bỏ lưu** chỉ ghi hành động do người dùng chọn. Chỉ hiển thị một kết quả không tự tính là đã xem/thích.
- Câu hỏi được ghi làm lịch sử tìm kiếm nhưng không tự gán thành sở thích dài hạn. Ví dụ hỏi mua máy cho mẹ một lần không biến thành sở thích của người dùng.

Cookie và dữ liệu tồn tại qua việc mở lại ứng dụng, nếu còn cùng cookie và file SQLite. Đây là định danh trình duyệt cho demo, chưa có tài khoản/đồng bộ nhiều thiết bị. Phiên hội thoại hiện tại vẫn có thời hạn và được giữ trong RAM.

## Cách tạo hồ sơ và gợi ý

Trong cửa sổ 2.000 sự kiện mới nhất, lấy trạng thái gần nhất của mỗi loại hành động trên mỗi sản phẩm. Trọng số xem/thích/lưu là 1/3/5; bỏ thích/bỏ lưu hủy trọng số tương ứng. Lặp lại nút thích không cộng vô hạn. Trọng số giảm một nửa sau 30 ngày kể từ hành động tương ứng.

Lấy trung bình vector TF-IDF metadata của các sản phẩm với trọng số trên, rồi tìm sản phẩm tương tự chưa tương tác. Không dùng review, điểm trung bình hoặc mô tả ảnh sinh sẵn làm vector sở thích. Khi chưa có lịch sử, dùng số review của catalog làm thứ tự khởi đầu, không gọi đó là cá nhân hóa.

Đây là baseline nội dung **không train mạng neural**, chưa phải GNN cập nhật online. Các trọng số là quy tắc khởi đầu, không phải xác suất và chưa được tối ưu bằng đánh giá người dùng.

## Liên kết với hội thoại

Khi bật Co-Guiding, thứ tự gợi ý từ hồ sơ trình duyệt định hướng truy hồi; ý định hiện tại và ràng buộc thông số vẫn kiểm soát cả bằng chứng và danh sách gợi ý. Ví dụ đã thích Samsung nhưng đang yêu cầu Nokia thì kết quả phải tuân theo Nokia. Không kết hợp token trình duyệt với `user_index` của hồ sơ nghiên cứu; API từ chối trường hợp đó.

Phiên hội thoại gắn với visitor tạo ra nó. Visitor khác không dùng chung session để truy cập ngữ cảnh. **Hội thoại mới** bắt đầu lại nhu cầu tức thời, vẫn giữ sở thích dài hạn. **Xóa sở thích** xóa sự kiện đã ghi và vô hiệu hóa các phiên hội thoại của visitor đó.

Phần lưu lịch sử là chức năng ứng dụng, không tự tạo nhãn cho báo cáo khoa học. Chưa thu thập nghiên cứu người dùng, chưa dùng các lần bấm thử làm dữ liệu train và chưa chứng minh cá nhân hóa tốt hơn với người thật.

## Kiểm tra đã chạy

Unit/HTTP tests kiểm tra cô lập visitor, lưu sau khi khởi tạo lại store, idempotency, hủy thích/lưu, giảm trọng số theo thời gian, query không tự thành sở thích, metadata retrieval, ý định hiện tại vượt sở thích cũ, ràng buộc session và xóa lịch sử. Kiểm tra endpoint ảnh chỉ đọc các ảnh đã có trong corpus, không đọc file SQLite qua đường dẫn tùy ý.
