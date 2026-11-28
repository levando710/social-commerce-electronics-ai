package com.techmarket.messaging.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.user.dto.UserSummary;
import jakarta.validation.constraints.NotNull;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

public final class MessagingDtos {

    private MessagingDtos() {
    }

    public record OpenConversation(@NotNull Long userId, Long postId) {
    }

    public record ConversationRef(long id, UserSummary otherUser, Instant createdAt) {
    }

    public record LastMessage(String content, String type, long senderId,
                              @JsonProperty("isRemoved") boolean isRemoved, Instant createdAt,
                              @JsonProperty("isExpired") boolean isExpired) {
    }

    public record ConversationItem(long id, UserSummary otherUser, LastMessage lastMessage, long unreadCount) {
    }

    /** MSG-04 body và payload /app/chat.send. ttlSeconds: tự hủy sau số giây này (5 giây – 7 ngày); null = tin thường. */
    public record SendMessage(Long conversationId, String type, String content, String imageUrl, Long postId,
                              UUID clientMsgId, Integer ttlSeconds) {
    }

    /** expiresAt: thời điểm tin tự hủy (null = tin thường); isExpired: đã tự hủy, nội dung bị ẩn. */
    public record Message(long id, long conversationId, long senderId, String type, String content, String imageUrl,
                          PostDtos.PostSummary post, @JsonProperty("isRemoved") boolean isRemoved, Instant readAt,
                          Instant createdAt, UUID clientMsgId, Instant expiresAt,
                          @JsonProperty("isExpired") boolean isExpired) {
    }

    /** Payload /app/chat.typing. */
    public record TypingRequest(Long conversationId, Boolean typing) {
    }

    /** Đẩy tới /user/queue/typing của người còn lại. */
    public record Typing(long conversationId, long userId, boolean typing) {
    }

    public record MessagePage(List<Message> items, boolean hasMore) {
    }

    public record ReadRequest(@NotNull Long lastMessageId, Long conversationId) {
    }

    public record ReadReceipt(long conversationId, long lastMessageId, Instant readAt) {
    }

    public record UnreadCount(long totalUnread, long conversationsWithUnread) {
    }

    public record MessageRemoved(long conversationId, long messageId, @JsonProperty("isRemoved") boolean isRemoved) {
    }
}
