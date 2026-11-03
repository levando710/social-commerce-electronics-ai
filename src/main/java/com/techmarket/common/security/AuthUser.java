package com.techmarket.common.security;

import com.techmarket.user.entity.UserRole;

/** Principal của request đã xác thực. */
public record AuthUser(long id, UserRole role) {

    public boolean isAdmin() {
        return role == UserRole.ADMIN;
    }

    /** Viewer có thể null (khách). */
    public static Long idOf(AuthUser user) {
        return user == null ? null : user.id();
    }
}
