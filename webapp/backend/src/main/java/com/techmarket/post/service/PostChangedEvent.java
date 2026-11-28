package com.techmarket.post.service;

/** Phát trong transaction tạo/sửa/đổi trạng thái/xóa bài. */
public record PostChangedEvent(long postId, Type type) {

    public enum Type {
        CREATED, UPDATED, STATUS_CHANGED, DELETED
    }
}
