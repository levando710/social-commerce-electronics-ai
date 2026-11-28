package com.techmarket.notification.repository;

import com.techmarket.common.db.Jdbc;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

/** Bảng notification_outbox (V6). */
@Repository
@RequiredArgsConstructor
public class NotificationOutboxRepository {

    /** Bản ghi đang được xử lý (đã khóa). */
    public record Pending(long id, String payload, int attempts) {
    }

    private final NamedParameterJdbcTemplate jdbc;

    public long insert(String payload, Instant now, Instant nextAttemptAt) {
        return jdbc.queryForObject("""
                INSERT INTO notification_outbox (payload, next_attempt_at, created_at)
                VALUES (CAST(:payload AS jsonb), :next, :now) RETURNING id""",
                new MapSqlParameterSource("payload", payload).addValue("next", Jdbc.ts(nextAttemptAt))
                        .addValue("now", Jdbc.ts(now)), Long.class);
    }

    /** Khóa bản ghi chưa xử lý; đang bị worker khác giữ hoặc đã xử lý → empty (SKIP LOCKED, không chờ). */
    public Optional<Pending> lockPending(long id) {
        return jdbc.query("""
                SELECT id, payload::text AS payload, attempts FROM notification_outbox
                WHERE id = :id AND processed_at IS NULL FOR UPDATE SKIP LOCKED""",
                new MapSqlParameterSource("id", id),
                (rs, i) -> new Pending(rs.getLong("id"), rs.getString("payload"), rs.getInt("attempts")))
                .stream().findFirst();
    }

    public void markProcessed(long id, Instant now) {
        jdbc.update("UPDATE notification_outbox SET processed_at = :now, last_error = NULL WHERE id = :id",
                new MapSqlParameterSource("id", id).addValue("now", Jdbc.ts(now)));
    }

    /** Tăng attempts, hẹn lần thử sau; trả attempts mới. */
    public int markFailed(long id, String error, Instant nextAttemptAt) {
        return jdbc.queryForObject("""
                UPDATE notification_outbox SET attempts = attempts + 1, last_error = :err, next_attempt_at = :next
                WHERE id = :id AND processed_at IS NULL RETURNING attempts""",
                new MapSqlParameterSource("id", id).addValue("err", error).addValue("next", Jdbc.ts(nextAttemptAt)),
                Integer.class);
    }

    /** id các bản ghi đến hạn, chưa vượt số lần thử, cũ nhất trước. */
    public List<Long> dueIds(Instant now, int maxAttempts, int limit) {
        return jdbc.queryForList("""
                SELECT id FROM notification_outbox
                WHERE processed_at IS NULL AND next_attempt_at <= :now AND attempts < :max
                ORDER BY id LIMIT :limit""",
                new MapSqlParameterSource("now", Jdbc.ts(now)).addValue("max", maxAttempts).addValue("limit", limit),
                Long.class);
    }

    public int deleteProcessedBefore(Instant cutoff) {
        return jdbc.update("DELETE FROM notification_outbox WHERE processed_at < :cutoff",
                new MapSqlParameterSource("cutoff", Jdbc.ts(cutoff)));
    }
}
