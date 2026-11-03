package com.techmarket.messaging.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.messaging.dto.MessagingDtos;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.PostService;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.common.security.AuthUser;
import com.techmarket.social.service.BlockService;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import com.techmarket.user.dto.UserSummary;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/** MSG-01..06 + WS-01 (REST và STOMP dùng chung service). */
@Service
public class MessagingService {

    private record Conv(long id, long user1, long user2) {

        long other(long me) {
            return me == user1 ? user2 : user1;
        }
    }

    private record Row(long id, long conversationId, long senderId, String type, String content, String imageUrl,
                       Long postId, Instant readAt, Instant removedAt, Instant createdAt, UUID clientMsgId,
                       Instant expiresAt) {
    }

    private static final RowMapper<Row> ROW = (rs, i) -> new Row(rs.getLong("id"), rs.getLong("conversation_id"),
            rs.getLong("sender_id"), rs.getString("type"), rs.getString("content"), rs.getString("image_url"),
            Jdbc.longOrNull(rs, "post_id"), Jdbc.instant(rs, "read_at"), Jdbc.instant(rs, "removed_at"),
            Jdbc.instant(rs, "created_at"), (UUID) rs.getObject("client_msg_id"), Jdbc.instant(rs, "expires_at"));

    private static final int MIN_TTL_SECONDS = 5;
    private static final int MAX_TTL_SECONDS = 7 * 24 * 3600;

    private final NamedParameterJdbcTemplate jdbc;
    private final BlockService blockService;
    private final PostService postService;
    private final PostQueryService postQueryService;
    private final ViewerContextFactory viewerFactory;
    private final UploadService uploadService;
    private final ApplicationEventPublisher events;
    private final AppMetrics metrics;
    private final TimeProvider time;

    public MessagingService(NamedParameterJdbcTemplate jdbc, BlockService blockService, PostService postService,
                            PostQueryService postQueryService, ViewerContextFactory viewerFactory,
                            UploadService uploadService, ApplicationEventPublisher events, AppMetrics metrics,
                            TimeProvider time) {
        this.jdbc = jdbc;
        this.blockService = blockService;
        this.postService = postService;
        this.postQueryService = postQueryService;
        this.viewerFactory = viewerFactory;
        this.uploadService = uploadService;
        this.events = events;
        this.metrics = metrics;
        this.time = time;
    }

    /** MSG-01. Hội thoại duy nhất theo cặp (user1 < user2). */
    @RateLimited(action = "conversation-open")
    @Transactional
    public MessagingDtos.ConversationRef open(long me, MessagingDtos.OpenConversation req) {
        long other = req.userId();
        if (other == me) {
            throw new BusinessException(ErrorCode.CANNOT_CHAT_SELF);
        }
        if (!isActiveUser(other)) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
        blockService.assertNotBlocked(me, other);
        MapSqlParameterSource p = new MapSqlParameterSource("a", Math.min(me, other))
                .addValue("b", Math.max(me, other)).addValue("now", Jdbc.ts(time.now()));
        jdbc.update("""
                INSERT INTO conversations (user1_id, user2_id, created_at) VALUES (:a, :b, :now)
                ON CONFLICT (user1_id, user2_id) DO NOTHING""", p);
        Map<String, Object> conv = jdbc.queryForMap(
                "SELECT id, created_at FROM conversations WHERE user1_id = :a AND user2_id = :b", p);
        long convId = ((Number) conv.get("id")).longValue();
        if (req.postId() != null) {
            postService.requireViewable(req.postId(), viewerFactory.of(new AuthUser(me, null)));
            List<Row> last = jdbc.query("SELECT * FROM messages WHERE conversation_id = :c ORDER BY id DESC LIMIT 1",
                    new MapSqlParameterSource("c", convId), ROW);
            boolean sameLink = !last.isEmpty() && "POST_LINK".equals(last.get(0).type())
                    && Objects.equals(last.get(0).postId(), req.postId());
            if (!sameLink) {
                Conv c = new Conv(convId, Math.min(me, other), Math.max(me, other));
                insertAndPublish(me, c, "POST_LINK", null, null, req.postId(), null, null, "rest");
            }
        }
        return new MessagingDtos.ConversationRef(convId, userSummary(other), ((Timestamp) conv.get("created_at"))
                .toInstant());
    }

    /** MSG-02. Một truy vấn gộp (LATERAL) — không N+1. */
    @Transactional(readOnly = true)
    public PageResponse<MessagingDtos.ConversationItem> list(long me, PageQuery page) {
        MapSqlParameterSource p = new MapSqlParameterSource("me", me).addValue("limit", page.size())
                .addValue("offset", page.offset());
        List<MessagingDtos.ConversationItem> items = jdbc.query("SELECT c.id, " + UserSummary.columns("o", "o_") + """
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
                boolean expired = exp != null && !exp.isAfter(time.now());
                last = new MessagingDtos.LastMessage(removed || expired ? null : rs.getString("lm_content"),
                        rs.getString("lm_type"), rs.getLong("lm_sender"), removed, Jdbc.instant(rs, "lm_created"),
                        expired);
            }
            return new MessagingDtos.ConversationItem(rs.getLong("id"), UserSummary.map(rs, "o_"), last,
                    rs.getLong("unread"));
        });
        Long total = jdbc.queryForObject(
                "SELECT count(*) FROM conversations WHERE user1_id = :me OR user2_id = :me", p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** MSG-03: mới → cũ, phân trang theo beforeId. Vẫn đọc được lịch sử khi có chặn (Q18). */
    @Transactional(readOnly = true)
    public MessagingDtos.MessagePage messages(long me, long conversationId, Long beforeId, Integer size) {
        requireParticipant(me, conversationId);
        int limit = PageQuery.clampSize(size, 30);
        MapSqlParameterSource p = new MapSqlParameterSource("c", conversationId).addValue("before", beforeId)
                .addValue("limit", limit + 1);
        List<Row> rows = jdbc.query("SELECT * FROM messages WHERE conversation_id = :c"
                + (beforeId == null ? "" : " AND id < :before") + " ORDER BY id DESC LIMIT :limit", p, ROW);
        boolean hasMore = rows.size() > limit;
        if (hasMore) {
            rows = rows.subList(0, limit);
        }
        return new MessagingDtos.MessagePage(toDtos(rows, me), hasMore);
    }

    /** MSG-04 và /app/chat.send. clientMsgId trùng → trả tin cũ (idempotent). */
    @RateLimited(action = "message-send")
    @Transactional
    public MessagingDtos.Message send(long me, long conversationId, MessagingDtos.SendMessage req, String channel) {
        Conv c = requireParticipant(me, conversationId);
        if (req.clientMsgId() != null) {
            List<Row> existing = jdbc.query("SELECT * FROM messages WHERE sender_id = :me AND client_msg_id = :cid",
                    new MapSqlParameterSource("me", me).addValue("cid", req.clientMsgId()), ROW);
            if (!existing.isEmpty()) {
                return toDtos(existing, me).get(0);
            }
        }
        long other = c.other(me);
        if (!isActiveUser(other)) {
            throw new BusinessException(ErrorCode.FORBIDDEN);
        }
        blockService.assertNotBlocked(me, other);
        Instant expiresAt = null;
        if (req.ttlSeconds() != null) {
            if (req.ttlSeconds() < MIN_TTL_SECONDS || req.ttlSeconds() > MAX_TTL_SECONDS) {
                throw BusinessException.validation("ttlSeconds", "Thời gian tự hủy từ 5 giây đến 7 ngày");
            }
            expiresAt = time.now().plusSeconds(req.ttlSeconds());
        }
        String type = req.type() == null ? "" : req.type();
        String content = req.content() == null || req.content().isBlank() ? null : req.content();
        if (content != null && content.length() > 2000) {
            throw BusinessException.validation("content", "Nội dung tối đa 2000 ký tự");
        }
        switch (type) {
            case "TEXT" -> {
                if (content == null) {
                    throw BusinessException.validation("content", "Nội dung không được để trống");
                }
                return insertAndPublish(me, c, type, content, null, null, req.clientMsgId(), expiresAt, channel);
            }
            case "IMAGE" -> {
                if (req.imageUrl() == null || req.imageUrl().isBlank()) {
                    throw BusinessException.validation("imageUrl", "Thiếu ảnh");
                }
                uploadService.assertOwnedUrls(me, List.of(req.imageUrl()), UploadPurpose.MESSAGE);
                return insertAndPublish(me, c, type, content, req.imageUrl(), null, req.clientMsgId(), expiresAt, channel);
            }
            case "POST_LINK" -> {
                if (req.postId() == null) {
                    throw BusinessException.validation("postId", "Thiếu bài đăng");
                }
                if (!postService.canViewNormal(req.postId(), viewerFactory.of(new AuthUser(me, null)))) {
                    throw BusinessException.validation("postId", "Bài đăng không tồn tại");
                }
                return insertAndPublish(me, c, type, content, null, req.postId(), req.clientMsgId(), expiresAt, channel);
            }
            default -> throw BusinessException.validation("type", "type phải là TEXT, IMAGE hoặc POST_LINK");
        }
    }

    /** MSG-05 và /app/chat.read. */
    @Transactional
    public MessagingDtos.ReadReceipt markRead(long me, long conversationId, long lastMessageId) {
        Conv c = requireParticipant(me, conversationId);
        Instant now = time.now();
        jdbc.update("""
                UPDATE messages SET read_at = :now
                WHERE conversation_id = :c AND sender_id <> :me AND id <= :last AND read_at IS NULL""",
                new MapSqlParameterSource("now", Jdbc.ts(now)).addValue("c", conversationId).addValue("me", me)
                        .addValue("last", lastMessageId));
        MessagingDtos.ReadReceipt receipt = new MessagingDtos.ReadReceipt(conversationId, lastMessageId, now);
        events.publishEvent(new RealtimeEvents.MessagesRead(receipt, me, c.other(me)));
        return receipt;
    }

    /**
     * "Đang soạn tin…" (/app/chat.typing): chỉ người trong hội thoại; có quan hệ chặn thì bỏ qua (không báo lỗi).
     * Không lưu DB, đẩy thẳng tới /user/queue/typing của người còn lại.
     */
    public void typing(long me, long conversationId, boolean typing) {
        Conv c = requireParticipant(me, conversationId);
        long other = c.other(me);
        if (blockService.isBlockedEitherWay(me, other)) {
            return;
        }
        events.publishEvent(new RealtimeEvents.Typing(new MessagingDtos.Typing(conversationId, me, typing), other));
    }

    /** Job mỗi phút: xóa hẳn nội dung tin nhắn tự hủy đã hết hạn. Trả số tin đã xóa nội dung. */
    @Transactional
    public int purgeExpiredContent() {
        return jdbc.update("""
                UPDATE messages SET content = NULL, image_url = NULL, post_id = NULL
                WHERE expires_at <= :now
                  AND (content IS NOT NULL OR image_url IS NOT NULL OR post_id IS NOT NULL)""",
                new MapSqlParameterSource("now", Jdbc.ts(time.now())));
    }

    /** MSG-06: một truy vấn, dùng idx_messages_unread. */
    @Transactional(readOnly = true)
    public MessagingDtos.UnreadCount unreadCount(long me) {
        return jdbc.queryForObject("""
                SELECT count(*) AS total, count(DISTINCT m.conversation_id) AS convs
                FROM conversations c JOIN messages m ON m.conversation_id = c.id
                WHERE (c.user1_id = :me OR c.user2_id = :me) AND m.sender_id <> :me
                  AND m.read_at IS NULL AND m.removed_at IS NULL""", new MapSqlParameterSource("me", me),
                (rs, i) -> new MessagingDtos.UnreadCount(rs.getLong("total"), rs.getLong("convs")));
    }

    private MessagingDtos.Message insertAndPublish(long me, Conv c, String type, String content, String imageUrl,
                                                   Long postId, UUID clientMsgId, Instant expiresAt,
                                                   String channel) {
        Instant now = time.now();
        MapSqlParameterSource p = new MapSqlParameterSource("c", c.id()).addValue("me", me).addValue("type", type)
                .addValue("content", content).addValue("img", imageUrl).addValue("post", postId)
                .addValue("cid", clientMsgId).addValue("now", Jdbc.ts(now)).addValue("exp", Jdbc.ts(expiresAt));
        List<Row> inserted = jdbc.query("""
                INSERT INTO messages (conversation_id, sender_id, type, content, image_url, post_id, client_msg_id,
                  created_at, expires_at)
                VALUES (:c, :me, :type, :content, :img, :post, :cid, :now, :exp)
                ON CONFLICT (sender_id, client_msg_id) WHERE client_msg_id IS NOT NULL DO NOTHING
                RETURNING *""", p, ROW);
        if (inserted.isEmpty()) {
            // gửi trùng đồng thời cùng clientMsgId
            return toDtos(jdbc.query("SELECT * FROM messages WHERE sender_id = :me AND client_msg_id = :cid", p, ROW),
                    me).get(0);
        }
        jdbc.update("UPDATE conversations SET last_message_at = :now WHERE id = :c", p);
        MessagingDtos.Message dto = toDtos(inserted, me).get(0);
        metrics.messageSent(channel, type);
        events.publishEvent(new RealtimeEvents.MessageSent(dto, me, c.other(me)));
        return dto;
    }

    private List<MessagingDtos.Message> toDtos(List<Row> rows, long viewer) {
        List<Long> postIds = rows.stream().filter(r -> r.removedAt() == null).map(Row::postId)
                .filter(Objects::nonNull).distinct().toList();
        Map<Long, PostDtos.PostSummary> posts = postQueryService
                .visibleSummaries(postIds, viewerFactory.of(new AuthUser(viewer, null))).stream()
                .collect(Collectors.toMap(PostDtos.PostSummary::id, Function.identity()));
        Instant now = time.now();
        return rows.stream().map(r -> {
            boolean removed = r.removedAt() != null;
            boolean expired = r.expiresAt() != null && !r.expiresAt().isAfter(now);
            boolean hidden = removed || expired;
            return new MessagingDtos.Message(r.id(), r.conversationId(), r.senderId(), r.type(),
                    hidden ? null : r.content(), hidden ? null : r.imageUrl(),
                    hidden || r.postId() == null ? null : posts.get(r.postId()), removed, r.readAt(), r.createdAt(),
                    r.clientMsgId(), r.expiresAt(), expired);
        }).toList();
    }

    /** Hội thoại không tồn tại → 404; không phải người trong hội thoại → 403 NOT_PARTICIPANT. */
    private Conv requireParticipant(long me, long conversationId) {
        List<Conv> rows = jdbc.query("SELECT id, user1_id, user2_id FROM conversations WHERE id = :id",
                new MapSqlParameterSource("id", conversationId),
                (rs, i) -> new Conv(rs.getLong("id"), rs.getLong("user1_id"), rs.getLong("user2_id")));
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.CONVERSATION_NOT_FOUND);
        }
        Conv c = rows.get(0);
        if (c.user1() != me && c.user2() != me) {
            throw new BusinessException(ErrorCode.NOT_PARTICIPANT);
        }
        return c;
    }

    private boolean isActiveUser(long id) {
        return Boolean.TRUE.equals(jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM users WHERE id = :id AND status = 'ACTIVE' AND deleted_at IS NULL)""",
                new MapSqlParameterSource("id", id), Boolean.class));
    }

    private UserSummary userSummary(long id) {
        return jdbc.queryForObject("SELECT " + UserSummary.columns("u", "u_") + " FROM users u WHERE u.id = :id",
                new MapSqlParameterSource("id", id), (rs, i) -> UserSummary.map(rs, "u_"));
    }
}
