# Câu hỏi mở (TODO(confirm))

Chỉ liệt kê các điểm **mới phát sinh** ngoài mục 14 của tài liệu thiết kế.

## Đang chờ xác nhận

Mỗi điểm đã chọn cách đơn giản, an toàn nhất và đang chạy theo cách đó.

1. **Tên trường mã OTP trong request** (AUTH-02, AUTH-08): tài liệu không ghi tên trường. Đang dùng `otp`
   (chuỗi 6 chữ số), ví dụ `{ "email": "...", "otp": "012345" }`. Cần thống nhất với frontend.
2. **HTTP status của `NOT_GROUP_MEMBER`**: catalog mục 10 xếp vào 403, nhưng mục 7.11 (GRP-11, GRP-13, GRP-18)
   ghi "404 NOT_GROUP_MEMBER" khi *đối tượng* không phải thành viên. Theo thứ tự ưu tiên ở mục 0 (quy tắc nghiệp vụ
   trước catalog): trả **404** cho các trường hợp đó, giữ **403** khi *người gọi* không phải thành viên
   (POST-01, CMT-02). Đề nghị sửa catalog mục 10 cho khớp.
3. **"2% cặp có quan hệ chặn" trong dữ liệu perf**: hiểu là ~2% số cặp quan hệ theo dõi (≈10.000 cặp chặn),
   không phải 2% của mọi cặp user (≈1 triệu cặp). Chỉ ảnh hưởng dữ liệu kiểm thử hiệu năng.

4. **"Nhắn tin đếm ngược theo thời gian thực"** (yêu cầu bổ sung 2026-11-03): đang hiểu là *tin nhắn tự hủy* —
   người gửi chọn 30 giây / 5 phút / 1 giờ / 1 ngày (API: `ttlSeconds` 5 giây – 7 ngày), bubble hiện đồng hồ đếm ngược,
   hết giờ thì ẩn nội dung với cả hai bên và job mỗi phút xóa hẳn nội dung khỏi DB; tin đã tự hủy không báo cáo được.

## Đã chốt (2026-11-02)

5. **Refresh token đã bị thu hồi hợp lệ mà vẫn được gửi lên** — *lệch câu chữ mục 4.2 có chủ đích.*
   Chỉ token bị thay do rotation (`revoked_reason = ROTATED`, quá 30 giây ân hạn) mới bị coi là dùng lại →
   thu hồi toàn bộ phiên, `401 REFRESH_TOKEN_REUSED`. Token bị thu hồi vì `LOGOUT`, `PASSWORD_CHANGED`,
   `PASSWORD_RESET`, `ADMIN_LOCK`, `REUSE_DETECTED` → chỉ trả `401 REFRESH_TOKEN_INVALID`, không thu hồi thêm.
   Lý do: tránh đăng xuất mọi thiết bị khi một tab còn giữ cookie cũ sau khi người dùng đăng xuất.
   Test: `AUTH05_refresh_withLoggedOutToken_returnsInvalid_andKeepsOtherSessions`.
6. **Logo thương hiệu** (ADM-07 `logoUrl`): thêm purpose `BRAND` cho UPL-01 (migration `V4__upload_purpose_brand.sql`),
   chỉ Admin được upload (Member → `403 FORBIDDEN`), tối đa 1 file. Tạo/sửa thương hiệu kiểm tra logo do chính
   Admin upload với purpose `BRAND` → nếu không `400 INVALID_IMAGE_URL`; giữ nguyên logo cũ khi sửa thì không kiểm tra lại.
7. **`unreadCount` ở MSG-02** loại tin đã bị Admin gỡ (`removed_at IS NULL`), thống nhất với MSG-06 để badge tổng
   luôn bằng tổng số chưa đọc của từng hội thoại.
