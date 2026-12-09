# Phạm vi hiện tại: chỉ điện thoại

Theo quyết định của người thực hiện ngày 29/10/2026, trước mắt chỉ triển khai và đánh giá trên **điện thoại di động**: iPhone, điện thoại Android và điện thoại phổ thông có đủ dữ liệu. Chưa mở rộng sang laptop, máy tính bảng hoặc các ngành hàng khác. Phụ kiện như ốp, kính bảo vệ, cáp, sạc, pin rời, tai nghe và linh kiện thay thế không thuộc catalog phục vụ hiện tại.

Phạm vi này thu hẹp **loại sản phẩm**, không bỏ các thành phần nghiên cứu: truy vấn hội thoại, văn bản/thông số/ảnh, cá nhân hóa từ lịch sử điện thoại, graph/GCL, RAG–RecSys và đánh giá đối chứng. Không yêu cầu người dùng có lịch sử phụ kiện để được gợi ý điện thoại. Đây là lựa chọn triển khai của người thực hiện, chưa phải xác nhận đã được giảng viên phê duyệt phạm vi luận văn.

## Luồng dùng thử

`chat_app.py` mặc định chỉ giữ các ứng viên điện thoại. Nhánh mới `--handsets` dùng dataset `handsets_only_v2`, corpus 1.002 ứng viên điện thoại và các model train riêng trên dataset này. Lọc phạm vi áp dụng cho corpus truy hồi, BM25, thứ hạng dense, feed, ảnh phục vụ và catalog của profile trình duyệt. Với dense/query head, lọc trước khi cắt top-K để phụ kiện không chiếm hết ứng viên. Nhánh `--connected` cũ chỉ giới hạn đầu ra của model hỗn hợp, không phải model đã train riêng cho điện thoại.

```powershell
.\rag\.venv\Scripts\python.exe -B rag\scripts\chat_app.py --handsets --method legacy --interaction-db rag\.cache\handset_browser.sqlite
```

Bỏ `--method legacy` để dùng truy hồi neural đa phương thức từ cache. Dùng database profile riêng để tách lượt dùng thử điện thoại với demo hỗn hợp trước đây. Cờ `--historical-mixed-catalog` chỉ phục vụ tái hiện demo cũ và kiểm thử, không phải phạm vi triển khai hiện tại.

## Dữ liệu và số liệu cũ

Kết quả rà soát tự động bảo thủ hiện tại trong [phone_scope_v3/audit.json](data_discovery/phone_scope_v3/audit.json); v1/v2 giữ lịch sử bộ lọc trước khi sửa trường hợp tên hãng bị nhầm thành điện thoại:

| Catalog | Tổng sản phẩm | Ứng viên điện thoại qua bộ lọc |
|---|---:|---:|
| Catalog connected | 4.435 | 91 |
| Catalog RAG ban đầu | 1.136 | 919 |
| Catalog điện thoại mới, gộp không trùng ASIN | — | 1.002 |

Đây là số ứng viên tự động, chưa phải nhãn đã được người xác nhận. Bộ lọc dùng title và danh mục cụ thể; danh mục cha “Cell Phones & Accessories” không chứng minh sản phẩm là điện thoại. Tên lạ, bundle hoặc metadata mâu thuẫn có thể bị loại bảo thủ. Các file `*_catalog_review.csv` giữ nhãn thủ công trống để đối chiếu; chưa tự coi là đã được duyệt.

**Không dùng các chỉ số cũ trên 4.435 item như kết quả phone-only.** Giữ nguyên dataset, model và báo cáo lịch sử để truy vết. Khi chiếu split connected cũ xuống 91 ứng viên, chỉ còn 78 tương tác train; hội thoại có mục tiêu điện thoại còn 6 user train, 0 validation và 2 test. Đây chỉ là chẩn đoán độ phủ, không phải split nghiên cứu mới hợp lệ. Không thể chỉ lọc phụ kiện rồi dùng tiếp bảng joint/Co-Guiding trước đây làm kết luận riêng về điện thoại.

Đã dựng dataset riêng `handsets_only_v2`: 10.405 user review, 11.403 train, 152 validation và 152 test. Các user một/hai positive điện thoại chỉ làm ngữ cảnh train; chỉ user có từ ba positive được chia holdout. Metadata bỏ review/rating, và toàn bộ user hội thoại cũ bị loại khỏi archive mới. V1 giữ làm chẩn đoán graph quá thưa, không dùng để train model hiện hành. Kế hoạch và giới hạn: [HANDSET_PLAN_2026_10_29.md](data_discovery/HANDSET_PLAN_2026_10_29.md).

## Ưu tiên công việc kế tiếp

1. Rà soát thủ công catalog ứng viên điện thoại mới; không coi nhãn tự động là xác nhận con người.
2. Tiếp tục mở rộng lịch sử điện thoại và độ phong phú của nhóm đánh giá; dataset v2 vẫn chỉ có 152 user đủ holdout và mục tiêu test đều warm.
3. Tạo benchmark truy vấn điện thoại và đánh giá người trên một phần mẫu; giữ nguồn câu hỏi mô phỏng phân biệt với người thật.
4. Hoàn thiện phân tích baseline/graph/GCL trên cùng split phone-only mới; joint và Co-Guiding cần thêm benchmark hội thoại điện thoại đủ cohort trước khi đánh giá.

Chưa cần thêm GPU để chốt phạm vi. Nút thắt của split connected hiện tại là độ phủ lịch sử và nhãn hội thoại riêng cho điện thoại.
