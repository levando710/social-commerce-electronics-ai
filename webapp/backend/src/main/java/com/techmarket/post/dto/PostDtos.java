package com.techmarket.post.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.catalog.dto.CatalogDtos;
import com.techmarket.post.entity.PostCondition;
import com.techmarket.post.entity.PostStatus;
import com.techmarket.post.entity.PostVisibility;
import com.techmarket.user.dto.UserSummary;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.Map;

public final class PostDtos {

    private PostDtos() {
    }

    /** coverUrl: ảnh nhóm, dùng làm avatar của bài trong nhóm. */
    public record GroupRef(long id, String name, String coverUrl) {
    }

    /** Ảnh trong danh sách bài: url gốc (≤ 2048px) và ảnh thu nhỏ 400px. */
    public record ImageRef(String url, String thumbnailUrl) {
    }

    /**
     * images: tối đa 5 ảnh đầu (đủ để client dựng khung ảnh kiểu mạng xã hội, ô cuối hiện "+n");
     * imageCount: tổng số ảnh của bài; thumbnailUrl: ảnh bìa (giữ để tương thích).
     */
    public record PostSummary(long id, String title, long price, PostCondition condition, String thumbnailUrl,
                              List<ImageRef> images, int imageCount,
                              String location, PostStatus status, PostVisibility visibility, UserSummary author,
                              GroupRef group, int commentCount,
                              int reactionCount, @JsonProperty("isReacted") boolean isReacted,
                              @JsonProperty("isSaved") boolean isSaved, Instant createdAt, ShareInfo share,
                              Recommendation recommendation) {

        /** Cùng bài nhưng hiển thị như một lượt chia sẻ (share != null). */
        public PostSummary withShare(ShareInfo s) {
            return new PostSummary(id, title, price, condition, thumbnailUrl, images, imageCount, location, status,
                    visibility, author, group, commentCount, reactionCount, isReacted, isSaved, createdAt, s,
                    recommendation);
        }

        /** Cùng bài nhưng được chèn vào bảng tin như một gợi ý. */
        public PostSummary withRecommendation(Recommendation r) {
            return new PostSummary(id, title, price, condition, thumbnailUrl, images, imageCount, location, status,
                    visibility, author, group, commentCount, reactionCount, isReacted, isSaved, createdAt, share, r);
        }
    }

    /** Lý do một bài được gợi ý trong bảng tin; basis: SIMILAR, CATEGORY, SEARCH, SPECS hoặc GRAPH. */
    public record Recommendation(String basis, String reason) {
    }

    /** Một lượt chia sẻ bài: người chia sẻ, lời bình, nơi chia sẻ (trang cá nhân hoặc nhóm). */
    public record ShareInfo(long id, UserSummary user, String caption, GroupRef group, PostVisibility visibility,
                            Instant createdAt) {
    }

    /** groupId null = chia sẻ lên trang cá nhân; chia sẻ vào nhóm luôn PUBLIC. */
    public record ShareRequest(@Size(max = 1000) String caption, Long groupId, PostVisibility visibility) {
    }

    public record Image(String url, int sortOrder) {
    }

    public record Author(long id, String fullName, String avatarUrl, BigDecimal ratingAvg, int ratingCount) {
    }

    public record BrandRef(long id, String name, String logoUrl) {
    }

    public record PostDetail(long id, String title, String description, long price, PostCondition condition,
                             Short conditionPercent, Map<String, Object> specs, String accessories, String location,
                             PostVisibility visibility, PostStatus status, List<Image> images,
                             CatalogDtos.CategoryRef category, BrandRef brand, CatalogDtos.ModelItem model,
                             Author author, GroupRef group, int viewCount, int commentCount,
                             int reactionCount, @JsonProperty("isReacted") boolean isReacted,
                             @JsonProperty("isSaved") boolean isSaved, @JsonProperty("isOwner") boolean isOwner,
                             Instant createdAt, Instant updatedAt) {
    }

    /** POST-01 / POST-02 (POST-02 bỏ qua groupId). priceSuggestionId được chấp nhận nhưng bỏ qua (mục 1.3). */
    public record PostRequest(
            @NotBlank @Size(max = 200) String title,
            @Size(max = 10_000) String description,
            @NotNull @Positive @Max(10_000_000_000L) Long price,
            @NotNull PostCondition condition,
            @Min(0) @Max(100) Short conditionPercent,
            Map<String, Object> specs,
            @Size(max = 500) String accessories,
            @Size(max = 100) String location,
            PostVisibility visibility,
            @NotNull Long categoryId,
            @NotNull Long brandId,
            Long modelId,
            Long groupId,
            List<String> imageUrls,
            Object priceSuggestionId) {
    }

    public record VisibilityRequest(@NotNull PostVisibility visibility) {
    }

    /** buyerId is optional and only meaningful when marking a post sold. */
    public record StatusRequest(@NotNull PostStatus status, Long buyerId) {
    }

    public record BuyerCandidate(long id, String fullName) {
    }

    public record VisibilityResult(long id, PostVisibility visibility) {
    }

    public record StatusResult(long id, PostStatus status) {
    }

    public record SearchParams(String q, Long categoryId, Long brandId, Long modelId, Long minPrice, Long maxPrice,
                               List<PostCondition> conditions, String location, String sort) {
    }
}
