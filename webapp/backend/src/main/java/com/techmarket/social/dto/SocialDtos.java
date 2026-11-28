package com.techmarket.social.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.user.dto.UserSummary;

import java.time.Instant;

public final class SocialDtos {

    private SocialDtos() {
    }

    public record BlockedUser(UserSummary user, Instant blockedAt) {
    }

    public record FollowResult(@JsonProperty("isFollowing") boolean isFollowing,
                               @JsonProperty("isFriend") boolean isFriend) {
    }
}
