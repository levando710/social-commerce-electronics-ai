package com.techmarket.auth.dto;

import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;

public final class AuthResponses {

    private AuthResponses() {
    }

    public record Registered(long userId, String email, UserStatus status, long otpExpiresIn) {
    }

    public record TokenUser(long id, String fullName, String avatarUrl, UserRole role) {

        public static TokenUser from(User u) {
            return new TokenUser(u.getId(), u.getFullName(), u.getAvatarUrl(), u.getRole());
        }
    }

    /** AUTH-02, AUTH-04. */
    public record Tokens(String accessToken, String refreshToken, String tokenType, long expiresIn, TokenUser user) {
    }

    /** AUTH-05. */
    public record Refreshed(String accessToken, String refreshToken, long expiresIn) {
    }

    public record OtpSent(String message, long retryAfter) {
    }

    public record Message(String message) {
    }
}
