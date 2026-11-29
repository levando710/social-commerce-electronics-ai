package com.techmarket.social.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.user.dto.UserSummary;

import java.math.BigDecimal;
import java.time.Instant;

public final class SocialDtos {

    private SocialDtos() {
    }

    public record BlockedUser(UserSummary user, Instant blockedAt) {
    }

    /** Một người trong kết quả tìm kiếm / gợi ý theo dõi. Không có email, số điện thoại. */
    public record Person(long id, String fullName, String avatarUrl, BigDecimal ratingAvg, String location,
                         @JsonProperty("isFollowing") boolean isFollowing,
                         @JsonProperty("isFollowedBy") boolean isFollowedBy,
                         int mutualFriendCount, int sharedGroupCount, boolean sameArea) {
    }

    public record FollowResult(@JsonProperty("isFollowing") boolean isFollowing,
                               @JsonProperty("isFriend") boolean isFriend) {
    }
}
