package com.techmarket.post.service;

import java.util.Set;

/**
 * Ngữ cảnh người xem, tạo một lần mỗi request (mục 12.2). Khách có viewerId = -1 để điều kiện
 * {@code p.author_id = :vId} / EXISTS follows luôn sai mà không cần xử lý NULL.
 */
public record ViewerContext(long viewerId, boolean admin, Set<Long> blockedIds, Set<Long> memberGroupIds) {

    public static final long GUEST_ID = -1L;

    public static ViewerContext guest() {
        return new ViewerContext(GUEST_ID, false, Set.of(), Set.of());
    }

    public boolean isGuest() {
        return viewerId == GUEST_ID;
    }

    public Long viewerIdOrNull() {
        return isGuest() ? null : viewerId;
    }
}
