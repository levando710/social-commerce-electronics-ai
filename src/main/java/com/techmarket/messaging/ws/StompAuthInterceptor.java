package com.techmarket.messaging.ws;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.security.AccountStatusChecker;
import com.techmarket.common.security.JwtService;
import com.techmarket.common.util.TimeProvider;
import org.springframework.http.HttpHeaders;
import org.springframework.messaging.Message;
import org.springframework.messaging.MessageChannel;
import org.springframework.messaging.MessagingException;
import org.springframework.messaging.simp.stomp.StompCommand;
import org.springframework.messaging.simp.stomp.StompHeaderAccessor;
import org.springframework.messaging.support.ChannelInterceptor;
import org.springframework.messaging.support.MessageHeaderAccessor;
import org.springframework.stereotype.Component;

import java.time.Instant;

/**
 * CONNECT: đọc "Authorization: Bearer ..." — token sai/hết hạn/user LOCKED → từ chối (frame ERROR).
 * Frame SEND/SUBSCRIBE sau khi token hết hạn cũng bị từ chối.
 */
@Component
public class StompAuthInterceptor implements ChannelInterceptor {

    private final JwtService jwtService;
    private final AccountStatusChecker statusChecker;
    private final WsSessionRegistry registry;
    private final TimeProvider time;

    public StompAuthInterceptor(JwtService jwtService, AccountStatusChecker statusChecker, WsSessionRegistry registry,
                                TimeProvider time) {
        this.jwtService = jwtService;
        this.statusChecker = statusChecker;
        this.registry = registry;
        this.time = time;
    }

    @Override
    public Message<?> preSend(Message<?> message, MessageChannel channel) {
        StompHeaderAccessor acc = MessageHeaderAccessor.getAccessor(message, StompHeaderAccessor.class);
        if (acc == null || acc.getCommand() == null) {
            return message;
        }
        if (acc.getCommand() == StompCommand.CONNECT) {
            String header = acc.getFirstNativeHeader(HttpHeaders.AUTHORIZATION);
            if (header == null || !header.regionMatches(true, 0, "Bearer ", 0, 7)) {
                throw new MessagingException("UNAUTHORIZED");
            }
            try {
                JwtService.ParsedToken parsed = jwtService.parse(header.substring(7).trim());
                statusChecker.check(parsed.user().id());
                acc.setUser(new StompUser(parsed.user()));
                registry.authenticated(acc.getSessionId(), parsed.user().id(), parsed.expiresAt());
            } catch (BusinessException e) {
                throw new MessagingException(e.getCode().name());
            }
        } else if (acc.getCommand() == StompCommand.SEND || acc.getCommand() == StompCommand.SUBSCRIBE) {
            Instant exp = registry.expiresAt(acc.getSessionId());
            if (exp != null && exp.isBefore(time.now())) {
                throw new MessagingException("TOKEN_EXPIRED");
            }
        }
        return message;
    }
}
