package com.techmarket.group.dto;

import com.techmarket.group.entity.GroupRole;
import com.techmarket.user.dto.UserSummary;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.Instant;

public final class GroupDtos {

    private GroupDtos() {
    }

    public record CreateGroup(@NotBlank @Size(max = 100) String name, @Size(max = 1000) String description,
                              @Size(max = 500) String coverUrl,
                              @Pattern(regexp = "PUBLIC|PRIVATE") String privacy, Boolean autoApprove) {
    }

    public record UpdateGroup(@NotBlank @Size(max = 100) String name, @Size(max = 1000) String description,
                              @Size(max = 500) String coverUrl) {
    }

    public record Settings(@Pattern(regexp = "PUBLIC|PRIVATE") String privacy, Boolean autoApprove,
                           Boolean confirm) {
    }

    public record SettingsResult(String privacy, boolean autoApprove) {
    }

    public record GroupDetail(long id, String name, String description, String coverUrl, String privacy,
                              boolean autoApprove, int memberCount, String status, UserSummary owner, String myRole,
                              String myRequestStatus, Instant createdAt) {
    }

    public record GroupItem(long id, String name, String coverUrl, String privacy, int memberCount, String myRole,
                            String status) {
    }

    public record JoinRequest(@Size(max = 300) String message) {
    }

    public record JoinResult(String status, Long requestId) {
    }

    public record JoinRequestItem(long id, UserSummary user, String message, String status, Instant createdAt) {
    }

    public record RequestResult(long id, String status) {
    }

    public record Member(UserSummary user, String role, Instant joinedAt) {
    }

    public record RoleRequest(@NotNull @Pattern(regexp = "OWNER|ADMIN|MEMBER") String role) {
    }

    public record RoleResult(long userId, GroupRole role) {
    }

    public record TransferRequest(@NotNull Long newOwnerId) {
    }

    public record OwnerResult(long ownerId) {
    }

    public record BanRequest(@NotNull Long userId, @Size(max = 300) String reason) {
    }
}
