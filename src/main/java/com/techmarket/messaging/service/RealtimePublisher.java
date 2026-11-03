package com.techmarket.messaging.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.context.event.EventListener;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

/** Đẩy tin nhắn / read-receipt / unread-count tới /user/{id}/queue/** sau commit (mục 9). */
@Slf4j
@Component
public class RealtimePublisher {

    private final SimpMessagingTemplate template;
    private final MessagingService messagingService;

    public RealtimePublisher(SimpMessagingTemplate template, MessagingService messagingService) {
        this.template = template;
        this.messagingService = messagingService;
    }

    public void toUser(long userId, String queue, Object payload) {
        try {
            template.convertAndSendToUser(String.valueOf(userId), queue, payload);
        } catch (RuntimeException e) {
            log.warn("Không đẩy được realtime tới {}: {}", queue, e.getMessage());
        }
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onMessageSent(RealtimeEvents.MessageSent e) {
        toUser(e.senderId(), "/queue/messages", e.message());
        toUser(e.recipientId(), "/queue/messages", e.message());
        toUser(e.recipientId(), "/queue/unread-count", messagingService.unreadCount(e.recipientId()));
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onRead(RealtimeEvents.MessagesRead e) {
        toUser(e.otherId(), "/queue/read-receipts", e.receipt());
        toUser(e.readerId(), "/queue/unread-count", messagingService.unreadCount(e.readerId()));
    }

    /** "Đang soạn tin…" không lưu DB nên đẩy ngay, không chờ transaction. */
    @EventListener
    public void onTyping(RealtimeEvents.Typing e) {
        toUser(e.recipientId(), "/queue/typing", e.payload());
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    public void onRemoved(RealtimeEvents.MessageRemoved e) {
        for (long u : new long[]{e.user1Id(), e.user2Id()}) {
            toUser(u, "/queue/message-updates", e.payload());
            toUser(u, "/queue/unread-count", messagingService.unreadCount(u));
        }
    }
}
