package com.techmarket.admin.service;

import com.techmarket.admin.dto.AdminDtos;
import com.techmarket.comment.entity.Comment;
import com.techmarket.comment.repository.CommentRepository;
import com.techmarket.comment.service.CommentService;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.messaging.dto.MessagingDtos;
import com.techmarket.messaging.service.RealtimeEvents;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.notification.event.NotificationType;
import com.techmarket.group.service.GroupPostAccessChangedEvent;
import com.techmarket.post.service.PostChangedEvent;
import com.techmarket.report.model.ReportAction;
import com.techmarket.report.model.ReportStatus;
import com.techmarket.report.model.ReportTargetType;
import com.techmarket.report.service.ReportService;
import com.techmarket.user.dto.UserSummary;
import com.techmarket.user.entity.UserLockHistory;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** ADM-04..06 + khóa nhóm thủ công. */
@Service
@RequiredArgsConstructor
public class AdminReportService {

    private record ReportRow(long id, long reporterId, String targetType, long targetId, String reason,
                             String status) {
    }

    private final NamedParameterJdbcTemplate jdbc;
    private final ReportTargetSummaries targetSummaries;
    private final AdminAuditService audit;
    private final AdminUserService adminUserService;
    private final CommentRepository commentRepository;
    private final CommentService commentService;
    private final ApplicationEventPublisher events;
    private final AppMetrics metrics;
    private final TimeProvider time;

    /** ADM-04. */
    @Transactional(readOnly = true)
    public PageResponse<AdminDtos.ReportRow> list(String status, String targetType, String reason, PageQuery page) {
        String st = status == null || status.isBlank() ? ReportStatus.PENDING.name() : status;
        StringBuilder where = new StringBuilder(" WHERE r.status = :st");
        MapSqlParameterSource p = new MapSqlParameterSource("st", st).addValue("limit", page.size())
                .addValue("offset", page.offset());
        if (targetType != null && !targetType.isBlank()) {
            where.append(" AND r.target_type = :tt");
            p.addValue("tt", targetType);
        }
        if (reason != null && !reason.isBlank()) {
            where.append(" AND r.reason = :reason");
            p.addValue("reason", reason);
        }
        List<AdminDtos.ReportRow> items = jdbc.query("SELECT r.*, " + UserSummary.columns("u", "u_")
                        + ", (SELECT count(*) FROM report_images i WHERE i.report_id = r.id) AS img_count"
                        + " FROM reports r JOIN users u ON u.id = r.reporter_id" + where
                        + " ORDER BY r.created_at DESC, r.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new AdminDtos.ReportRow(rs.getLong("id"), UserSummary.map(rs, "u_"),
                        rs.getString("target_type"), rs.getLong("target_id"), rs.getString("reason"),
                        rs.getString("status"), rs.getInt("img_count"), Jdbc.instant(rs, "created_at")));
        Long total = jdbc.queryForObject("SELECT count(*) FROM reports r" + where, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** ADM-05. Báo cáo MESSAGE: kèm ±5 tin ngữ cảnh và ghi audit REPORTED_MESSAGES_VIEWED. */
    @Transactional
    public AdminDtos.ReportDetail detail(long id) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", id);
        List<AdminDtos.ReportDetail> rows = jdbc.query("SELECT r.*, " + UserSummary.columns("u", "u_") + ", "
                + UserSummary.columns("h", "h_") + """
                , ARRAY(SELECT url FROM report_images i WHERE i.report_id = r.id ORDER BY sort_order) AS imgs
                , (SELECT count(*) FROM reports o WHERE o.target_type = r.target_type AND o.target_id = r.target_id
                     AND o.id <> r.id) AS others
                FROM reports r JOIN users u ON u.id = r.reporter_id LEFT JOIN users h ON h.id = r.handled_by
                WHERE r.id = :id""", p, (rs, i) -> new AdminDtos.ReportDetail(rs.getLong("id"),
                UserSummary.map(rs, "u_"), rs.getString("reason"), rs.getString("description"),
                ReportService.textArray(rs.getArray("imgs")), rs.getString("target_type"),
                Map.of("id", rs.getLong("target_id")), rs.getLong("others"), rs.getString("status"),
                rs.getString("action_taken"), UserSummary.map(rs, "h_"), rs.getString("handled_note"),
                Jdbc.instant(rs, "handled_at"), Jdbc.instant(rs, "created_at")));
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.REPORT_NOT_FOUND);
        }
        AdminDtos.ReportDetail d = rows.get(0);
        long targetId = ((Number) d.target().get("id")).longValue();
        Map<String, Object> target = targetSummaries.summary(ReportTargetType.valueOf(d.targetType()), targetId);
        if ("MESSAGE".equals(d.targetType())) {
            audit.log("REPORTED_MESSAGES_VIEWED", "MESSAGE", targetId, null, Map.of("reportId", id), null);
        }
        return new AdminDtos.ReportDetail(d.id(), d.reporter(), d.reason(), d.description(), d.imageUrls(),
                d.targetType(), target, d.otherReportsOnTarget(), d.status(), d.actionTaken(), d.handledBy(),
                d.handledNote(), d.handledAt(), d.createdAt());
    }

    /** ADM-06 resolve. */
    @Transactional
    public AdminDtos.HandleResult resolve(long adminId, long reportId, AdminDtos.ResolveRequest req) {
        ReportRow r = lockPending(reportId);
        ReportAction action = ReportAction.valueOf(req.action());
        if (!ReportTargetType.valueOf(r.targetType()).allows(action)) {
            throw new BusinessException(ErrorCode.ACTION_NOT_VALID_FOR_TARGET);
        }
        execute(adminId, r, action, req);
        return close(adminId, r, ReportStatus.RESOLVED, action, req.note());
    }

    /** ADM-06 reject. */
    @Transactional
    public AdminDtos.HandleResult reject(long adminId, long reportId, String note) {
        ReportRow r = lockPending(reportId);
        return close(adminId, r, ReportStatus.REJECTED, ReportAction.NONE, note);
    }

    /** PATCH /admin/groups/{id}/lock (Q9). */
    @Transactional
    public AdminDtos.GroupLockResult lockGroup(long groupId, boolean locked, String note) {
        List<Map<String, Object>> g = jdbc.queryForList(
                "SELECT status, name, owner_id FROM groups WHERE id = :id AND deleted_at IS NULL FOR UPDATE",
                new MapSqlParameterSource("id", groupId));
        if (g.isEmpty()) {
            throw new BusinessException(ErrorCode.GROUP_NOT_FOUND);
        }
        String newStatus = locked ? "LOCKED" : "ACTIVE";
        String old = (String) g.get(0).get("status");
        if (!old.equals(newStatus)) {
            setGroupStatus(groupId, newStatus, (String) g.get(0).get("name"),
                    ((Number) g.get(0).get("owner_id")).longValue(), old, note);
        }
        return new AdminDtos.GroupLockResult(groupId, newStatus);
    }

    private void execute(long adminId, ReportRow r, ReportAction action, AdminDtos.ResolveRequest req) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", r.targetId()).addValue("now", Jdbc.ts(time.now()))
                .addValue("admin", adminId);
        switch (action) {
            case NONE -> {
            }
            case HIDE_POST -> {
                Map<String, Object> post = one("SELECT author_id, title, status FROM posts WHERE id = :id", p);
                jdbc.update("UPDATE posts SET status = 'REMOVED', updated_at = :now WHERE id = :id", p);
                audit.log("POST_HIDDEN", "POST", r.targetId(), Map.of("status", post.get("status")),
                        Map.of("status", "REMOVED"), req.note());
                events.publishEvent(new PostChangedEvent(r.targetId(), PostChangedEvent.Type.STATUS_CHANGED));
                events.publishEvent(new NotificationEvent(((Number) post.get("author_id")).longValue(),
                        NotificationType.POST_REMOVED_BY_ADMIN, null, "POST", r.targetId(),
                        Map.of("postTitle", post.get("title"), "reason", r.reason())));
            }
            case DELETE_COMMENT -> {
                Comment c = commentRepository.findById(r.targetId())
                        .orElseThrow(() -> new BusinessException(ErrorCode.TARGET_NOT_FOUND));
                if (c.getDeletedAt() == null) {
                    commentService.softDelete(c);
                }
                audit.log("COMMENT_DELETED", "COMMENT", c.getId(), Map.of("deleted", false), Map.of("deleted", true),
                        req.note());
                Map<String, Object> data = new HashMap<>();
                data.put("commentExcerpt", NotificationEvent.excerpt(c.getContent()));
                data.put("reason", r.reason());
                events.publishEvent(new NotificationEvent(c.getUserId(), NotificationType.COMMENT_REMOVED_BY_ADMIN,
                        null, "POST", c.getPostId(), data));
            }
            case DELETE_MESSAGE -> {
                Map<String, Object> m = one("""
                        SELECT m.conversation_id, c.user1_id, c.user2_id FROM messages m
                        JOIN conversations c ON c.id = m.conversation_id WHERE m.id = :id""", p);
                jdbc.update("""
                        UPDATE messages SET removed_at = :now, removed_by = :admin
                        WHERE id = :id AND removed_at IS NULL""", p);
                audit.log("MESSAGE_REMOVED", "MESSAGE", r.targetId(), Map.of("removed", false),
                        Map.of("removed", true), req.note());
                long conv = ((Number) m.get("conversation_id")).longValue();
                events.publishEvent(new RealtimeEvents.MessageRemoved(
                        new MessagingDtos.MessageRemoved(conv, r.targetId(), true),
                        ((Number) m.get("user1_id")).longValue(), ((Number) m.get("user2_id")).longValue()));
            }
            case LOCK_USER -> {
                long userId = switch (ReportTargetType.valueOf(r.targetType())) {
                    case POST -> ((Number) one("SELECT author_id AS u FROM posts WHERE id = :id", p).get("u")).longValue();
                    case COMMENT -> ((Number) one("SELECT user_id AS u FROM comments WHERE id = :id", p).get("u")).longValue();
                    case MESSAGE -> ((Number) one("SELECT sender_id AS u FROM messages WHERE id = :id", p).get("u")).longValue();
                    default -> r.targetId();
                };
                String reason = req.note() == null || req.note().isBlank() ? r.reason() : req.note();
                adminUserService.lock(adminId, userId, reason, req.lockedUntil(), UserLockHistory.SOURCE_REPORT, r.id());
            }
            case LOCK_GROUP -> {
                Map<String, Object> g = one("SELECT status, name, owner_id FROM groups WHERE id = :id", p);
                if (!"LOCKED".equals(g.get("status"))) {
                    setGroupStatus(r.targetId(), "LOCKED", (String) g.get("name"),
                            ((Number) g.get("owner_id")).longValue(), (String) g.get("status"), req.note());
                }
            }
        }
    }

    /** Đóng báo cáo + mọi báo cáo PENDING khác cùng đối tượng; audit 1 bản ghi; thông báo cho người báo cáo. */
    private AdminDtos.HandleResult close(long adminId, ReportRow r, ReportStatus status, ReportAction action,
                                         String note) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", r.id()).addValue("st", status.name())
                .addValue("action", action.name()).addValue("by", adminId).addValue("note", note)
                .addValue("now", Jdbc.ts(time.now())).addValue("tt", r.targetType()).addValue("tid", r.targetId());
        List<Map<String, Object>> closed = jdbc.queryForList("""
                UPDATE reports SET status = :st, action_taken = :action, handled_by = :by, handled_note = :note,
                  handled_at = :now
                WHERE id = :id OR (target_type = :tt AND target_id = :tid AND status = 'PENDING')
                RETURNING id, reporter_id""", p);
        List<Long> others = new ArrayList<>();
        for (Map<String, Object> row : closed) {
            long id = ((Number) row.get("id")).longValue();
            if (id != r.id()) {
                others.add(id);
            }
            events.publishEvent(new NotificationEvent(((Number) row.get("reporter_id")).longValue(),
                    NotificationType.REPORT_HANDLED, null, "REPORT", id,
                    Map.of("status", status.name(), "targetType", r.targetType())));
        }
        Map<String, Object> after = new LinkedHashMap<>();
        after.put("status", status);
        after.put("actionTaken", action.name());
        after.put("closedReportIds", others);
        audit.log(status == ReportStatus.RESOLVED ? "REPORT_RESOLVED" : "REPORT_REJECTED", "REPORT", r.id(),
                Map.of("status", ReportStatus.PENDING.name()), after, note);
        metrics.reportHandled(action.name());
        return new AdminDtos.HandleResult(r.id(), status.name(), action.name());
    }

    /** SELECT ... FOR UPDATE để hai Admin không xử lý cùng lúc. */
    private ReportRow lockPending(long reportId) {
        List<ReportRow> rows = jdbc.query("SELECT * FROM reports WHERE id = :id FOR UPDATE",
                new MapSqlParameterSource("id", reportId),
                (rs, i) -> new ReportRow(rs.getLong("id"), rs.getLong("reporter_id"), rs.getString("target_type"),
                        rs.getLong("target_id"), rs.getString("reason"), rs.getString("status")));
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.REPORT_NOT_FOUND);
        }
        if (!ReportStatus.PENDING.name().equals(rows.get(0).status())) {
            throw new BusinessException(ErrorCode.REPORT_ALREADY_HANDLED);
        }
        return rows.get(0);
    }

    private void setGroupStatus(long groupId, String status, String name, long ownerId, String old, String note) {
        jdbc.update("UPDATE groups SET status = :st, updated_at = :now WHERE id = :id",
                new MapSqlParameterSource("st", status).addValue("id", groupId).addValue("now", Jdbc.ts(time.now())));
        events.publishEvent(new GroupPostAccessChangedEvent(groupId));
        boolean locked = "LOCKED".equals(status);
        audit.log(locked ? "GROUP_LOCKED" : "GROUP_UNLOCKED", "GROUP", groupId, Map.of("status", old),
                Map.of("status", status), note);
        events.publishEvent(new NotificationEvent(ownerId, locked ? NotificationType.GROUP_LOCKED
                : NotificationType.GROUP_UNLOCKED, null, "GROUP", groupId, Map.of("groupName", name)));
    }

    private Map<String, Object> one(String sql, MapSqlParameterSource p) {
        List<Map<String, Object>> rows = jdbc.queryForList(sql, p);
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.TARGET_NOT_FOUND);
        }
        return rows.get(0);
    }
}
