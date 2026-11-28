package com.techmarket.post.service;

/** Điểm mở rộng đồng bộ chỉ mục. Được gọi sau khi transaction đã commit. */
public interface PostIndexingListener {

    default void onPostChanged(PostChangedEvent event) {
    }
}
