package com.techmarket.notification.service;

import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.common.util.JsonUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.messaging.service.RealtimePublisher;
import com.techmarket.notification.dto.NotificationDtos;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.social.service.BlockService;
import com.techmarket.user.dto.UserSummary;
import lombok.extern.slf4j.Slf4j;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Set;

/** Mục 7.14 — tạo thông báo sau commit, NTF-01..04, dọn dữ liệu cũ. */
@Slf4j
@Service
public class NotificationService {

    /** Lọc thông báo có actor bị chặn hai chiều, đã xóa hoặc LOCKED. */
    private static final String VISIBLE = """
             n.recipient_id = :me AND (n.actor_id IS NULL OR (a.deleted_at IS NULL AND a.status <> 'LOCKED'
               AND n.actor_id <> ALL(:blocked))) """;

    private final NamedParameterJdbcTemplate jdbc;
    private final BlockService blockService;
    private final RealtimePublisher realtime;
    private final AppMetrics metrics;
    private final JsonUtil json;
    private final TimeProvider time;
    private final RowMapper<NotificationDtos.Item> mapper;

    public NotificationService(NamedParameterJdbcTemplate jdbc, BlockService blockService, RealtimePublisher realtime,
                               AppMetrics metrics, JsonUtil json, TimeProvider time) {
        this.jdbc = jdbc;
        this.blockService = blockService;
        this.realtime = realtime;
        this.metrics = metrics;
        this.json = json;
        this.time = time;
        this.mapper = (rs, i) -> new NotificationDtos.Item(rs.getLong("id"), rs.getString("type"),
                UserSummary.map(rs, "a_"), rs.getString("target_type"), Jdbc.longOrNull(rs, "target_id"),
                json.readMap(rs.getString("data")), rs.getTimestamp("read_at") != null,
                Jdbc.instant(rs, "created_at"));
    }

    /**
     * Lắng nghe sau commit, chạy bất đồng bộ trong transaction riêng. Mọi lỗi chỉ log — không làm hỏng
     * nghiệp vụ gốc (đã commit).
     */
    @Async
    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void onEvent(NotificationEvent e) {
        try {
            create(e);
        } catch (RuntimeException ex) {
            log.warn("Không tạo được thông báo {}: {}", e.type(), ex.getMessage());
        }
    }

    private void create(NotificationEvent e) {
        if (e.actorId() != null && e.actorId() == e.recipientId()) {
            return;
        }
        Boolean active = jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM users WHERE id = :id AND status = 'ACTIVE' AND deleted_at IS NULL)""",
                new MapSqlParameterSource("id", e.recipientId()), Boolean.class);
        if (!Boolean.TRUE.equals(active)) {
            return;
        }
        if (e.actorId() != null && blockService.isBlockedEitherWay(e.actorId(), e.recipientId())) {
            return;
        }
        Instant now = time.now();
        MapSqlParameterSource p = new MapSqlParameterSource("r", e.recipientId()).addValue("type", e.type())
                .addValue("actor", e.actorId()).addValue("tt", e.targetType()).addValue("tid", e.targetId())
                .addValue("data", json.write(e.data() == null ? java.util.Map.of() : e.data()))
                .addValue("now", Jdbc.ts(now)).addValue("since", Jdbc.ts(now.minus(Duration.ofHours(1))));
        // Chống trùng: cùng (recipient, type, actor, target) chưa đọc trong 1 giờ → cập nhật thay vì tạo mới
        List<Long> updated = jdbc.queryForList("""
                UPDATE notifications SET created_at = :now, data = CAST(:data AS jsonb)
                WHERE id = (SELECT id FROM notifications
                            WHERE recipient_id = :r AND type = :type AND actor_id IS NOT DISTINCT FROM :actor
                              AND target_type IS NOT DISTINCT FROM :tt AND target_id IS NOT DISTINCT FROM :tid
                              AND read_at IS NULL AND created_at > :since
                            ORDER BY id DESC LIMIT 1)
                RETURNING id""", p, Long.class);
        long id;
        if (updated.isEmpty()) {
            id = jdbc.queryForObject("""
                    INSERT INTO notifications (recipient_id, type, actor_id, target_type, target_id, data, created_at)
                    VALUES (:r, :type, :actor, :tt, :tid, CAST(:data AS jsonb), :now) RETURNING id""", p, Long.class);
            metrics.notificationCreated(e.type());
        } else {
            id = updated.get(0);
        }
        NotificationDtos.Item item = jdbc.queryForObject("SELECT n.*, " + UserSummary.columns("a", "a_")
                + " FROM notifications n LEFT JOIN users a ON a.id = n.actor_id WHERE n.id = :id",
                new MapSqlParameterSource("id", id), mapper);
        realtime.toUser(e.recipientId(), "/queue/notifications", item);
        realtime.toUser(e.recipientId(), "/queue/notification-count", unreadCount(e.recipientId()));
    }

    /** NTF-01: cursor như bảng tin. */
    @Transactional(readOnly = true)
    public CursorResponse<NotificationDtos.Item> list(long me, boolean unreadOnly, String cursor, Integer size) {
        int limit = PageQuery.clampSize(size, PageQuery.DEFAULT_SIZE);
        CursorCodec.Cursor c = CursorCodec.decode(cursor);
        MapSqlParameterSource p = params(me).addValue("limit", limit + 1);
        StringBuilder sql = new StringBuilder("SELECT n.*, " + UserSummary.columns("a", "a_")
                + " FROM notifications n LEFT JOIN users a ON a.id = n.actor_id WHERE " + VISIBLE);
        if (unreadOnly) {
            sql.append(" AND n.read_at IS NULL");
        }
        if (c != null) {
            sql.append(" AND (n.created_at, n.id) < (:cTs, :cId)");
            p.addValue("cTs", Jdbc.ts(c.createdAt())).addValue("cId", c.id());
        }
        sql.append(" ORDER BY n.created_at DESC, n.id DESC LIMIT :limit");
        List<NotificationDtos.Item> rows = jdbc.query(sql.toString(), p, mapper);
        String next = null;
        if (rows.size() > limit) {
            rows = rows.subList(0, limit);
            NotificationDtos.Item last = rows.get(limit - 1);
            next = CursorCodec.encode(last.createdAt(), last.id());
        }
        return new CursorResponse<>(rows, next);
    }

    /** NTF-02. */
    @Transactional(readOnly = true)
    public NotificationDtos.Count unreadCount(long me) {
        Long n = jdbc.queryForObject("SELECT count(*) FROM notifications n LEFT JOIN users a ON a.id = n.actor_id"
                + " WHERE " + VISIBLE + " AND n.read_at IS NULL", params(me), Long.class);
        return new NotificationDtos.Count(n == null ? 0 : n);
    }

    /** NTF-03: idempotent; không phải của mình → 404. */
    @Transactional
    public void markRead(long me, long id) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", id).addValue("me", me)
                .addValue("now", Jdbc.ts(time.now()));
        Boolean mine = jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM notifications WHERE id = :id AND recipient_id = :me)", p, Boolean.class);
        if (!Boolean.TRUE.equals(mine)) {
            throw new BusinessException(ErrorCode.NOTIFICATION_NOT_FOUND);
        }
        jdbc.update("UPDATE notifications SET read_at = :now WHERE id = :id AND read_at IS NULL", p);
        realtime.toUser(me, "/queue/notification-count", unreadCount(me));
    }

    /** NTF-04. */
    @Transactional
    public void markAllRead(long me) {
        jdbc.update("UPDATE notifications SET read_at = :now WHERE recipient_id = :me AND read_at IS NULL",
                new MapSqlParameterSource("me", me).addValue("now", Jdbc.ts(time.now())));
        realtime.toUser(me, "/queue/notification-count", new NotificationDtos.Count(0));
    }

    /** Job 03:30: xóa thông báo cũ hơn thời gian lưu, theo lô 5.000 dòng. */
    public int purgeOld(Duration retention) {
        Instant before = time.now().minus(retention);
        int total = 0;
        int n;
        do {
            n = jdbc.update("""
                    DELETE FROM notifications WHERE id IN (
                      SELECT id FROM notifications WHERE created_at < :before LIMIT 5000)""",
                    new MapSqlParameterSource("before", Jdbc.ts(before)));
            total += n;
        } while (n == 5000);
        return total;
    }

    private MapSqlParameterSource params(long me) {
        Set<Long> blocked = blockService.blockedIdsOf(me);
        return new MapSqlParameterSource("me", me)
                .addValue("blocked", SqlArrays.bigint(blocked), SqlArrays.arrayType());
    }
}
