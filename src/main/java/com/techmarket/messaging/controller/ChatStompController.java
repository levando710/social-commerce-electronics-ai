package com.techmarket.messaging.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.messaging.dto.MessagingDtos;
import com.techmarket.messaging.service.MessagingService;
import com.techmarket.messaging.ws.StompUser;
import lombok.extern.slf4j.Slf4j;
import org.springframework.messaging.Message;
import org.springframework.messaging.handler.annotation.MessageExceptionHandler;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.Payload;
import org.springframework.messaging.simp.annotation.SendToUser;
import org.springframework.stereotype.Controller;

import java.security.Principal;
import java.util.LinkedHashMap;
import java.util.Map;

/** WS-01: /app/chat.send, /app/chat.read — gọi cùng service với MSG-04 / MSG-05. */
@Slf4j
@Controller
public class ChatStompController {

    private final MessagingService messagingService;
    private final ObjectMapper mapper;

    public ChatStompController(MessagingService messagingService, ObjectMapper mapper) {
        this.messagingService = messagingService;
        this.mapper = mapper;
    }

    @MessageMapping("/chat.send")
    public void send(@Payload MessagingDtos.SendMessage req, Principal principal) {
        if (req.conversationId() == null) {
            throw BusinessException.validation("conversationId", "Thiếu conversationId");
        }
        messagingService.send(userId(principal), req.conversationId(), req, "ws");
    }

    @MessageMapping("/chat.read")
    public void read(@Payload MessagingDtos.ReadRequest req, Principal principal) {
        if (req.conversationId() == null || req.lastMessageId() == null) {
            throw BusinessException.validation("conversationId", "Thiếu conversationId/lastMessageId");
        }
        messagingService.markRead(userId(principal), req.conversationId(), req.lastMessageId());
    }

    @MessageMapping("/chat.typing")
    public void typing(@Payload MessagingDtos.TypingRequest req, Principal principal) {
        if (req.conversationId() == null) {
            throw BusinessException.validation("conversationId", "Thiếu conversationId");
        }
        messagingService.typing(userId(principal), req.conversationId(), !Boolean.FALSE.equals(req.typing()));
    }

    /** Lỗi nghiệp vụ → /user/queue/errors { code, message, clientMsgId }. */
    @MessageExceptionHandler
    @SendToUser(destinations = "/queue/errors", broadcast = false)
    public Map<String, Object> handle(Exception ex, Message<?> message) {
        ErrorCode code;
        String msg;
        Map<String, Object> extra = Map.of();
        if (ex instanceof BusinessException be) {
            code = be.getCode();
            msg = code.message();
            extra = be.getExtra();
        } else if (ex.getCause() instanceof BusinessException be) {
            code = be.getCode();
            msg = code.message();
            extra = be.getExtra();
        } else if (ex instanceof org.springframework.messaging.converter.MessageConversionException
                || ex instanceof org.springframework.messaging.handler.annotation.support.MethodArgumentNotValidException) {
            code = ErrorCode.VALIDATION_ERROR;
            msg = code.message();
        } else {
            log.error("Lỗi xử lý frame STOMP", ex);
            code = ErrorCode.INTERNAL_ERROR;
            msg = code.message();
        }
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("code", code.name());
        body.put("message", msg);
        body.put("clientMsgId", clientMsgId(message));
        body.putAll(extra);
        return body;
    }

    private String clientMsgId(Message<?> message) {
        try {
            Object payload = message.getPayload();
            byte[] bytes = payload instanceof byte[] b ? b : String.valueOf(payload).getBytes();
            JsonNode node = mapper.readTree(bytes);
            return node.hasNonNull("clientMsgId") ? node.get("clientMsgId").asText() : null;
        } catch (Exception e) {
            return null;
        }
    }

    private static long userId(Principal principal) {
        if (principal instanceof StompUser u) {
            return u.user().id();
        }
        throw new BusinessException(ErrorCode.UNAUTHORIZED);
    }
}
