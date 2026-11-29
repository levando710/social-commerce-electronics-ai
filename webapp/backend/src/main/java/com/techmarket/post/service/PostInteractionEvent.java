package com.techmarket.post.service;

public record PostInteractionEvent(long userId, long postId, Type type) {

    public enum Type {
        VIEW, SAVE, UNSAVE, COMMENT, MESSAGE, LIKE, UNLIKE
    }
}
