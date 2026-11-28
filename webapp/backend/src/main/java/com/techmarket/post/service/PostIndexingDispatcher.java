package com.techmarket.post.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionalEventListener;

import java.util.List;

@Slf4j
@Component
@RequiredArgsConstructor
public class PostIndexingDispatcher {

    private final List<PostIndexingListener> listeners;

    @TransactionalEventListener
    public void afterCommit(PostChangedEvent event) {
        for (PostIndexingListener listener : listeners) {
            try {
                listener.onPostChanged(event);
            } catch (RuntimeException ex) {
                log.warn("Could not dispatch indexing event for post {}", event.postId(), ex);
            }
        }
    }
}
