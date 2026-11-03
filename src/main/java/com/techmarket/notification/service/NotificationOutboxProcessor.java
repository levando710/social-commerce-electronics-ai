package com.techmarket.notification.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.techmarket.common.util.JsonUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.notification.repository.NotificationOutboxRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Duration;
import java.time.Instant;
import java.util.List;

/**
 * Xử lý một bản ghi outbox: khóa (SKIP LOCKED) → tạo thông báo → đánh dấu đã xử lý, cùng một transaction.
 * Lỗi → rollback phần đã làm, ghi attempts/last_error trong transaction riêng và hẹn thử lại theo backoff
 * (30s, 1m, 2m… tối đa 1h); quá {@link #MAX_ATTEMPTS} lần thì để lại cho người vận hành xem (không thử nữa).
 */
@Slf4j
@Component
public class NotificationOutboxProcessor {

    static final int MAX_ATTEMPTS = 8;
    private static final Duration BASE_BACKOFF = Duration.ofSeconds(30);
    private static final Duration MAX_BACKOFF = Duration.ofHours(1);

    private final NotificationOutboxRepository outbox;
    private final NotificationService notificationService;
    private final JsonUtil json;
    private final TimeProvider time;
    private final TransactionTemplate tx;

    public NotificationOutboxProcessor(NotificationOutboxRepository outbox, NotificationService notificationService,
                                       JsonUtil json, TimeProvider time, PlatformTransactionManager txManager) {
        this.outbox = outbox;
        this.notificationService = notificationService;
        this.json = json;
        this.time = time;
        this.tx = new TransactionTemplate(txManager);
        this.tx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
    }

    /** Đường nhanh sau commit. */
    @Async
    public void processAsync(long id) {
        process(id);
    }

    /** Job quét: xử lý các bản ghi đến hạn; trả số bản ghi đã thử. */
    public int processDue(int limit) {
        List<Long> ids = outbox.dueIds(time.now(), MAX_ATTEMPTS, limit);
        ids.forEach(this::process);
        return ids.size();
    }

    /** true nếu đã xử lý xong (kể cả khi thông báo bị bỏ qua theo quy tắc); false nếu lỗi hoặc không khóa được. */
    public boolean process(long id) {
        try {
            Boolean done = tx.execute(s -> outbox.lockPending(id).map(p -> {
                notificationService.deliver(read(p.payload()));
                outbox.markProcessed(id, time.now());
                return true;
            }).orElse(false));
            return Boolean.TRUE.equals(done);
        } catch (RuntimeException ex) {
            recordFailure(id, ex);
            return false;
        }
    }

    private void recordFailure(long id, RuntimeException ex) {
        String error = ex.getClass().getSimpleName() + ": " + ex.getMessage();
        try {
            Integer attempts = tx.execute(s -> {
                Integer current = outbox.lockPending(id).map(NotificationOutboxRepository.Pending::attempts).orElse(null);
                return current == null ? null : outbox.markFailed(id, error, time.now().plus(backoff(current + 1)));
            });
            if (attempts != null && attempts >= MAX_ATTEMPTS) {
                log.error("Outbox thông báo #{} bỏ cuộc sau {} lần: {}", id, attempts, error);
            } else {
                log.warn("Outbox thông báo #{} lỗi (lần {}): {}", id, attempts, error);
            }
        } catch (RuntimeException inner) {
            log.error("Không ghi được lỗi cho outbox #{}: {}", id, inner.getMessage());
        }
    }

    static Duration backoff(int attempts) {
        Duration d = BASE_BACKOFF.multipliedBy(1L << Math.min(attempts - 1, 20));
        return d.compareTo(MAX_BACKOFF) > 0 ? MAX_BACKOFF : d;
    }

    private NotificationEvent read(String payload) {
        try {
            return json.mapper().readValue(payload, NotificationEvent.class);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("payload outbox không hợp lệ", e);
        }
    }

    /** Dọn bản ghi đã xử lý cũ hơn {@code retention}. */
    public int purgeProcessed(Duration retention) {
        Instant cutoff = time.now().minus(retention);
        return outbox.deleteProcessedBefore(cutoff);
    }
}
