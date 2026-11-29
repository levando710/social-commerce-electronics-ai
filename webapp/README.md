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
# backend + dịch vụ AI + PostgreSQL + Mailpit (Docker)
cd backend && docker compose up -d --build

# frontend (http://localhost:3000, proxy /api, /files, /ws → 8080)
cd frontend && npm install && npm run dev
```

Dữ liệu demo: chạy backend với profile `demo` (30 tài khoản `*@demo.local`, mật khẩu `Password1`) — chi tiết trong
[backend/README.md](backend/README.md).
