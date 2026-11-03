package com.techmarket.messaging.service;

import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.messaging.ws.WsSessionRegistry;
import com.techmarket.social.service.BlockService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Trạng thái hoạt động: "đang hoạt động" = có ít nhất một phiên WebSocket mở; "hoạt động X phút trước"
 * = users.last_seen_at (cập nhật khi vào / rời). Người có quan hệ chặn luôn thấy nhau là không hoạt động.
 */
@Slf4j
@Service
public class PresenceService {

    public record Presence(long userId, boolean online, Instant lastSeenAt) {
    }

    private static final int MAX_IDS = 100;

    private final NamedParameterJdbcTemplate jdbc;
    private final WsSessionRegistry registry;
    private final BlockService blockService;
    private final RealtimePublisher realtime;
    private final TimeProvider time;

    public PresenceService(NamedParameterJdbcTemplate jdbc, WsSessionRegistry registry, BlockService blockService,
                           RealtimePublisher realtime, TimeProvider time) {
        this.jdbc = jdbc;
        this.registry = registry;
        this.blockService = blockService;
        this.realtime = realtime;
        this.time = time;
    }

    /**
     * Vào / rời: ghi last_seen_at rồi đẩy /user/queue/presence cho người liên quan đang online
     * (theo dõi / được theo dõi / từng nhắn tin), trừ người có quan hệ chặn. Chạy nền, lỗi chỉ log.
     */
    @Async
    @EventListener
    public void onPresenceChanged(WsSessionRegistry.PresenceChanged e) {
        try {
            Instant now = time.now();
            MapSqlParameterSource p = new MapSqlParameterSource("u", e.userId()).addValue("now", Jdbc.ts(now));
            jdbc.update("UPDATE users SET last_seen_at = :now WHERE id = :u", p);
            List<Long> recipients = jdbc.queryForList("""
                    SELECT following_id FROM follows WHERE follower_id = :u
                    UNION SELECT follower_id FROM follows WHERE following_id = :u
                    UNION SELECT CASE WHEN user1_id = :u THEN user2_id ELSE user1_id END
                          FROM conversations WHERE user1_id = :u OR user2_id = :u
                    EXCEPT SELECT blocked_id FROM user_blocks WHERE blocker_id = :u
                    EXCEPT SELECT blocker_id FROM user_blocks WHERE blocked_id = :u""", p, Long.class);
            Presence payload = new Presence(e.userId(), e.online(), now);
            recipients.stream().filter(registry::isOnline)
                    .forEach(r -> realtime.toUser(r, "/queue/presence", payload));
        } catch (RuntimeException ex) {
            log.warn("Không cập nhật được trạng thái hoạt động: {}", ex.getMessage());
        }
    }

    /** Trạng thái của nhiều người (tối đa 100 id), theo thứ tự id gửi lên; id không tồn tại bị bỏ qua. */
    @Transactional(readOnly = true)
    public List<Presence> presence(long viewerId, List<Long> ids) {
        Set<Long> distinct = new LinkedHashSet<>(ids == null ? List.of() : ids);
        if (distinct.size() > MAX_IDS) {
            throw BusinessException.validation("ids", "Tối đa " + MAX_IDS + " người dùng mỗi lần");
        }
        if (distinct.isEmpty()) {
            return List.of();
        }
        Set<Long> blocked = blockService.blockedIdsOf(viewerId);
        Map<Long, Instant> lastSeen = new HashMap<>();
        jdbc.query("SELECT id, last_seen_at FROM users WHERE id = ANY(:ids) AND deleted_at IS NULL",
                new MapSqlParameterSource().addValue("ids", SqlArrays.bigint(distinct), SqlArrays.arrayType()),
                rs -> {
                    lastSeen.put(rs.getLong("id"), Jdbc.instant(rs, "last_seen_at"));
                });
        List<Presence> result = new ArrayList<>();
        for (Long id : distinct) {
            if (!lastSeen.containsKey(id)) {
                continue;
            }
            result.add(blocked.contains(id)
                    ? new Presence(id, false, null)
                    : new Presence(id, registry.isOnline(id), lastSeen.get(id)));
        }
        return result;
    }
}
