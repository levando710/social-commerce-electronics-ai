package com.techmarket.ai.service;

import com.techmarket.ai.client.AiClient;
import com.techmarket.group.service.GroupPostAccessChangedEvent;
import com.techmarket.post.service.PostChangedEvent;
import com.techmarket.post.service.PostIndexingListener;
import com.techmarket.post.service.PostInteractionEvent;
import com.techmarket.user.service.UserPostAccessChangedEvent;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.task.TaskExecutor;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionalEventListener;

import java.util.concurrent.RejectedExecutionException;

@Slf4j
@Component
@ConditionalOnProperty(prefix = "app.ai", name = "enabled", havingValue = "true")
public class AiEventForwarder implements PostIndexingListener {

    private final AiIndexService index;
    private final AiClient client;
    private final TaskExecutor worker;

    public AiEventForwarder(AiIndexService index, AiClient client, @Qualifier("aiEventExecutor") TaskExecutor worker) {
        this.index = index;
        this.client = client;
        this.worker = worker;
    }

    @Override
    public void onPostChanged(PostChangedEvent event) {
        submit("index " + event.type() + " for post " + event.postId(), () -> index.syncPost(event.postId()));
    }

    @TransactionalEventListener
    public void afterCommit(PostInteractionEvent event) {
        submit(event.type() + " for post " + event.postId(), () -> client.interaction(event));
    }

    @TransactionalEventListener
    public void afterCommit(GroupPostAccessChangedEvent event) {
        submit("refresh for group " + event.groupId(), () -> index.refreshGroup(event.groupId()));
    }

    @TransactionalEventListener
    public void afterCommit(UserPostAccessChangedEvent event) {
        submit("refresh for user " + event.userId(), () -> index.refreshAuthor(event.userId()));
    }

    private void submit(String action, Runnable work) {
        try {
            worker.execute(() -> {
                try {
                    work.run();
                } catch (RuntimeException ex) {
                    log.warn("AI {} failed ({})", action, ex.getClass().getSimpleName());
                }
            });
        } catch (RejectedExecutionException ex) {
            log.warn("AI queue rejected {}", action);
        }
    }

    @Configuration(proxyBeanMethods = false)
    @ConditionalOnProperty(prefix = "app.ai", name = "enabled", havingValue = "true")
    static class WorkerConfig {

        private static final int QUEUE_CAPACITY = 1000;

        @Bean("aiEventExecutor")
        ThreadPoolTaskExecutor aiEventExecutor() {
            var executor = new ThreadPoolTaskExecutor();
            executor.setCorePoolSize(1);
            executor.setMaxPoolSize(1);
            executor.setQueueCapacity(QUEUE_CAPACITY);
            executor.setThreadNamePrefix("ai-event-");
            return executor;
        }
    }
}
