# TechMarket Backend

Backend cho sàn mua bán đồ công nghệ cũ kết hợp mạng xã hội: đăng bán, bảng tin, theo dõi/bạn bè, bình luận,
đánh giá sao, chặn, báo cáo vi phạm (hậu kiểm), nhóm, nhắn tin 1-1 realtime, thông báo và trang quản trị.
Giai đoạn này **không** có chức năng AI (chỉ giữ điểm mở rộng: cột `suggested_price_*`, `priceSuggestionId`,
`PostChangedEvent` / `PostIndexingListener`).

## Công nghệ

| Hạng mục | Phiên bản / thư viện |
|---|---|
| Ngôn ngữ | Java 21 |
| Framework | Spring Boot **3.5.16** (Web MVC, Security 6, Data JPA / Hibernate 6, WebSocket + STOMP, Validation, Mail, Actuator) |
| CSDL | PostgreSQL 16, Flyway (`V1__init_schema`, `V2__seed`, `V3__perf_indexes`, `V4__upload_purpose_brand`) |
| Khác | jjwt 0.12, Bucket4j, Caffeine, Thumbnailator + TwelveMonkeys webp, springdoc-openapi, Micrometer Prometheus |
| Test | JUnit 5, Spring Boot Test, Testcontainers PostgreSQL, MockMvc, STOMP client thật |

## Chạy môi trường dev

Yêu cầu: JDK 21+, Docker.

```bash
docker compose up -d postgres mailpit          # PostgreSQL :5432, Mailpit SMTP :1025 / web :8025
./mvnw spring-boot:run -Dspring-boot.run.profiles=dev
```

- API: `http://localhost:8080/api/v1`
- Swagger UI (profile dev): `http://localhost:8080/swagger-ui.html`
- Email OTP xem tại Mailpit: `http://localhost:8025`
- Actuator (cổng quản trị riêng, không public): `http://localhost:8081/actuator/health`, `/actuator/prometheus`
- WebSocket STOMP: `ws://localhost:8080/ws` (header CONNECT `Authorization: Bearer <accessToken>`)

Chạy toàn bộ bằng Docker (build image multi-stage, chạy bằng user không phải root):

```bash
docker compose up -d --build                    # postgres + mailpit + app
docker compose --profile monitoring up -d       # thêm Prometheus :9090 (scrape app:8081 mỗi 15 giây)
```

## Biến môi trường

| Biến | Mặc định (dev) | Ý nghĩa |
|---|---|---|
| `SPRING_PROFILES_ACTIVE` | — | `dev` (Swagger bật, cookie không Secure), `prod` (Swagger tắt, log JSON), `perf` (sinh dữ liệu hiệu năng) |
| `DB_URL`, `DB_USERNAME`, `DB_PASSWORD` | `jdbc:postgresql://localhost:5432/techmarket`, `techmarket`, `techmarket` | Kết nối DB |
| `JWT_SECRET` | chuỗi dev | Khóa HS256, **≥ 32 byte** — bắt buộc đổi ở prod |
| `OTP_SECRET` | chuỗi dev | Khóa HMAC-SHA256 để hash OTP — bắt buộc đổi ở prod |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME` | `admin@techmarket.local`, `Admin@12345` | Tài khoản Admin tạo lúc khởi động nếu chưa có |
| `MAIL_HOST`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_SMTP_AUTH`, `MAIL_STARTTLS`, `MAIL_FROM` | Mailpit | SMTP |
| `UPLOAD_DIR`, `UPLOAD_BASE_URL` | `./uploads`, `http://localhost:8080/files` | Lưu ảnh local và URL công khai |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`, `CLOUDINARY_FOLDER` | trống, trống, trống, `techswap` | Có đủ ba giá trị đầu thì ảnh mới lưu lên Cloudinary; để trống thì lưu local |
| `CORS_ORIGINS` | `http://localhost:3000` | Whitelist CORS (kể cả `/ws`) |
| `COOKIE_SECURE` | `true` (dev profile: `false`) | Cờ Secure của cookie `refresh_token` |
| `RATE_LIMIT_ENABLED`, `TRUSTED_PROXY` | `true`, `false` | Bật rate limit; tin `X-Forwarded-For` khi chạy sau proxy |
| `SERVER_PORT`, `MANAGEMENT_PORT` | `8080`, `8081` | Cổng API / cổng quản trị |
| `JOBS_ENABLED` | `true` | Bật các job định kỳ (mục 11) |

Giới hạn tần suất theo user chỉnh qua `app.rate-limit.per-user.*` trong `application.yml` (vd `post-create: 20/1h`).

## Lưu ảnh trên Cloudinary

1. Khai báo ba biến `CLOUDINARY_*` trong `backend/.env` (file này không đưa lên git) rồi chạy `docker compose up -d --build`.
   Ảnh mới sẽ lên Cloudinary. Ảnh cũ vẫn được phục vụ từ đĩa qua `/files/**`.
2. Muốn chuyển cả ảnh cũ: sao lưu CSDL, chạy app một lần với profile `cloudinary-import`, rồi lập lại chỉ mục AI
   (`POST /api/v1/admin/ai/reindex`) vì vector ảnh gắn với URL. Bị ngắt giữa chừng thì chạy lại sẽ làm tiếp;
   file trên đĩa được giữ nguyên.

   ```bash
   SPRING_PROFILES_ACTIVE=dev,cloudinary-import docker compose up -d app
   ```

Bỏ ba biến thì ảnh mới lại lưu local; ảnh đã có URL Cloudinary vẫn hiển thị nhưng cần Internet.

## Tài khoản Admin seed

Không có API tạo Admin. Lúc khởi động `AdminSeeder` tạo tài khoản `role = ADMIN`, `status = ACTIVE` từ
`ADMIN_EMAIL` / `ADMIN_PASSWORD` nếu email đó chưa tồn tại. Danh mục, thương hiệu, model mẫu nằm ở `V2__seed.sql`.

## Test

```bash
./mvnw verify          # cần Docker đang chạy (Testcontainers kéo postgres:16-alpine)
./mvnw spotless:apply  # sửa khoảng trắng cuối dòng / newline cuối file nếu spotless:check báo lỗi
```

`verify` chạy lần lượt:

| Bước | Công cụ | Ghi chú |
|---|---|---|
| validate | Checkstyle (`config/checkstyle/checkstyle.xml`) | import thừa, thiếu `{}`, đặt tên, dòng > 140 ký tự… |
| test | JUnit 5 | test tích hợp + unit test + ArchUnit (`ArchitectureTest`) |
| verify | JaCoCo | báo cáo `target/site/jacoco/index.html`; dưới 85% dòng → build lỗi |
| verify | Spotless | chỉ khoảng trắng cuối dòng và newline cuối file |

Test tích hợp chạy trên PostgreSQL thật, đặt tên theo mã API (`AUTH04_login_whenWrongPassword5Times_returns429`, ...).
Mọi Spring context dùng chung **một** container (`SharedPostgres`). Thời gian được giả lập bằng `MutableClock`
(không `sleep` để test hết hạn OTP/token/khóa); email OTP đọc từ `CapturingMailSender`. `StompIntegrationTest`
chạy server thật trên cổng ngẫu nhiên. `ArchitectureTest` giữ quy ước: controller không gọi repository, repository
không gọi service, `common` không phụ thuộc controller/repository của module, thời gian chỉ lấy qua `TimeProvider`,
không field injection.

> Nếu IDE (VS Code Java) ghi file `.class` lỗi vào `target/` và test báo "Unresolved compilation problem",
> chạy `./mvnw clean verify`.

## Dữ liệu demo (kiểm thử thủ công qua giao diện)

```bash
SPRING_PROFILES_ACTIVE=dev,demo docker compose up -d --build app   # chạy một lần, bỏ qua nếu đã có dữ liệu demo
```

`DemoDataSeeder` tạo 30 tài khoản `<tên>.<họ>@demo.local` (vd `an.nguyen@demo.local`), mật khẩu **`Password1`**,
có ảnh đại diện / ảnh bìa; ~150 bài đăng có ảnh thật (đi qua pipeline xử lý ảnh), đủ trạng thái (đang bán, đã bán,
ẩn, bị gỡ, chỉ bạn bè, trong nhóm); 9 nhóm (2 riêng tư, có yêu cầu chờ duyệt, 1 người bị cấm); ~460 bình luận;
45 hội thoại mua bán (có tin chưa đọc) và đánh giá sao; 8 báo cáo đang chờ Admin; thông báo.
Tình huống đặc biệt: `yen.mac@demo.local` bị khóa; `huy.bui` chặn `bao.dinh`, `ngoc.trinh` chặn `lan.luu`.

## Dữ liệu hiệu năng

```bash
docker compose up -d postgres
./mvnw spring-boot:run -Dspring-boot.run.profiles=dev,perf   # chỉ sinh khi DB chưa có bài, ~70 giây
```

Sinh 10.000 user (mật khẩu `Password1`, `perf1@perf.local` … `perf10000@perf.local`), 100.000 bài, 200 nhóm,
~500.000 follow, ~10.000 cặp chặn, 300.000 bình luận, ~200.000 tin nhắn, 100.000 thông báo.
Kết quả EXPLAIN và p95: [docs/PERFORMANCE.md](docs/PERFORMANCE.md).

## Cấu trúc

```text
com.techmarket
├── common/        api (wrapper), exception (ErrorCode, handler), security (JWT, filters), ratelimit, metrics,
│                  config (Jackson +07:00, WebSocket, Async, OpenAPI), storage, mail, db, util, web, perf
├── auth/          AUTH-01..10, refresh token rotation, OTP, job phiên
├── user/          USER-01..04, hồ sơ, khóa/mở khóa, Admin seeder, UserStatusCache
├── upload/        UPL-01, xử lý ảnh (bỏ EXIF, thumbnail), kiểm tra URL sở hữu
├── catalog/       CAT-01..03
├── post/          POST-01..08, PostVisibilityService (quy tắc 5.4 — duy nhất), PostQueryService, ViewerContext
├── feed/          FEED-01
├── social/        follow, bạn bè, lưu bài, chặn
├── comment/       CMT-01..04
├── rating/        RATE-01..04, điều kiện đã trao đổi tin nhắn
├── report/        RPT-01..02
├── group/         GRP-01..18, GroupPermissionService
├── messaging/     MSG-01..06, STOMP (/app/chat.send, /app/chat.read), đẩy realtime sau commit
├── notification/  NTF-01..04, transactional outbox → tạo thông báo sau commit (chống trùng 1 giờ, thử lại)
└── admin/         ADM-01..07, 12, 13, khóa nhóm, nhật ký thao tác Admin, job dọn upload
```

Tài liệu bổ sung: [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md) (điểm phát sinh ngoài tài liệu thiết kế),
[docs/PERFORMANCE.md](docs/PERFORMANCE.md).

## Thả tim bài đăng

Chỉ áp dụng cho bài đăng (không cho bình luận), một loại `heart`, không tạo thông báo.

| API | Quyền | Trả về `data` |
|---|---|---|
| `PUT /api/v1/posts/{postId}/reactions` (body tùy chọn `{"type":"heart"}`) | đăng nhập | `{postId, isReacted, reactionCount}` |
| `DELETE /api/v1/posts/{postId}/reactions` | đăng nhập | `{postId, isReacted, reactionCount}` |
| `GET /api/v1/posts/{postId}/reactions?cursor=&limit=` | công khai | `{items: [{user, reactedAt}], nextCursor}` |

PUT/DELETE idempotent, giới hạn chung `post-reaction`. Bài không tồn tại hoặc không xem được (quy tắc 5.4) → `404 POST_NOT_FOUND`.
`posts.reaction_count` do trigger trên `post_reactions` duy trì (migration `V12__post_reactions.sql`). Bộ đếm gồm cả người đã bị khóa
hoặc có quan hệ chặn với viewer, còn danh sách thì bỏ họ. Mọi response bài đăng có `reactionCount`, `isReacted`.

## Thông báo: transactional outbox

Service nghiệp vụ chỉ phát `NotificationEvent`. `NotificationOutbox` ghi sự kiện vào bảng `notification_outbox`
**trong cùng transaction** (BEFORE_COMMIT) → nghiệp vụ rollback thì sự kiện mất theo, commit thì chắc chắn còn.

1. Sau commit, `NotificationOutboxProcessor` xử lý ngay (bất đồng bộ): khóa bản ghi `FOR UPDATE SKIP LOCKED`, tạo
   thông báo, đánh dấu `processed_at` — cùng một transaction; đẩy realtime chỉ sau khi transaction đó commit.
2. Lỗi → ghi `attempts` / `last_error`, hẹn thử lại theo backoff 30s, 1m, 2m… (tối đa 1h); quá 8 lần thì dừng và
   để lại bản ghi để người vận hành xem.
3. Job mỗi 10 giây quét bản ghi đến hạn (kể cả bản ghi mà đường nhanh bỏ sót do tiến trình chết sau commit).
   Bản ghi đã xử lý được xóa sau 7 ngày.

```sql
-- sự kiện bỏ cuộc / đang chờ thử lại
SELECT id, attempts, last_error, next_attempt_at, payload FROM notification_outbox WHERE processed_at IS NULL;
```

## Hạn chế

- **Một instance**: WebSocket dùng simple broker in-memory; rate limit (Bucket4j) và cache (Caffeine) cũng nằm trong
  bộ nhớ. Chạy nhiều instance cần broker relay (RabbitMQ/ActiveMQ STOMP), một `BucketStore` dùng chung (Bucket4j
  ProxyManager trên Redis/PostgreSQL — chỉ cần thêm implementation, `RateLimitService` không đổi) và cơ chế evict
  cache chung — ngoài phạm vi giai đoạn này.
- **Lưu ảnh local** qua `LocalStorageService`; S3/MinIO chỉ cần thêm một implementation của `StorageService`.
- **Lượt xem bài** tăng mỗi lần gọi POST-04 (trừ chủ bài), chưa chống trùng (Q12).
- **Phiên WebSocket** bị đóng khi access token hết hạn (quét mỗi 30 giây và kiểm tra ở mỗi frame SEND/SUBSCRIBE);
  client phải refresh token rồi kết nối lại.
- **Không có chức năng AI** (gợi ý giá, OCR, chatbot RAG, knowledge base) — `chatbotQueries`, `priceSuggestions`
  trong ADM-12 luôn bằng 0.
- **Đếm `totalItems`** của tìm kiếm tăng tuyến tính theo số bài khớp (~31 ms với 25.000 bài); khi dữ liệu lớn hơn
  nhiều nên giới hạn hoặc ước lượng số đếm (xem docs/PERFORMANCE.md).
