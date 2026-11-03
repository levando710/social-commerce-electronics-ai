package com.techmarket.notification.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.notification.dto.NotificationDtos;
import com.techmarket.notification.service.NotificationService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Notifications")
@RestController
@RequestMapping("/api/v1/notifications")
public class NotificationController {

    private final NotificationService notificationService;

    public NotificationController(NotificationService notificationService) {
        this.notificationService = notificationService;
    }

    @Operation(summary = "NTF-01 Danh sách thông báo")
    @GetMapping
    public ApiResponse<CursorResponse<NotificationDtos.Item>> list(@CurrentUser AuthUser user,
                                                                   @RequestParam(defaultValue = "false") boolean unreadOnly,
                                                                   @RequestParam(required = false) String cursor,
                                                                   @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(notificationService.list(user.id(), unreadOnly, cursor, size));
    }

    @Operation(summary = "NTF-02 Số thông báo chưa đọc")
    @GetMapping("/unread-count")
    public ApiResponse<NotificationDtos.Count> count(@CurrentUser AuthUser user) {
        return ApiResponse.ok(notificationService.unreadCount(user.id()));
    }

    @Operation(summary = "NTF-04 Đánh dấu đã đọc toàn bộ")
    @PatchMapping("/read-all")
    public ResponseEntity<Void> readAll(@CurrentUser AuthUser user) {
        notificationService.markAllRead(user.id());
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "NTF-03 Đánh dấu đã đọc", description = "404 NOTIFICATION_NOT_FOUND")
    @PatchMapping("/{id}/read")
    public ResponseEntity<Void> read(@CurrentUser AuthUser user, @PathVariable long id) {
        notificationService.markRead(user.id(), id);
        return ResponseEntity.noContent().build();
    }
}
