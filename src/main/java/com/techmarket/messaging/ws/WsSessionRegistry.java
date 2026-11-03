package com.techmarket.messaging.ws;

import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.util.TimeProvider;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.WebSocketSession;

import java.io.IOException;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Theo dõi phiên WebSocket: đóng phiên khi access token hết hạn (quét mỗi 30 giây) hoặc khi Admin khóa user.
 * Cập nhật gauge ws.sessions.active. Đếm số phiên của mỗi user để biết trạng thái hoạt động: số phiên 0 → 1
 * (vào) hoặc 1 → 0 (rời hẳn) thì phát {@link PresenceChanged}.
 */
@Slf4j
@Component
public class WsSessionRegistry {

    private record Entry(WebSocketSession session, Long userId, Instant expiresAt) {
    }

    /** User vừa có phiên đầu tiên (online = true) hoặc vừa đóng phiên cuối cùng (online = false). */
    public record PresenceChanged(long userId, boolean online) {
    }

    private final Map<String, Entry> sessions = new ConcurrentHashMap<>();
    private final Map<Long, Integer> sessionsPerUser = new ConcurrentHashMap<>();
    private final AppMetrics metrics;
    private final TimeProvider time;
    private final ApplicationEventPublisher events;

    public WsSessionRegistry(AppMetrics metrics, TimeProvider time, ApplicationEventPublisher events) {
        this.metrics = metrics;
        this.time = time;
        this.events = events;
    }

    public boolean isOnline(long userId) {
        return sessionsPerUser.getOrDefault(userId, 0) > 0;
    }

    void opened(WebSocketSession session) {
        sessions.put(session.getId(), new Entry(session, null, null));
    }

    /** Gọi khi STOMP CONNECT thành công. */
    public void authenticated(String sessionId, long userId, Instant expiresAt) {
        boolean[] first = {false};
        sessions.computeIfPresent(sessionId, (k, e) -> {
            if (e.userId() == null) {
                metrics.wsConnected();
                first[0] = true;
            }
            return new Entry(e.session(), userId, expiresAt);
        });
        if (first[0] && sessionsPerUser.merge(userId, 1, Integer::sum) == 1) {
            events.publishEvent(new PresenceChanged(userId, true));
        }
    }

    void closed(WebSocketSession session) {
        Entry e = sessions.remove(session.getId());
        if (e != null && e.userId() != null) {
            metrics.wsDisconnected();
            Integer left = sessionsPerUser.computeIfPresent(e.userId(), (k, n) -> n <= 1 ? null : n - 1);
            if (left == null) {
                events.publishEvent(new PresenceChanged(e.userId(), false));
            }
        }
    }

    public Instant expiresAt(String sessionId) {
        Entry e = sessions.get(sessionId);
        return e == null ? null : e.expiresAt();
    }

    /** Khi Admin khóa tài khoản. */
    public void closeUser(long userId) {
        sessions.values().stream().filter(e -> e.userId() != null && e.userId() == userId)
                .forEach(e -> close(e.session(), CloseStatus.POLICY_VIOLATION));
    }

    @Scheduled(fixedDelay = 30_000L)
    public void closeExpired() {
        Instant now = time.now();
        sessions.values().stream().filter(e -> e.expiresAt() != null && e.expiresAt().isBefore(now))
                .forEach(e -> close(e.session(), CloseStatus.POLICY_VIOLATION.withReason("TOKEN_EXPIRED")));
    }

    private static void close(WebSocketSession s, CloseStatus status) {
        try {
            if (s.isOpen()) {
                s.close(status);
            }
        } catch (IOException e) {
            log.debug("Đóng phiên WS lỗi: {}", e.getMessage());
        }
    }
}
