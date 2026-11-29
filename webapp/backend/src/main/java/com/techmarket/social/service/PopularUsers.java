package com.techmarket.social.service;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.techmarket.common.util.TimeProvider;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.TimeUnit;

/**
 * Người được theo dõi nhiều nhất (cache 1 phút) để mỗi lần gợi ý theo dõi không phải gom cả bảng follows.
 * Danh sách dùng chung cho mọi người xem; điều kiện loại trừ (chặn, khóa, đã theo dõi) vẫn kiểm tra lúc truy vấn.
 */
@Component
public class PopularUsers {

    /** Số người giữ trong cache; dư nhiều so với một trang gợi ý để còn đủ sau khi loại trừ. */
    static final int SIZE = 500;

    /** Hai danh sách song song: id và số người theo dõi. */
    public record Snapshot(List<Long> ids, List<Long> followers) {
    }

    private final JdbcTemplate jdbc;
    private final Cache<Boolean, Snapshot> cache;

    public PopularUsers(JdbcTemplate jdbc, TimeProvider time) {
        this.jdbc = jdbc;
        this.cache = Caffeine.newBuilder()
                .expireAfterWrite(Duration.ofMinutes(1))
                .ticker(() -> TimeUnit.MILLISECONDS.toNanos(time.now().toEpochMilli()))
                .build();
    }

    public Snapshot get() {
        return cache.get(Boolean.TRUE, k -> load());
    }

    public void evict() {
        cache.invalidateAll();
    }

    private Snapshot load() {
        List<Long> ids = new ArrayList<>(SIZE);
        List<Long> followers = new ArrayList<>(SIZE);
        jdbc.query("""
                SELECT f.following_id AS id, count(*) AS n FROM follows f
                JOIN users u ON u.id = f.following_id
                WHERE u.status = 'ACTIVE' AND u.deleted_at IS NULL AND u.role <> 'ADMIN'
                GROUP BY f.following_id ORDER BY n DESC, f.following_id DESC LIMIT ?""",
                rs -> {
                    ids.add(rs.getLong("id"));
                    followers.add(rs.getLong("n"));
                }, SIZE);
        return new Snapshot(List.copyOf(ids), List.copyOf(followers));
    }
}
