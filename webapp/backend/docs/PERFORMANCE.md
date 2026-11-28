# Hiệu năng truy vấn (mục 12.2)

Đo ngày 2026-11-02 trên máy dev (Windows 11, Docker Desktop, PostgreSQL 16-alpine), dữ liệu sinh bởi
`PerfDataSeeder` (profile `perf`), cache DB đã warm (mỗi truy vấn chạy 2 lần, lấy lần 2).

## Dữ liệu

| Bảng | Số dòng | Ghi chú |
|---|---:|---|
| users | 10.001 | 10.000 user perf + 1 Admin |
| posts | 100.000 | 79,4% AVAILABLE, 9,9% FRIENDS, 14,6% trong nhóm |
| groups | 200 | 30% riêng tư |
| follows | 498.622 | trung bình ~50 người theo dõi / user |
| user_blocks | 9.998 | ~2% số cặp quan hệ theo dõi |
| comments | 300.000 | |
| conversations / messages | 9.959 / 199.180 | |
| notifications | 100.000 | |

Viewer member dùng để đo: `perf1@perf.local`, theo dõi 50 người, là thành viên của 5 nhóm.

## Kết quả EXPLAIN (ANALYZE, BUFFERS)

SQL nằm ở [`docs/perf/explain.sql`](perf/explain.sql) (sao lại đúng câu lệnh do `PostQueryService`,
`CommentService`, `MessagingService`, `NotificationService` sinh ra, gồm predicate quyền xem 5.4 với tham số mảng).
Kết quả đầy đủ: [`docs/perf/explain-output.txt`](perf/explain-output.txt).

| # | Truy vấn | Thời gian | Index chính | Seq Scan trên posts/follows/messages/notifications |
|---|---|---:|---|---|
| Q1 | FEED-01 khách | 0,7 ms | `idx_posts_status_created` (dừng sớm nhờ LIMIT 21) | Không |
| Q2 | FEED-01 member (50 follow, 5 nhóm) | 0,4 ms | `idx_posts_status_created`, `follows_pkey`, `idx_follows_following` | Không |
| Q3 | POST-08 có `q` + lọc giá (trang) | 9,2 ms | `idx_posts_search` (GIN) ∩ `idx_posts_available_price` | Không |
| Q3b | POST-08 có `q` + lọc giá (count) | 8,4 ms | như Q3 | Không |
| Q4 | POST-08 không `q`, danh mục, `sort=price_asc` | 0,3 ms | `idx_posts_available_price` (V3) | Không |
| Q4b | POST-08 không `q`, danh mục (count) | 30,9 ms | `idx_posts_cat_brand_price` (bitmap) | Không |
| Q5 | USER-04 bài của người bán nhiều bài nhất | 0,2 ms | `idx_posts_author_status` | Không |
| Q6 | SOC-07 bài đã lưu (100 bài) | 0,6 ms | `posts_pkey`, `saved_posts_pkey` | Không |
| Q7 | CMT-01 bài nhiều bình luận nhất | 0,2 ms | `idx_comments_post` (cả bình luận lẫn đếm trả lời) | Không |
| Q8 | MSG-02 danh sách hội thoại | 0,1 ms | `idx_conversations_user1/2`, `idx_messages_conv`, `idx_messages_unread` | Không |
| Q9 | NTF-01 thông báo | 0,1 ms | `idx_notifications_recipient` | Không |

Tất cả < 50 ms. `Seq Scan` còn lại chỉ trên bảng nhỏ (`users` 10k dòng để hash join trong count, `groups` 200 dòng,
`categories`, `saved_posts` của 1 user) — planner chọn đúng vì rẻ hơn index.

## Thay đổi sau lần đo đầu

| Vấn đề (lần đo 1) | Nguyên nhân | Sửa |
|---|---|---|
| Q7 CMT-01: 181 ms, `Seq Scan on comments` ×12 | Subquery `replyCount` chỉ lọc `parent_id = c.id`, không dùng được `idx_comments_post (post_id, parent_id, created_at)` | Thêm `r.post_id = c.post_id` vào subquery (cùng bài nên không đổi kết quả) → 0,2 ms |
| Q4 tìm theo giá: 68–85 ms, sort 24k dòng | Không có index theo thứ tự giá cho bài AVAILABLE, phải lọc cả danh mục rồi sort | Migration `V3__perf_indexes.sql`: `idx_posts_available_price (price, id) WHERE deleted_at IS NULL AND status = 'AVAILABLE'`; `price_asc` sắp `price ASC, id ASC` để khớp thứ tự index → 0,3 ms |
| Q4b count: 68 ms | JIT của PostgreSQL bật do cost ước lượng > `jit_above_cost`; riêng biên dịch JIT tốn ~25 ms | Tắt JIT cho kết nối của ứng dụng (`spring.datasource.hikari.connection-init-sql: SET jit = off`) và cho Postgres trong `docker-compose.yml` (`-c jit=off`) → 31 ms |

## p95 API — 20 request đồng thời

Script: [`docs/perf/load-test.sh`](perf/load-test.sh) — 200 request mỗi API, `xargs -P 20` curl, app chạy profile
`dev,perf` (rate limit tắt), người xem là `perf1`.

| API | p50 ms | p95 ms | max ms | Lỗi |
|---|---:|---:|---:|---:|
| FEED-01 khách | 9 | 14 | 42 | 0 |
| FEED-01 member | 11 | 17 | 54 | 0 |
| POST-08 `q` + giá | 28 | 39 | 55 | 0 |
| POST-08 danh mục, sort giá | 45 | 59 | 85 | 0 |
| POST-04 chi tiết bài | 11 | 19 | 43 | 0 |
| USER-04 bài người bán | 11 | 19 | 30 | 0 |
| SOC-07 bài đã lưu | 9 | 15 | 30 | 0 |
| CMT-01 bình luận | 9 | 16 | 31 | 0 |
| MSG-02 hội thoại | 5 | 7 | 29 | 0 |
| NTF-01 thông báo | 5 | 7 | 27 | 0 |

Tất cả p95 < 300 ms. Thời gian đo tính cả mạng localhost, Spring Security, JWT, kiểm tra trạng thái user,
`ViewerContext` (2 truy vấn) và bước nạp `PostSummary`.

## Nhận xét

- Mỗi request danh sách bài dùng tối đa 5 truy vấn: `blockedIds`, `memberGroupIds` (tạo `ViewerContext`),
  lấy id trang, đếm (chỉ danh sách offset), nạp `PostSummary` bằng một truy vấn `= ANY(:ids)` (thumbnail, author,
  group, `isSaved` lấy bằng subquery/JOIN trong cùng câu) — không N+1.
- Bảng tin dùng keyset `(created_at, id) < (:ts, :id)` nên chi phí không tăng theo độ sâu trang.
- Truy vấn đắt nhất là **count** của tìm kiếm khi điều kiện khớp nhiều bài (Q4b, ~31 ms với 25k bài khớp).
  Khi dữ liệu tăng 10×, nên cân nhắc giới hạn đếm (vd `count` trên `LIMIT 10001`) hoặc trả `totalItems` ước lượng.

## Tái hiện

```bash
docker compose up -d postgres
SPRING_PROFILES_ACTIVE=dev,perf ./mvnw spring-boot:run      # sinh dữ liệu (~70 giây), chỉ khi DB chưa có bài
docker compose exec -T postgres psql -U techmarket -d techmarket -f - < docs/perf/explain.sql
bash docs/perf/load-test.sh
```
