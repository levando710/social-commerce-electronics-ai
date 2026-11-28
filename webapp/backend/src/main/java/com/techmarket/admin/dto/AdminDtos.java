package com.techmarket.admin.dto;

import com.techmarket.user.dto.UserSummary;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;

public final class AdminDtos {

    private AdminDtos() {
    }

    // ===== Users =====

    public record UserRow(long id, String email, String fullName, UserRole role, UserStatus status, long postCount,
                          long reportCount, Instant createdAt) {
    }

    public record LockRequest(@NotNull Boolean locked, @Size(max = 500) String reason, Instant lockedUntil) {
    }

    public record LockResult(long id, UserStatus status, Instant lockedUntil) {
    }

    public record UserStats(long postCount, long reportsReceived, long reportsSent) {
    }

    public record LockHistoryItem(String action, String reason, Instant lockedUntil, String source, Long reportId,
                                  UserSummary performedBy, Instant createdAt) {
    }

    public record UserDetail(long id, String email, String fullName, String avatarUrl, String coverUrl, String bio,
                             String phone, String location, UserRole role, UserStatus status, BigDecimal ratingAvg,
                             int ratingCount, Instant createdAt, String lockedReason, Instant lockedUntil,
                             Instant deletedAt, UserStats stats, List<LockHistoryItem> lockHistory) {
    }

    // ===== Reports =====

    public record ReportRow(long id, UserSummary reporter, String targetType, long targetId, String reason,
                            String status, int imageCount, Instant createdAt) {
    }

    public record ReportDetail(long id, UserSummary reporter, String reason, String description,
                               List<String> imageUrls, String targetType, Map<String, Object> target,
                               long otherReportsOnTarget, String status, String actionTaken, UserSummary handledBy,
                               String handledNote, Instant handledAt, Instant createdAt) {
    }

    public record ResolveRequest(
            @NotNull @Pattern(regexp = "NONE|HIDE_POST|DELETE_COMMENT|DELETE_MESSAGE|LOCK_USER|LOCK_GROUP") String action,
            @Size(max = 500) String note, Instant lockedUntil) {
    }

    public record RejectRequest(@Size(max = 500) String note) {
    }

    public record HandleResult(long id, String status, String actionTaken) {
    }

    public record GroupLockRequest(@NotNull Boolean locked, @Size(max = 500) String note) {
    }

    public record GroupLockResult(long id, String status) {
    }

    // ===== Catalog =====

    public record CategoryRequest(@NotBlank @Size(max = 100) String name, @Size(max = 100) String slug,
                                  Long parentId) {
    }

    public record BrandRequest(@NotBlank @Size(max = 100) String name, @Size(max = 500) String logoUrl) {
    }

    public record ModelRequest(@NotNull Long brandId, @NotNull Long categoryId, @NotBlank @Size(max = 150) String name,
                               @Min(1970) @Max(2100) Short releaseYear) {
    }

    public record ActiveRequest(@NotNull Boolean isActive) {
    }

    public record CategoryItem(long id, String name, String slug, Long parentId, boolean isActive, Instant createdAt,
                               Instant updatedAt) {
    }

    public record BrandItem(long id, String name, String logoUrl, boolean isActive, Instant createdAt,
                            Instant updatedAt) {
    }

    public record ModelItem(long id, long brandId, long categoryId, String name, Short releaseYear, boolean isActive,
                            Instant createdAt, Instant updatedAt) {
    }

    // ===== Stats & audit =====

    public record Totals(long users, long posts, long groups, long pendingReports) {
    }

    public record Period(LocalDate date, long newUsers, long newPosts, long chatbotQueries, long priceSuggestions) {
    }

    public record Stats(Totals totals, List<Period> series) {
    }

    public record AuditItem(long id, UserSummary admin, String action, String targetType, long targetId,
                            Object beforeData, Object afterData, String note, String ipAddress, Instant createdAt) {
    }
}
