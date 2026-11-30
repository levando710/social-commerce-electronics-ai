package com.techmarket.post.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.techmarket.user.dto.UserSummary;

import java.time.Instant;

public final class ReactionDtos {

    private ReactionDtos() {
    }

    /** type bỏ trống = "heart" (loại duy nhất hiện có). */
    public record ReactionRequest(String type) {
    }

    public record ReactionState(long postId, @JsonProperty("isReacted") boolean isReacted, int reactionCount) {
    }

    public record Reactor(UserSummary user, Instant reactedAt) {
    }
}
