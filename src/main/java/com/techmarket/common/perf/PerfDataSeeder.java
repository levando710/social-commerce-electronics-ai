package com.techmarket.common.perf;

import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Sinh dữ liệu hiệu năng (mục 12.2) — chỉ chạy với profile "perf" và khi DB chưa có bài đăng.
 * Dùng INSERT ... SELECT generate_series (set-based), không save() từng dòng.
 * Mọi user perf có mật khẩu "Password1"; user đầu tiên (perf1@perf.local) theo dõi ~50 người và ở 5 nhóm.
 */
@Slf4j
@Component
@Profile("perf")
@Order(100)
public class PerfDataSeeder implements ApplicationRunner {

    private static final int USERS = 10_000;
    private static final int POSTS = 100_000;
    private static final int GROUPS = 200;
    private static final int FOLLOWS_PER_USER = 50;
    private static final int BLOCKS = 10_000;
    private static final int COMMENTS = 300_000;
    private static final int CONVERSATIONS = 20_000;
    /** ~10.000 cặp hội thoại duy nhất × 20 tin ≈ 200.000 tin nhắn. */
    private static final int MESSAGES_PER_CONVERSATION = 20;
    private static final int NOTIFICATIONS = 100_000;

    private final JdbcTemplate jdbc;
    private final TransactionTemplate tx;
    private final PasswordEncoder passwordEncoder;

    public PerfDataSeeder(JdbcTemplate jdbc, TransactionTemplate tx, PasswordEncoder passwordEncoder) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    public void run(ApplicationArguments args) {
        Integer posts = jdbc.queryForObject("SELECT count(*) FROM posts", Integer.class);
        if (posts != null && posts > 0) {
            log.info("PerfDataSeeder: DB đã có dữ liệu, bỏ qua");
            return;
        }
        long start = System.currentTimeMillis();
        String hash = passwordEncoder.encode("Password1");
        tx.executeWithoutResult(s -> seed(hash));
        jdbc.execute("ANALYZE");
        log.info("PerfDataSeeder: hoàn tất sau {} giây", (System.currentTimeMillis() - start) / 1000);
    }

    private void seed(String hash) {
        jdbc.update("""
                INSERT INTO users (email, password_hash, full_name, location, status, created_at, updated_at)
                SELECT 'perf' || g || '@perf.local', ?, 'Người dùng ' || g,
                       (ARRAY['Hà Nội','TP Hồ Chí Minh','Đà Nẵng','Cần Thơ','Hải Phòng'])[1 + g % 5], 'ACTIVE',
                       now() - (random() * 365) * interval '1 day', now()
                FROM generate_series(1, ?) g""", hash, USERS);
        long u0 = jdbc.queryForObject("SELECT min(id) FROM users WHERE email LIKE 'perf%@perf.local'", Long.class);
        log.info("PerfDataSeeder: {} users (id từ {})", USERS, u0);

        jdbc.update("""
                INSERT INTO groups (name, description, privacy, auto_approve, owner_id, member_count, created_at)
                SELECT 'Nhóm đồ cũ ' || g, 'Nhóm số ' || g, CASE WHEN g % 10 < 3 THEN 'PRIVATE' ELSE 'PUBLIC' END,
                       g % 10 >= 3, ? + (g * 37) % ?, 1, now() - (random() * 365) * interval '1 day'
                FROM generate_series(1, ?) g""", u0, USERS, GROUPS);
        long g0 = jdbc.queryForObject("SELECT min(id) FROM groups WHERE name LIKE 'Nhóm đồ cũ %'", Long.class);
        jdbc.update("INSERT INTO group_members (group_id, user_id, role) SELECT id, owner_id, 'OWNER' FROM groups"
                + " WHERE id >= ?", g0);
        jdbc.update("""
                INSERT INTO group_members (group_id, user_id, role)
                SELECT ? + (random() * (? - 1))::int, ? + (random() * (? - 1))::int, 'MEMBER'
                FROM generate_series(1, ?) ON CONFLICT DO NOTHING""", g0, GROUPS, u0, USERS, USERS * 3);
        jdbc.update("""
                INSERT INTO group_members (group_id, user_id, role)
                SELECT ? + g, ?, 'MEMBER' FROM generate_series(0, 4) g ON CONFLICT DO NOTHING""", g0 + 10, u0);

        // follows: mỗi user theo dõi ~50 người
        jdbc.update("""
                INSERT INTO follows (follower_id, following_id)
                SELECT a, b FROM (SELECT u AS a, ? + (random() * (? - 1))::int AS b
                                  FROM generate_series(?, ?) u, generate_series(1, ?) k) x
                WHERE a <> b ON CONFLICT DO NOTHING""", u0, USERS, u0, u0 + USERS - 1, FOLLOWS_PER_USER);
        // chặn: ~2% số cặp quan hệ (10.000 cặp)
        jdbc.update("""
                INSERT INTO user_blocks (blocker_id, blocked_id)
                SELECT a, b FROM (SELECT ? + (random() * (? - 1))::int AS a, ? + (random() * (? - 1))::int AS b
                                  FROM generate_series(1, ?)) x
                WHERE a <> b ON CONFLICT DO NOTHING""", u0, USERS, u0, USERS, BLOCKS);
        jdbc.update("""
                DELETE FROM follows f USING user_blocks b
                WHERE (f.follower_id = b.blocker_id AND f.following_id = b.blocked_id)
                   OR (f.follower_id = b.blocked_id AND f.following_id = b.blocker_id)""");

        // posts: 80% AVAILABLE, 10% FRIENDS, 15% trong nhóm
        jdbc.update("""
                INSERT INTO posts (author_id, group_id, category_id, brand_id, model_id, title, description, price,
                                   condition, location, visibility, status, specs, created_at, updated_at)
                SELECT ? + (random() * (? - 1))::int,
                       CASE WHEN r.k < 15 THEN ? + (random() * (? - 1))::int END,
                       m.category_id, m.brand_id, m.id,
                       m.name || ' ' || (ARRAY['đẹp','zin','99%','fullbox','giá tốt','pin tốt'])[1 + g % 6] || ' #' || g,
                       'Mô tả sản phẩm ' || m.name || ' bảo hành còn ' || (g % 12) || ' tháng',
                       (500000 + (random() * 40000000)::bigint),
                       (ARRAY['NEW','LIKE_NEW','GOOD','FAIR','POOR'])[1 + g % 5],
                       (ARRAY['Hà Nội','TP Hồ Chí Minh','Đà Nẵng','Cần Thơ','Hải Phòng'])[1 + g % 5],
                       CASE WHEN r.k >= 15 AND r.k < 25 THEN 'FRIENDS' ELSE 'PUBLIC' END,
                       CASE WHEN r.s < 80 THEN 'AVAILABLE' WHEN r.s < 92 THEN 'SOLD' ELSE 'HIDDEN' END,
                       jsonb_build_object('ramGb', 4 + g % 12, 'storageGb', 64 * (1 + g % 4)),
                       r.ts, r.ts
                FROM generate_series(1, ?) g
                CROSS JOIN LATERAL (SELECT (random() * 100)::int AS k, (random() * 100)::int AS s,
                                           now() - (random() * 365) * interval '1 day' AS ts, g AS gg) r
                JOIN LATERAL (SELECT * FROM product_models ORDER BY id OFFSET (r.gg % 14) LIMIT 1) m ON TRUE""",
                u0, USERS, g0, GROUPS, POSTS);
        jdbc.update("""
                INSERT INTO group_members (group_id, user_id, role)
                SELECT DISTINCT group_id, author_id, 'MEMBER' FROM posts WHERE group_id IS NOT NULL
                ON CONFLICT DO NOTHING""");
        jdbc.update("""
                UPDATE groups g SET member_count = (SELECT count(*) FROM group_members m WHERE m.group_id = g.id)""");
        jdbc.update("""
                INSERT INTO post_images (post_id, url, thumbnail_url, sort_order)
                SELECT id, 'http://localhost:8080/files/perf/' || id || '.jpg',
                       'http://localhost:8080/files/perf/' || id || '_thumb.jpg', 0 FROM posts""");
        long p0 = jdbc.queryForObject("SELECT min(id) FROM posts", Long.class);

        jdbc.update("""
                INSERT INTO comments (post_id, user_id, content, created_at, updated_at)
                SELECT ? + (random() * (? - 1))::int, ? + (random() * (? - 1))::int, 'Bình luận ' || g,
                       now() - (random() * 300) * interval '1 day', now()
                FROM generate_series(1, ?) g""", p0, POSTS, u0, USERS, COMMENTS);
        jdbc.update("""
                UPDATE posts p SET comment_count = c.n
                FROM (SELECT post_id, count(*) AS n FROM comments GROUP BY post_id) c WHERE c.post_id = p.id""");

        jdbc.update("""
                INSERT INTO conversations (user1_id, user2_id, last_message_at)
                SELECT LEAST(a, b), GREATEST(a, b), now()
                FROM (SELECT ? + (g % ?) AS a, ? + ((g * 7919) % ?) AS b FROM generate_series(1, ?) g) x
                WHERE a <> b ON CONFLICT DO NOTHING""", u0, USERS, u0, USERS, CONVERSATIONS);
        jdbc.update("""
                INSERT INTO messages (conversation_id, sender_id, type, content, read_at, created_at)
                SELECT c.id, CASE WHEN k % 2 = 0 THEN c.user1_id ELSE c.user2_id END, 'TEXT', 'Tin nhắn ' || k,
                       CASE WHEN k < ? - 2 THEN now() END, now() - (? - k) * interval '1 minute'
                FROM conversations c, generate_series(1, ?) k""",
                MESSAGES_PER_CONVERSATION, MESSAGES_PER_CONVERSATION, MESSAGES_PER_CONVERSATION);

        jdbc.update("""
                INSERT INTO notifications (recipient_id, type, actor_id, target_type, target_id, data, read_at,
                                           created_at)
                SELECT ? + (random() * (? - 1))::int, 'NEW_FOLLOWER', ? + (random() * (? - 1))::int, 'USER', 1,
                       '{}'::jsonb, CASE WHEN random() < 0.5 THEN now() END,
                       now() - (random() * 80) * interval '1 day'
                FROM generate_series(1, ?)""", u0, USERS, u0, USERS, NOTIFICATIONS);
        log.info("PerfDataSeeder: đã sinh posts/comments/messages/notifications");
    }
}
