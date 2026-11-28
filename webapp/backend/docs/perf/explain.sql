-- Truy vấn chính (mục 12.2), sao lại đúng SQL mà PostQueryService / service khác sinh ra.
-- Chạy: docker compose exec -T postgres psql -U techmarket -d techmarket -v viewer=<id> -f - < docs/perf/explain.sql
-- Viewer member: perf1@perf.local (theo dõi ~50 người, ở 5 nhóm).

\set ON_ERROR_STOP on
SELECT id AS viewer FROM users WHERE email = 'perf1@perf.local' \gset
SELECT COALESCE(array_agg(x)::text, '{}') AS blocked FROM (
  SELECT blocked_id AS x FROM user_blocks WHERE blocker_id = :viewer
  UNION SELECT blocker_id FROM user_blocks WHERE blocked_id = :viewer) b \gset
SELECT COALESCE(array_agg(group_id)::text, '{}') AS groups FROM group_members WHERE user_id = :viewer \gset
SELECT author_id AS author FROM posts GROUP BY author_id ORDER BY count(*) DESC LIMIT 1 \gset
SELECT post_id AS hot_post FROM comments GROUP BY post_id ORDER BY count(*) DESC LIMIT 1 \gset
INSERT INTO saved_posts (user_id, post_id)
  SELECT :viewer, id FROM posts WHERE status = 'AVAILABLE' AND visibility = 'PUBLIC' AND group_id IS NULL
  ORDER BY id LIMIT 100 ON CONFLICT DO NOTHING;

\echo '===== Q1 FEED-01 khách ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT p.id, p.created_at FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = -1 OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL('{}'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY('{}'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = -1 AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = -1)))))
  AND p.status = 'AVAILABLE'
ORDER BY p.created_at DESC, p.id DESC LIMIT 21;

\echo '===== Q2 FEED-01 member (50 follow, 5 nhóm) ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT p.id, p.created_at FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
  AND p.status = 'AVAILABLE'
  AND (p.author_id IN (SELECT following_id FROM follows WHERE follower_id = :viewer)
       OR p.group_id = ANY(:'groups'::bigint[]) OR p.visibility = 'PUBLIC' OR p.author_id = :viewer)
ORDER BY p.created_at DESC, p.id DESC LIMIT 21;

\echo '===== Q3 POST-08 có q + lọc giá (trang) ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT p.id FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
  AND p.status = 'AVAILABLE'
  AND p.search_vector @@ plainto_tsquery('simple', unaccent_immutable('macbook air'))
  AND p.price >= 5000000 AND p.price <= 20000000
ORDER BY p.created_at DESC, p.id DESC LIMIT 20 OFFSET 0;

\echo '===== Q3b POST-08 count tương ứng ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
  AND p.status = 'AVAILABLE'
  AND p.search_vector @@ plainto_tsquery('simple', unaccent_immutable('macbook air'))
  AND p.price >= 5000000 AND p.price <= 20000000;

\echo '===== Q4 POST-08 không q, sắp theo giá tăng, lọc danh mục ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT p.id FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
  AND p.status = 'AVAILABLE'
  AND p.category_id IN (SELECT id FROM categories WHERE id = 2 OR parent_id = 2)
ORDER BY p.price ASC, p.id ASC LIMIT 20 OFFSET 0;

\echo '===== Q5 USER-04 bài của một người bán ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT p.id FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
  AND p.author_id = :author AND p.status IN ('AVAILABLE','SOLD')
ORDER BY p.created_at DESC, p.id DESC LIMIT 20 OFFSET 0;

\echo '===== Q6 SOC-07 bài đã lưu ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT p.id FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
JOIN saved_posts s ON s.post_id = p.id AND s.user_id = :viewer
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
ORDER BY s.created_at DESC, p.id DESC LIMIT 20 OFFSET 0;

\echo '===== Q7 CMT-01 bình luận gốc của bài nhiều bình luận nhất ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.*, u.id, u.full_name, u.avatar_url, u.rating_avg,
  (SELECT count(*) FROM comments r JOIN users ru ON ru.id = r.user_id
   WHERE r.post_id = c.post_id AND r.parent_id = c.id AND r.deleted_at IS NULL AND ru.deleted_at IS NULL AND ru.status = 'ACTIVE'
     AND r.user_id <> ALL(:'blocked'::bigint[])) AS reply_count
FROM comments c JOIN users u ON u.id = c.user_id
WHERE c.post_id = :hot_post AND c.parent_id IS NULL AND c.deleted_at IS NULL AND u.deleted_at IS NULL
  AND u.status = 'ACTIVE' AND c.user_id <> ALL(:'blocked'::bigint[])
ORDER BY c.created_at ASC, c.id ASC LIMIT 20 OFFSET 0;

\echo '===== Q8 MSG-02 danh sách hội thoại ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.id, o.id, o.full_name, o.avatar_url, o.rating_avg,
  lm.content, lm.type, lm.sender_id, lm.removed_at, lm.created_at, lm.id,
  (SELECT count(*) FROM messages um WHERE um.conversation_id = c.id AND um.sender_id <> :viewer
     AND um.read_at IS NULL) AS unread
FROM conversations c
JOIN users o ON o.id = CASE WHEN c.user1_id = :viewer THEN c.user2_id ELSE c.user1_id END
LEFT JOIN LATERAL (SELECT * FROM messages m WHERE m.conversation_id = c.id ORDER BY m.id DESC LIMIT 1) lm ON TRUE
WHERE c.user1_id = :viewer OR c.user2_id = :viewer
ORDER BY c.last_message_at DESC NULLS LAST, c.id DESC LIMIT 20 OFFSET 0;

\echo '===== Q9 NTF-01 thông báo ====='
SELECT recipient_id AS ntf_user FROM notifications GROUP BY recipient_id ORDER BY count(*) DESC LIMIT 1 \gset
EXPLAIN (ANALYZE, BUFFERS)
SELECT n.*, a.id, a.full_name, a.avatar_url, a.rating_avg
FROM notifications n LEFT JOIN users a ON a.id = n.actor_id
WHERE n.recipient_id = :ntf_user AND (n.actor_id IS NULL OR (a.deleted_at IS NULL AND a.status <> 'LOCKED'
   AND n.actor_id <> ALL('{}'::bigint[])))
ORDER BY n.created_at DESC, n.id DESC LIMIT 21;

\echo '===== Q4b POST-08 count cho tìm kiếm theo danh mục (totalItems) ====='
EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
WHERE p.deleted_at IS NULL AND (p.author_id = :viewer OR (
   p.status IN ('AVAILABLE','SOLD') AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
   AND p.author_id <> ALL(:'blocked'::bigint[])
   AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE' AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:'groups'::bigint[]))))
   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :viewer AND f1.following_id = p.author_id)
            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :viewer)))))
  AND p.status = 'AVAILABLE'
  AND p.category_id IN (SELECT id FROM categories WHERE id = 2 OR parent_id = 2);
