package com.techmarket.messaging.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.messaging.dto.MessagingDtos;
import com.techmarket.messaging.service.MessagingService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Messaging")
@RestController
@RequestMapping("/api/v1/conversations")
public class ConversationController {

    private final MessagingService messagingService;

    public ConversationController(MessagingService messagingService) {
        this.messagingService = messagingService;
    }

    @Operation(summary = "MSG-01 Mở hội thoại", description = "400 CANNOT_CHAT_SELF, 403 BLOCKED_RELATIONSHIP")
    @PostMapping
    public ApiResponse<MessagingDtos.ConversationRef> open(@CurrentUser AuthUser user,
                                                           @Valid @RequestBody MessagingDtos.OpenConversation req) {
        return ApiResponse.ok(messagingService.open(user.id(), req));
    }

    @Operation(summary = "MSG-02 Danh sách hội thoại")
    @GetMapping
    public ApiResponse<PageResponse<MessagingDtos.ConversationItem>> list(@CurrentUser AuthUser user,
                                                                          @RequestParam(required = false) Integer page,
                                                                          @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(messagingService.list(user.id(), PageQuery.of(page, size)));
    }

    @Operation(summary = "MSG-06 Tổng tin chưa đọc")
    @GetMapping("/unread-count")
    public ApiResponse<MessagingDtos.UnreadCount> unread(@CurrentUser AuthUser user) {
        return ApiResponse.ok(messagingService.unreadCount(user.id()));
    }

    @Operation(summary = "MSG-03 Tin nhắn", description = "403 NOT_PARTICIPANT, 404 CONVERSATION_NOT_FOUND")
    @GetMapping("/{id}/messages")
    public ApiResponse<MessagingDtos.MessagePage> messages(@CurrentUser AuthUser user, @PathVariable long id,
                                                           @RequestParam(required = false) Long beforeId,
                                                           @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(messagingService.messages(user.id(), id, beforeId, size));
    }

    @Operation(summary = "MSG-04 Gửi tin (REST dự phòng)", description = "403 BLOCKED_RELATIONSHIP/NOT_PARTICIPANT")
    @PostMapping("/{id}/messages")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<MessagingDtos.Message> send(@CurrentUser AuthUser user, @PathVariable long id,
                                                   @RequestBody MessagingDtos.SendMessage req) {
        return ApiResponse.ok(messagingService.send(user.id(), id, req, "rest"));
    }

    @Operation(summary = "MSG-05 Đánh dấu đã đọc")
    @PatchMapping("/{id}/read")
    public ResponseEntity<Void> read(@CurrentUser AuthUser user, @PathVariable long id,
                                     @Valid @RequestBody MessagingDtos.ReadRequest req) {
        messagingService.markRead(user.id(), id, req.lastMessageId());
        return ResponseEntity.noContent().build();
    }
}
