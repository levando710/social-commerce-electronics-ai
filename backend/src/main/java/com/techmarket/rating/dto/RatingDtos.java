package com.techmarket.rating.dto;

import com.techmarket.common.api.PageResponse;
import com.techmarket.user.dto.UserSummary;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.Map;

public final class RatingDtos {

    private RatingDtos() {
    }

    /** stars kiểm tra ở service để trả INVALID_STARS. */
    public record RateRequest(@NotNull Integer stars, @Size(max = 1000) String comment) {
    }

    public record Rating(long id, UserSummary rater, int stars, String comment, Instant createdAt,
                         Instant updatedAt) {
    }

    public record RateResult(Rating rating, BigDecimal ratingAvg, int ratingCount) {
    }

    public record Summary(BigDecimal avg, int count, Map<String, Long> distribution) {
    }

    public record RatingList(Summary summary, PageResponse<Rating> items) {
    }
}
