# TechMarket

Sàn mua bán đồ công nghệ cũ kết hợp mạng xã hội: mỗi bài đăng là một sản phẩm, có bảng tin, nhóm, bạn bè,
nhắn tin realtime, thông báo và trang quản trị.

| Thư mục | Nội dung |
|---|---|
| [backend/](backend/) | Java 21, Spring Boot 3.5, PostgreSQL 16, Flyway, JWT, STOMP WebSocket — xem [backend/README.md](backend/README.md) |
| [frontend/](frontend/) | React 18 + Vite, giao diện "Mint Trust" (nền sáng) kiểu mạng xã hội — xem [frontend/README.md](frontend/README.md) |
| [ai-service/](ai-service/) | FastAPI: tìm kiếm có kiểm ràng buộc, trợ lý hội thoại, gợi ý bài đăng, gợi ý giá |
| [scripts/](scripts/) | Tạo bài đăng minh họa |

## Chạy nhanh

```bash
# cả hệ thống bằng Docker: giao diện, backend, dịch vụ AI, PostgreSQL, Mailpit
cd backend && docker compose up -d --build
```

Mở http://localhost:3000 (backend cần thêm vài chục giây để khởi động). Quản trị: `admin@techmarket.local` /
`Admin@12345`.

Dữ liệu demo (30 tài khoản `*@demo.local`, mật khẩu `Password1`) — chi tiết trong
[backend/README.md](backend/README.md):

```bash
SPRING_PROFILES_ACTIVE=dev,demo docker compose up -d --build
```

Khi sửa giao diện, chạy Vite để thấy thay đổi ngay (proxy `/api`, `/files`, `/ws` → 8080). Vite cũng dùng cổng 3000
nên tắt container giao diện trước:

```bash
cd backend && docker compose stop web
cd ../frontend && npm install && npm run dev
```
