package com.techmarket.admin.service;

import com.techmarket.messaging.service.MessagingService;
import com.techmarket.upload.service.UploadService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/** Dọn upload mồ côi (mục 11) và nội dung tin nhắn tự hủy. Job tài khoản ở AuthJobs, thông báo ở NotificationJobs. */
@Slf4j
@Component
public class MaintenanceJobs {

    private final UploadService uploadService;
    private final MessagingService messagingService;

    public MaintenanceJobs(UploadService uploadService, MessagingService messagingService) {
        this.uploadService = uploadService;
        this.messagingService = messagingService;
    }

    /** Tin nhắn tự hủy: xóa hẳn nội dung khỏi DB khi hết hạn (client đã ẩn ngay lúc hết giờ). */
    @Scheduled(fixedDelay = 60_000L, initialDelay = 30_000L)
    public void purgeExpiredMessages() {
        int n = messagingService.purgeExpiredContent();
        if (n > 0) {
            log.info("Đã xóa nội dung {} tin nhắn tự hủy", n);
        }
    }

    @Scheduled(cron = "0 0 4 * * *", zone = "Asia/Ho_Chi_Minh")
    public void purgeOrphanUploads() {
        int n = uploadService.purgeOrphans();
        if (n > 0) {
            log.info("Đã xóa {} file upload mồ côi", n);
        }
    }
}
