package com.techmarket.notification.event;

import java.util.Map;

/**
 * Domain event yêu cầu tạo thông báo (mục 7.14). Service nghiệp vụ phát; NotificationService xử lý sau commit
 * và tự áp dụng quy tắc: bỏ qua khi người nhận = actor, có quan hệ chặn, người nhận không ACTIVE; chống trùng.
 * actorId = null với thông báo do Admin/hệ thống gây ra.
 */
public record NotificationEvent(long recipientId, String type, Long actorId, String targetType, Long targetId,
                                Map<String, Object> data) {

    public static final String POST_COMMENTED = "POST_COMMENTED";
    public static final String COMMENT_REPLIED = "COMMENT_REPLIED";
    public static final String NEW_FOLLOWER = "NEW_FOLLOWER";
    public static final String RATING_RECEIVED = "RATING_RECEIVED";
    public static final String GROUP_JOIN_REQUESTED = "GROUP_JOIN_REQUESTED";
    public static final String GROUP_JOIN_APPROVED = "GROUP_JOIN_APPROVED";
    public static final String GROUP_JOIN_REJECTED = "GROUP_JOIN_REJECTED";
    public static final String GROUP_ROLE_CHANGED = "GROUP_ROLE_CHANGED";
    public static final String GROUP_OWNERSHIP_TRANSFERRED = "GROUP_OWNERSHIP_TRANSFERRED";
    public static final String GROUP_MEMBER_REMOVED = "GROUP_MEMBER_REMOVED";
    public static final String GROUP_POST_REMOVED = "GROUP_POST_REMOVED";
    public static final String POST_REMOVED_BY_ADMIN = "POST_REMOVED_BY_ADMIN";
    public static final String COMMENT_REMOVED_BY_ADMIN = "COMMENT_REMOVED_BY_ADMIN";
    public static final String REPORT_HANDLED = "REPORT_HANDLED";
    public static final String GROUP_LOCKED = "GROUP_LOCKED";
    public static final String GROUP_UNLOCKED = "GROUP_UNLOCKED";
    public static final String POST_SHARED = "POST_SHARED";

    public static String excerpt(String s) {
        if (s == null) {
            return null;
        }
        return s.length() <= 100 ? s : s.substring(0, 100);
    }
}
