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
import com.techmarket.messaging.repository.MessageRepository;
import com.techmarket.messaging.repository.MessageRepository.MessageRow;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.service.PostInteractionEvent;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.PostService;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.social.service.BlockService;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import com.techmarket.user.dto.UserSummary;
import com.techmarket.user.service.UserLookup;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/** MSG-01..06 + WS-01 (REST và STOMP dùng chung service). */
@Service
@RequiredArgsConstructor
public class MessagingService {

    private record Conv(long id, long user1, long user2) {

        long other(long me) {
            return me == user1 ? user2 : user1;
        }
    }

    private static final int MIN_TTL_SECONDS = 5;
    private static final int MAX_TTL_SECONDS = 7 * 24 * 3600;

    private final NamedParameterJdbcTemplate jdbc;
    private final MessageRepository messages;
    private final BlockService blockService;
    private final PostService postService;
    private final PostQueryService postQueryService;
    private final ViewerContextFactory viewerFactory;
    private final UploadService uploadService;
    private final ApplicationEventPublisher events;
    private final AppMetrics metrics;
    private final TimeProvider time;
    private final UserLookup userLookup;

    /** MSG-01. Hội thoại duy nhất theo cặp (user1 < user2). */
    @RateLimited(action = "conversation-open", user = "me")
    @Transactional
    public MessagingDtos.ConversationRef open(long me, MessagingDtos.OpenConversation req) {
        long other = req.userId();
        if (other == me) {
            throw new BusinessException(ErrorCode.CANNOT_CHAT_SELF);
        }
        userLookup.requireActive(other);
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
            postService.requireViewable(req.postId(), viewerFactory.forUser(me));
            boolean sameLink = messages.last(convId)
                    .filter(m -> "POST_LINK".equals(m.type()) && Objects.equals(m.postId(), req.postId()))
                    .isPresent();
            if (!sameLink) {
                Conv c = new Conv(convId, Math.min(me, other), Math.max(me, other));
                insertAndPublish(me, c, "POST_LINK", null, null, req.postId(), null, null, "rest");
                // Asking the seller about their post is a strong sign of interest in it.
                if (isAuthor(other, req.postId())) {
                    events.publishEvent(new PostInteractionEvent(me, req.postId(), PostInteractionEvent.Type.MESSAGE));
                }
            }
        }
        return new MessagingDtos.ConversationRef(convId, userSummary(other), ((Timestamp) conv.get("created_at"))
                .toInstant());
    }

    private boolean isAuthor(long userId, long postId) {
        return Boolean.TRUE.equals(jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM posts WHERE id = :post AND author_id = :author)",
                new MapSqlParameterSource("post", postId).addValue("author", userId), Boolean.class));
    }

    /** MSG-02. Một truy vấn gộp (LATERAL) — không N+1. */
    @Transactional(readOnly = true)
    public PageResponse<MessagingDtos.ConversationItem> list(long me, PageQuery page) {
        return PageResponse.of(messages.conversations(me, page, time.now()), page, messages.countConversations(me));
    }

    /** MSG-03: mới → cũ, phân trang theo beforeId. Vẫn đọc được lịch sử khi có chặn (Q18). */
    @Transactional(readOnly = true)
    public MessagingDtos.MessagePage messages(long me, long conversationId, Long beforeId, Integer size) {
        requireParticipant(me, conversationId);
        int limit = PageQuery.clampSize(size, 30);
        List<MessageRow> rows = messages.page(conversationId, beforeId, limit + 1);
        boolean hasMore = rows.size() > limit;
        if (hasMore) {
            rows = rows.subList(0, limit);
        }
        return new MessagingDtos.MessagePage(toDtos(rows, me), hasMore);
    }

    /** MSG-04 và /app/chat.send. clientMsgId trùng → trả tin cũ (idempotent). */
    @RateLimited(action = "message-send", user = "me")
    @Transactional
    public MessagingDtos.Message send(long me, long conversationId, MessagingDtos.SendMessage req, String channel) {
        Conv c = requireParticipant(me, conversationId);
        if (req.clientMsgId() != null) {
            Optional<MessageRow> existing = messages.findByClientMsgId(me, req.clientMsgId());
            if (existing.isPresent()) {
                return toDto(existing.get(), me);
            }
        }
        long other = c.other(me);
        if (!userLookup.isActive(other)) {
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
                if (!postService.canViewNormal(req.postId(), viewerFactory.forUser(me))) {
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
        return messages.purgeExpiredContent(time.now());
    }

    /** MSG-06: một truy vấn, dùng idx_messages_unread. */
    @Transactional(readOnly = true)
    public MessagingDtos.UnreadCount unreadCount(long me) {
        return messages.unreadCount(me);
    }

    private MessagingDtos.Message insertAndPublish(long me, Conv c, String type, String content, String imageUrl,
                                                   Long postId, UUID clientMsgId, Instant expiresAt,
                                                   String channel) {
        Optional<MessageRow> inserted = messages.insert(c.id(), me, type, content, imageUrl, postId, clientMsgId,
                time.now(), expiresAt);
        if (inserted.isEmpty()) {
            // gửi trùng đồng thời cùng clientMsgId
            return toDto(messages.findByClientMsgId(me, clientMsgId).orElseThrow(), me);
        }
        MessagingDtos.Message dto = toDto(inserted.get(), me);
        metrics.messageSent(channel, type);
        events.publishEvent(new RealtimeEvents.MessageSent(dto, me, c.other(me)));
        return dto;
    }

    private MessagingDtos.Message toDto(MessageRow row, long viewer) {
        return toDtos(List.of(row), viewer).get(0);
    }

    private List<MessagingDtos.Message> toDtos(List<MessageRow> rows, long viewer) {
        List<Long> postIds = rows.stream().filter(r -> r.removedAt() == null).map(MessageRow::postId)
                .filter(Objects::nonNull).distinct().toList();
        Map<Long, PostDtos.PostSummary> posts = postQueryService
                .visibleSummaries(postIds, viewerFactory.forUser(viewer)).stream()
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

    private UserSummary userSummary(long id) {
        return jdbc.queryForObject("SELECT " + UserSummary.columns("u", "u_") + " FROM users u WHERE u.id = :id",
                new MapSqlParameterSource("id", id), (rs, i) -> UserSummary.map(rs, "u_"));
    }
}
