package com.techmarket.user.service;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.techmarket.common.db.Jdbc;
import com.techmarket.user.entity.UserStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Optional;

/**
 * Cache trạng thái tài khoản (TTL 30 giây) để kiểm tra khóa/xóa ở mỗi request (Q1).
 * Evict ngay khi Admin khóa/mở khóa.
 */
@Component
public class UserStatusCache {

    public record Snapshot(UserStatus status, Instant lockedUntil, String lockedReason, boolean deleted) {

        /** LOCKED còn hiệu lực (vô thời hạn hoặc chưa tới locked_until). */
        public boolean lockedAt(Instant now) {
            return status == UserStatus.LOCKED && (lockedUntil == null || lockedUntil.isAfter(now));
        }
    }

    private final JdbcTemplate jdbc;
    private final Cache<Long, Optional<Snapshot>> cache = Caffeine.newBuilder()
            .expireAfterWrite(Duration.ofSeconds(30))
            .maximumSize(100_000)
            .build();

    public UserStatusCache(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Optional<Snapshot> get(long userId) {
        return cache.get(userId, this::load);
    }

    public void evict(long userId) {
        cache.invalidate(userId);
    }

    public void evictAll() {
        cache.invalidateAll();
    }

    private Optional<Snapshot> load(Long userId) {
        List<Snapshot> rows = jdbc.query(
                "SELECT status, locked_until, locked_reason, deleted_at FROM users WHERE id = ?",
                (rs, i) -> new Snapshot(UserStatus.valueOf(rs.getString("status")),
                        Jdbc.instant(rs, "locked_until"), rs.getString("locked_reason"),
                        rs.getTimestamp("deleted_at") != null),
                userId);
        return rows.stream().findFirst();
    }
}
