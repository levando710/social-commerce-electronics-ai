package com.techmarket.notification.service;

import com.techmarket.common.config.AppProperties;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.Duration;

/**
 * Xóa thông báo cũ hơn app.notification.retention (mặc định 90 ngày) lúc 03:30; quét outbox mỗi 10 giây để xử lý
 * sự kiện mà đường nhanh sau commit bỏ sót (crash, lỗi tạm thời) và dọn outbox đã xử lý quá 7 ngày.
 */
@Slf4j
@Component
public class NotificationJobs {

    private static final Duration OUTBOX_RETENTION = Duration.ofDays(7);

    private final NotificationService notificationService;
    private final NotificationOutboxProcessor outboxProcessor;
    private final AppProperties.Notification cfg;

    public NotificationJobs(NotificationService notificationService, NotificationOutboxProcessor outboxProcessor,
                            AppProperties props) {
        this.notificationService = notificationService;
        this.outboxProcessor = outboxProcessor;
        this.cfg = props.notification();
    }

    @Scheduled(fixedDelay = 10_000L, initialDelay = 15_000L)
    public void drainOutbox() {
        int n = outboxProcessor.processDue(100);
        if (n > 0) {
            log.info("Outbox thông báo: đã thử lại {} sự kiện", n);
        }
    }

    @Scheduled(cron = "0 30 3 * * *", zone = "Asia/Ho_Chi_Minh")
    public void purge() {
        int n = notificationService.purgeOld(cfg.retention());
        if (n > 0) {
            log.info("Đã xóa {} thông báo cũ", n);
        }
        outboxProcessor.purgeProcessed(OUTBOX_RETENTION);
    }
}
