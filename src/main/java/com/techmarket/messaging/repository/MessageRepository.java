package com.techmarket.messaging.repository;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.db.Jdbc;
import com.techmarket.messaging.dto.MessagingDtos;
import com.techmarket.user.dto.UserSummary;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

/** SQL cho bảng messages / conversations. Không kiểm tra quyền — việc đó ở MessagingService. */
@Repository
@RequiredArgsConstructor
public class MessageRepository {

    /** Một dòng messages như trong DB (chưa ẩn nội dung đã gỡ/hết hạn). */
    public record MessageRow(long id, long conversationId, long senderId, String type, String content,
                             String imageUrl, Long postId, Instant readAt, Instant removedAt, Instant createdAt,
                             UUID clientMsgId, Instant expiresAt) {
    }

    private static final RowMapper<MessageRow> ROW = (rs, i) -> new MessageRow(rs.getLong("id"),
            rs.getLong("conversation_id"), rs.getLong("sender_id"), rs.getString("type"), rs.getString("content"),
            rs.getString("image_url"), Jdbc.longOrNull(rs, "post_id"), Jdbc.instant(rs, "read_at"),
            Jdbc.instant(rs, "removed_at"), Jdbc.instant(rs, "created_at"), (UUID) rs.getObject("client_msg_id"),
            Jdbc.instant(rs, "expires_at"));

    private final NamedParameterJdbcTemplate jdbc;

    public Optional<MessageRow> last(long conversationId) {
        return jdbc.query("SELECT * FROM messages WHERE conversation_id = :c ORDER BY id DESC LIMIT 1",
                new MapSqlParameterSource("c", conversationId), ROW).stream().findFirst();
    }

    /** Mới → cũ; beforeId = null → từ tin mới nhất. */
    public List<MessageRow> page(long conversationId, Long beforeId, int limit) {
        MapSqlParameterSource p = new MapSqlParameterSource("c", conversationId).addValue("before", beforeId)
                .addValue("limit", limit);
        return jdbc.query("SELECT * FROM messages WHERE conversation_id = :c"
                + (beforeId == null ? "" : " AND id < :before") + " ORDER BY id DESC LIMIT :limit", p, ROW);
    }

    public Optional<MessageRow> findByClientMsgId(long senderId, UUID clientMsgId) {
        return jdbc.query("SELECT * FROM messages WHERE sender_id = :me AND client_msg_id = :cid",
                new MapSqlParameterSource("me", senderId).addValue("cid", clientMsgId), ROW).stream().findFirst();
    }

    /** Thêm tin và cập nhật last_message_at. Trùng (sender, clientMsgId) → empty, không ghi gì. */
    public Optional<MessageRow> insert(long conversationId, long senderId, String type, String content,
                                       String imageUrl, Long postId, UUID clientMsgId, Instant now,
                                       Instant expiresAt) {
        MapSqlParameterSource p = new MapSqlParameterSource("c", conversationId).addValue("me", senderId)
                .addValue("type", type).addValue("content", content).addValue("img", imageUrl)
                .addValue("post", postId).addValue("cid", clientMsgId).addValue("now", Jdbc.ts(now))
                .addValue("exp", Jdbc.ts(expiresAt));
        List<MessageRow> inserted = jdbc.query("""
                INSERT INTO messages (conversation_id, sender_id, type, content, image_url, post_id, client_msg_id,
                  created_at, expires_at)
                VALUES (:c, :me, :type, :content, :img, :post, :cid, :now, :exp)
                ON CONFLICT (sender_id, client_msg_id) WHERE client_msg_id IS NOT NULL DO NOTHING
                RETURNING *""", p, ROW);
        if (inserted.isEmpty()) {
            return Optional.empty();
        }
        jdbc.update("UPDATE conversations SET last_message_at = :now WHERE id = :c", p);
        return Optional.of(inserted.get(0));
    }

    /** MSG-02. Một truy vấn gộp (LATERAL) — không N+1. */
    public List<MessagingDtos.ConversationItem> conversations(long me, PageQuery page, Instant now) {
        MapSqlParameterSource p = new MapSqlParameterSource("me", me).addValue("limit", page.size())
                .addValue("offset", page.offset());
        return jdbc.query("SELECT c.id, " + UserSummary.columns("o", "o_") + """
                , lm.content AS lm_content, lm.type AS lm_type, lm.sender_id AS lm_sender, lm.removed_at AS lm_removed, lm.expires_at AS lm_expires,
                  lm.created_at AS lm_created, lm.id AS lm_id,
                  (SELECT count(*) FROM messages um WHERE um.conversation_id = c.id AND um.sender_id <> :me
                     AND um.read_at IS NULL AND um.removed_at IS NULL) AS unread
                FROM conversations c
                JOIN users o ON o.id = CASE WHEN c.user1_id = :me THEN c.user2_id ELSE c.user1_id END
                LEFT JOIN LATERAL (SELECT * FROM messages m WHERE m.conversation_id = c.id
                                   ORDER BY m.id DESC LIMIT 1) lm ON TRUE
                WHERE c.user1_id = :me OR c.user2_id = :me
                ORDER BY c.last_message_at DESC NULLS LAST, c.id DESC
                LIMIT :limit OFFSET :offset""", p, (rs, i) -> {
            MessagingDtos.LastMessage last = null;
            rs.getLong("lm_id");
            if (!rs.wasNull()) {
                boolean removed = rs.getTimestamp("lm_removed") != null;
                Instant exp = Jdbc.instant(rs, "lm_expires");
                boolean expired = exp != null && !exp.isAfter(now);
                last = new MessagingDtos.LastMessage(removed || expired ? null : rs.getString("lm_content"),
                        rs.getString("lm_type"), rs.getLong("lm_sender"), removed, Jdbc.instant(rs, "lm_created"),
                        expired);
            }
            return new MessagingDtos.ConversationItem(rs.getLong("id"), UserSummary.map(rs, "o_"), last,
                    rs.getLong("unread"));
        });
    }

    public long countConversations(long me) {
        Long total = jdbc.queryForObject("SELECT count(*) FROM conversations WHERE user1_id = :me OR user2_id = :me",
                new MapSqlParameterSource("me", me), Long.class);
        return total == null ? 0 : total;
    }

    /** MSG-06: một truy vấn, dùng idx_messages_unread. */
    public MessagingDtos.UnreadCount unreadCount(long me) {
        return jdbc.queryForObject("""
                SELECT count(*) AS total, count(DISTINCT m.conversation_id) AS convs
                FROM conversations c JOIN messages m ON m.conversation_id = c.id
                WHERE (c.user1_id = :me OR c.user2_id = :me) AND m.sender_id <> :me
                  AND m.read_at IS NULL AND m.removed_at IS NULL""", new MapSqlParameterSource("me", me),
                (rs, i) -> new MessagingDtos.UnreadCount(rs.getLong("total"), rs.getLong("convs")));
    }

    /** Xóa hẳn nội dung tin tự hủy đã hết hạn; trả số tin bị xóa nội dung. */
    public int purgeExpiredContent(Instant now) {
        return jdbc.update("""
                UPDATE messages SET content = NULL, image_url = NULL, post_id = NULL
                WHERE expires_at <= :now
                  AND (content IS NOT NULL OR image_url IS NOT NULL OR post_id IS NOT NULL)""",
                new MapSqlParameterSource("now", Jdbc.ts(now)));
    }
}
