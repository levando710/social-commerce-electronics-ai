package com.techmarket.notification.service;

import com.techmarket.common.util.JsonUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.notification.repository.NotificationOutboxRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.Duration;
import java.time.Instant;

/**
 * Ghi {@link NotificationEvent} vào outbox TRONG transaction nghiệp vụ (BEFORE_COMMIT): nghiệp vụ commit thì sự
 * kiện chắc chắn còn, rollback thì sự kiện mất theo. Sau commit giao ngay cho {@link NotificationOutboxProcessor}
 * (bất đồng bộ); nếu tiến trình chết trước khi xử lý, job quét lại sau {@link #FAST_PATH_GRACE}.
 */
@Component
@RequiredArgsConstructor
public class NotificationOutbox {

    /** Job chỉ nhặt bản ghi cũ hơn khoảng này, tránh tranh với đường nhanh vừa commit. */
    static final Duration FAST_PATH_GRACE = Duration.ofSeconds(30);

    private final NotificationOutboxRepository outbox;
    private final NotificationOutboxProcessor processor;
    private final JsonUtil json;
    private final TimeProvider time;

    @TransactionalEventListener(phase = TransactionPhase.BEFORE_COMMIT, fallbackExecution = true)
    public void enqueue(NotificationEvent event) {
        Instant now = time.now();
        long id = outbox.insert(json.write(event), now, now.plus(FAST_PATH_GRACE));
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    processor.processAsync(id);
                }
            });
        } else {
            processor.processAsync(id);
        }
    }
}
