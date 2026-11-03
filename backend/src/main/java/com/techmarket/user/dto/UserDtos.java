package com.techmarket.user.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;

public final class UserDtos {

    private UserDtos() {
    }

    /** USER-01: trường null → xóa giá trị (trừ fullName). */
    public record UpdateProfile(
            @NotBlank @Size(max = 100) String fullName,
            @Size(max = 500) String bio,
            @Pattern(regexp = "^[0-9+ ]{8,20}$", message = "Số điện thoại không hợp lệ") String phone,
            @Size(max = 100) String location) {
    }

    /** USER-02: ít nhất một trường. */
    public record UpdateImages(@Size(max = 500) String avatarUrl, @Size(max = 500) String coverUrl) {
    }

    public record Images(String avatarUrl, String coverUrl) {
    }

    public record Relationship(@JsonProperty("isFollowing") boolean isFollowing,
                               @JsonProperty("isFollowedBy") boolean isFollowedBy,
                               @JsonProperty("isFriend") boolean isFriend,
                               boolean canRate) {
    }

    /** USER-03. Không có isBlockedByMe (Q3). */
    public record PublicProfile(long id, String fullName, String avatarUrl, String coverUrl, String bio,
                                String location, BigDecimal ratingAvg, int ratingCount, long followerCount,
                                long followingCount, long postCount, Relationship relationship) {
    }
}
