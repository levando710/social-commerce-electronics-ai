package com.techmarket.user.dto;

import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;

import java.math.BigDecimal;
import java.time.Instant;

/** Hồ sơ đầy đủ của chính mình (AUTH-10, USER-01). */
public record UserProfileResponse(long id, String email, String fullName, String avatarUrl, String coverUrl,
                                  String bio, String phone, String location, UserRole role, UserStatus status,
                                  BigDecimal ratingAvg, int ratingCount, Instant createdAt) {

    public static UserProfileResponse from(User u) {
        return new UserProfileResponse(u.getId(), u.getEmail(), u.getFullName(), u.getAvatarUrl(), u.getCoverUrl(),
                u.getBio(), u.getPhone(), u.getLocation(), u.getRole(), u.getStatus(),
                u.getRatingAvg() == null ? BigDecimal.ZERO : u.getRatingAvg(), u.getRatingCount(),
                u.getCreatedAt());
    }
}
