package com.techmarket.notification.service;

import com.techmarket.common.config.AppProperties;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** Xóa thông báo cũ hơn app.notification.retention (mặc định 90 ngày) lúc 03:30. */
@Slf4j
@Component
public class NotificationJobs {

    private final NotificationService notificationService;
    private final AppProperties.Notification cfg;

    public NotificationJobs(NotificationService notificationService, AppProperties props) {
        this.notificationService = notificationService;
        this.cfg = props.notification();
    }

    @Scheduled(cron = "0 30 3 * * *", zone = "Asia/Ho_Chi_Minh")
    public void purge() {
        int n = notificationService.purgeOld(cfg.retention());
        if (n > 0) {
            log.info("Đã xóa {} thông báo cũ", n);
        }
    }
}
