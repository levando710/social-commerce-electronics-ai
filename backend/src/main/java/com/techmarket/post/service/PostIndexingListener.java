package com.techmarket.post.service;

/** Điểm mở rộng cho giai đoạn AI (đồng bộ embeddings). Chưa có implementation nào. */
public interface PostIndexingListener {

    default void onPostChanged(PostChangedEvent event) {
    }
}
