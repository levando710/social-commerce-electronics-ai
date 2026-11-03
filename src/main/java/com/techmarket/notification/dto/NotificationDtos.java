package com.techmarket.notification.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.user.dto.UserSummary;

import java.time.Instant;
import java.util.Map;

public final class NotificationDtos {

    private NotificationDtos() {
    }

    /** Câu chữ hiển thị do client ghép từ type + data; server không trả câu có sẵn. */
    public record Item(long id, String type, UserSummary actor, String targetType, Long targetId,
                       Map<String, Object> data, @JsonProperty("isRead") boolean isRead, Instant createdAt) {
    }

    public record Count(long count) {
    }
}
