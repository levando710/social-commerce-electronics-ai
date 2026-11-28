package com.techmarket.comment.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.user.dto.UserSummary;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.time.Instant;

public final class CommentDtos {

    private CommentDtos() {
    }

    public record CommentItem(long id, UserSummary user, String content, Long parentId, long replyCount,
                              @JsonProperty("isEdited") boolean isEdited, boolean canDelete, Instant createdAt) {
    }

    public record CreateComment(@NotBlank @Size(max = 1000) String content, Long parentId) {
    }

    public record UpdateComment(@NotBlank @Size(max = 1000) String content) {
    }
}
