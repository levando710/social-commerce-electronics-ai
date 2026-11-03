package com.techmarket.messaging.service;

import com.techmarket.messaging.dto.MessagingDtos;

/** Sự kiện đẩy realtime; chỉ được gửi tới client SAU KHI transaction commit. */
public final class RealtimeEvents {

    private RealtimeEvents() {
    }

    public record MessageSent(MessagingDtos.Message message, long senderId, long recipientId) {
    }

    public record MessagesRead(MessagingDtos.ReadReceipt receipt, long readerId, long otherId) {
    }

    public record Typing(MessagingDtos.Typing payload, long recipientId) {
    }

    public record MessageRemoved(MessagingDtos.MessageRemoved payload, long user1Id, long user2Id) {
    }
}
