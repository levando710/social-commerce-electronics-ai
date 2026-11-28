package com.techmarket.notification.event;

import java.util.Map;

/**
 * Domain event yêu cầu tạo thông báo (mục 7.14). Service nghiệp vụ phát; NotificationService xử lý sau commit
 * và tự áp dụng quy tắc: bỏ qua khi người nhận = actor, có quan hệ chặn, người nhận không ACTIVE; chống trùng.
 * actorId = null với thông báo do Admin/hệ thống gây ra.
 */
public record NotificationEvent(long recipientId, NotificationType type, Long actorId, String targetType, Long targetId,
                                Map<String, Object> data) {

    public static String excerpt(String s) {
        if (s == null) {
            return null;
        }
        return s.length() <= 100 ? s : s.substring(0, 100);
    }
}
