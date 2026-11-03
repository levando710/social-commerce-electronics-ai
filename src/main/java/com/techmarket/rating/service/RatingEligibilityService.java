package com.techmarket.rating.service;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Điều kiện "đã trao đổi" để đánh giá sao (Q38): có hội thoại và MỖI bên đã gửi ít nhất 1 tin
 * (tin bị Admin gỡ vẫn tính). Dùng chung cho RATE-02 và relationship.canRate ở USER-03.
 */
@Service
public class RatingEligibilityService {

    private final NamedParameterJdbcTemplate jdbc;

    public RatingEligibilityService(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Transactional(readOnly = true)
    public boolean canRate(long rater, long ratee) {
        if (rater == ratee) {
            return false;
        }
        Boolean r = jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM conversations c
                  WHERE c.user1_id = :a AND c.user2_id = :b
                    AND EXISTS (SELECT 1 FROM messages m WHERE m.conversation_id = c.id AND m.sender_id = :a)
                    AND EXISTS (SELECT 1 FROM messages m WHERE m.conversation_id = c.id AND m.sender_id = :b))""",
                new MapSqlParameterSource("a", Math.min(rater, ratee)).addValue("b", Math.max(rater, ratee)),
                Boolean.class);
        return Boolean.TRUE.equals(r);
    }
}
