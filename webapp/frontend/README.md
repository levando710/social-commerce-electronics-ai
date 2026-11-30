# TechMarket Frontend

Giao diện web (React 18 + Vite, JavaScript/JSX, CSS thuần) cho backend `D:\techmarket-backend`. Theo bộ thiết kế
"Mint Trust" (chỉ nền sáng, font Be Vietnam Pro, bộ icon SVG riêng). Mỗi bài viết là một sản phẩm đang bán:
hiển thị dạng post trong bảng tin và nhóm, dạng thẻ lưới ở trang Chợ (`/search`).

Tài liệu thiết kế: [DESIGN_INVENTORY](../docs/DESIGN_INVENTORY.md) (token, component, chỗ khác thiết kế) và
[UI_PLAN](../docs/UI_PLAN.md).

## Chạy

Yêu cầu: Node 18+, backend đang chạy ở `http://localhost:8080`.

```bash
# 1. Backend (ở D:\techmarket-backend)
docker compose up -d                 # postgres + mailpit + app (hoặc ./mvnw spring-boot:run -Dspring-boot.run.profiles=dev)

# 2. Frontend
cd D:\techmarket-frontend
npm install
npm run dev                          # http://localhost:3000
```

Dev server chạy ở cổng **3000** (khớp `CORS_ORIGINS` mặc định của BE) và proxy `/api`, `/files`, `/ws` sang
`localhost:8080`, nên FE và BE cùng origin: cookie `refresh_token` (Path `/api/v1/auth`, SameSite=Strict) và
WebSocket STOMP hoạt động không cần cấu hình thêm. Đổi địa chỉ BE: `BACKEND_URL=http://host:port npm run dev`.

## Tài khoản để thử

| Tài khoản | Mật khẩu | Ghi chú |
|---|---|---|
| `admin@techmarket.local` | `Admin@12345` | Admin seed — có trang Quản trị |
| `an.nguyen@demo.local`, `binh.tran@demo.local`, … (30 tài khoản `<tên>.<họ>@demo.local`) | `Password1` | Dữ liệu demo có ảnh thật, nhóm, bình luận, tin nhắn, đánh giá — xem README backend mục "Dữ liệu demo" |
| `perf1@perf.local` … `perf10000@perf.local` | `Password1` | Chỉ có nếu đã chạy profile `perf` (ảnh của dữ liệu perf là URL giả nên không hiển thị) |
| Tự đăng ký | — | Mã OTP xem tại Mailpit: http://localhost:8025 |

## Chức năng → API

| Màn hình | API backend |
|---|---|
| Đăng ký / xác thực OTP / đăng nhập / quên & đặt lại mật khẩu | AUTH-01..08 |
| Bảng tin (3 cột: menu, bảng tin, bạn bè & gợi ý nhóm) + ô "bạn muốn bán gì?" | FEED-01, SOC-04, GRP-05 |
| Thả tim bài đăng (thẻ bài, bài được chia sẻ, chi tiết bài) | `PUT`/`DELETE /posts/{id}/reactions` |
| Bài viết: lưu, bình luận / trả lời / sửa / xóa trong lớp phủ chi tiết bài, nhắn người bán, báo cáo | SOC-05/06, CMT-01..04, MSG-01, RPT-01 |
| Chi tiết bài: ảnh, thông số, đổi trạng thái / quyền xem, sửa, xóa (chủ bài / Admin) | POST-02..06 |
| Tạo / sửa bài (đăng trên trang cá nhân hoặc vào nhóm) | POST-01/02, UPL-01, CAT-01..03 |
| Chợ: tìm & lọc bài đăng (từ khóa không dấu, danh mục, thương hiệu, giá, tình trạng, khu vực, sắp xếp) | POST-08 |
| Trang cá nhân: ảnh bìa, theo dõi, nhắn tin, đánh giá sao, chặn, báo cáo; tab bài viết / đánh giá / người theo dõi | USER-03/04, SOC-01..03, RATE-01..04, BLK-01 |
| Cài đặt & quản lý: hồ sơ, ảnh, bài của tôi, đã lưu, bạn bè, đã chặn, báo cáo của tôi, đổi mật khẩu, đăng xuất mọi thiết bị | USER-01/02, POST-07, SOC-07, BLK-02/03, RPT-02, AUTH-06/09 |
| Tin nhắn kiểu Messenger: realtime, gửi ảnh, đã xem, tin bị gỡ, báo cáo tin | MSG-01..06, WS-01 |
| Nhóm: khám phá, tạo, tham gia, thảo luận (gỡ bài), thành viên, duyệt yêu cầu, phân quyền, cấm, cài đặt, chuyển chủ, giải tán | GRP-01..18 |
| Thông báo realtime, lọc chưa đọc, đánh dấu đã đọc | NTF-01..04 |
| Quản trị: thống kê, đồng bộ vector bài đăng, báo cáo vi phạm (±5 tin ngữ cảnh), người dùng (khóa/mở), khóa nhóm, danh mục/thương hiệu/model (thêm, sửa, ẩn, xóa), nhật ký | ADM-01..07, 12, 13, `POST /admin/ai/reindex` |

## Cấu trúc

```text
src/
├── api/client.js            fetch wrapper: Bearer token, tự refresh khi 401 TOKEN_EXPIRED, ApiError {code, message}
├── context/                 AuthContext, RealtimeContext (STOMP /ws, badge tin nhắn & thông báo), ToastContext
├── components/ui/           component cơ sở (nút, ô nhập, modal, bảng, icon…), mỗi cái kèm file .css
├── components/layout/       AppHeader, SideNav, bố cục trang, khung đăng nhập và khung quản trị
├── components/…             post, social, profile, group, admin, market, ai — component theo luồng
├── components/*.jsx         FeedPost, Comments, ReportDialog, common (tải dữ liệu, phân trang, cuộn vô hạn…)
├── pages/                   Feed, Search, AiAssistant, PostDetail, PostForm, Profile, Me, Messages, Groups, Notifications, Admin, Auth, NotFound
├── styles/                  tokens.css (nơi duy nhất có mã màu, cỡ chữ, bán kính, bóng), base.css, shared.css
├── assets/icons/            icon SVG của thiết kế, dùng qua <Icon name="…" />
├── brand.js, features.js    tên thương hiệu; cờ ẩn các màn hình chưa có backend
└── utils.js                 định dạng tiền / thời gian, nhãn enum, câu chữ thông báo (ghép từ type + data)
```

Lỗi từ backend hiển thị dạng toast gồm mã lỗi (vd `RATING_NOT_ALLOWED`) và thông báo tiếng Việt, tiện kiểm thử.
