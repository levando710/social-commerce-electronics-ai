package com.techmarket.post.service;

/**
 * Phát sau khi tạo/sửa/đổi trạng thái/xóa bài. Giai đoạn này chưa có listener; giai đoạn AI sẽ cài
 * {@link PostIndexingListener} để đồng bộ vector (mục 1.3).
 */
public record PostChangedEvent(long postId, Type type) {

    public enum Type {
        CREATED, UPDATED, STATUS_CHANGED, DELETED
    }
}
