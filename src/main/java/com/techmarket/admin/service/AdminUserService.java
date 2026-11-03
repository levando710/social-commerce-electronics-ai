package com.techmarket.admin.service;

import com.techmarket.admin.dto.AdminDtos;
import com.techmarket.auth.entity.RevokeReason;
import com.techmarket.auth.service.TokenService;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.SlugUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.messaging.ws.WsSessionRegistry;
import com.techmarket.user.dto.UserSummary;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserLockHistory;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserLockHistoryRepository;
import com.techmarket.user.repository.UserRepository;
import com.techmarket.user.service.UserStatusCache;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.Instant;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** ADM-01..03 và logic khóa dùng chung cho ADM-06 LOCK_USER. */
@Service
public class AdminUserService {

    /** Số báo cáo NHẬN ĐƯỢC (Q20): về user, bài hoặc bình luận của user. */
    private static final String REPORTS_RECEIVED = """
            (SELECT count(*) FROM reports r WHERE (r.target_type = 'USER' AND r.target_id = u.id)
               OR (r.target_type = 'POST' AND r.target_id IN (SELECT id FROM posts WHERE author_id = u.id))
               OR (r.target_type = 'COMMENT' AND r.target_id IN (SELECT id FROM comments WHERE user_id = u.id)))""";

    private final UserRepository userRepository;
    private final UserLockHistoryRepository historyRepository;
    private final UserStatusCache statusCache;
    private final TokenService tokenService;
    private final WsSessionRegistry wsRegistry;
    private final AdminAuditService audit;
    private final NamedParameterJdbcTemplate jdbc;
    private final TimeProvider time;

    public AdminUserService(UserRepository userRepository, UserLockHistoryRepository historyRepository,
                            UserStatusCache statusCache, TokenService tokenService, WsSessionRegistry wsRegistry,
                            AdminAuditService audit, NamedParameterJdbcTemplate jdbc, TimeProvider time) {
        this.userRepository = userRepository;
        this.historyRepository = historyRepository;
        this.statusCache = statusCache;
        this.tokenService = tokenService;
        this.wsRegistry = wsRegistry;
        this.audit = audit;
        this.jdbc = jdbc;
        this.time = time;
    }

    /** ADM-01. */
    @Transactional(readOnly = true)
    public PageResponse<AdminDtos.UserRow> list(String q, UserStatus status, UserRole role, PageQuery page) {
        StringBuilder where = new StringBuilder(" WHERE u.deleted_at IS NULL");
        MapSqlParameterSource p = new MapSqlParameterSource("limit", page.size()).addValue("offset", page.offset());
        if (q != null && !q.isBlank()) {
            where.append(" AND (u.email ILIKE :q OR unaccent_immutable(u.full_name) ILIKE unaccent_immutable(:q))");
            p.addValue("q", "%" + SlugUtil.likeEscape(q.trim()) + "%");
        }
        if (status != null) {
            where.append(" AND u.status = :status");
            p.addValue("status", status.name());
        }
        if (role != null) {
            where.append(" AND u.role = :role");
            p.addValue("role", role.name());
        }
        List<AdminDtos.UserRow> items = jdbc.query("SELECT u.*, (SELECT count(*) FROM posts p WHERE p.author_id = u.id"
                + " AND p.deleted_at IS NULL) AS post_count, " + REPORTS_RECEIVED + " AS report_count FROM users u"
                + where + " ORDER BY u.created_at DESC, u.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new AdminDtos.UserRow(rs.getLong("id"), rs.getString("email"), rs.getString("full_name"),
                        UserRole.valueOf(rs.getString("role")), UserStatus.valueOf(rs.getString("status")),
                        rs.getLong("post_count"), rs.getLong("report_count"), Jdbc.instant(rs, "created_at")));
        Long total = jdbc.queryForObject("SELECT count(*) FROM users u" + where, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** ADM-03 (đọc cả user đã xóa mềm). */
    @Transactional(readOnly = true)
    public AdminDtos.UserDetail detail(long id) {
        User u = userRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));
        MapSqlParameterSource p = new MapSqlParameterSource("id", id);
        AdminDtos.UserStats stats = jdbc.queryForObject("SELECT (SELECT count(*) FROM posts WHERE author_id = u.id"
                + " AND deleted_at IS NULL) AS posts, " + REPORTS_RECEIVED + " AS received,"
                + " (SELECT count(*) FROM reports WHERE reporter_id = u.id) AS sent FROM users u WHERE u.id = :id", p,
                (rs, i) -> new AdminDtos.UserStats(rs.getLong("posts"), rs.getLong("received"), rs.getLong("sent")));
        List<AdminDtos.LockHistoryItem> history = jdbc.query("SELECT h.*, " + UserSummary.columns("a", "a_") + """
                 FROM user_lock_history h LEFT JOIN users a ON a.id = h.performed_by
                WHERE h.user_id = :id ORDER BY h.created_at DESC, h.id DESC LIMIT 50""", p,
                (rs, i) -> new AdminDtos.LockHistoryItem(rs.getString("action"), rs.getString("reason"),
                        Jdbc.instant(rs, "locked_until"), rs.getString("source"), Jdbc.longOrNull(rs, "report_id"),
                        UserSummary.map(rs, "a_"), Jdbc.instant(rs, "created_at")));
        return new AdminDtos.UserDetail(u.getId(), u.getEmail(), u.getFullName(), u.getAvatarUrl(), u.getCoverUrl(),
                u.getBio(), u.getPhone(), u.getLocation(), u.getRole(), u.getStatus(), u.getRatingAvg(),
                u.getRatingCount(), u.getCreatedAt(), u.getLockedReason(), u.getLockedUntil(), u.getDeletedAt(), stats,
                history);
    }

    /** ADM-02. */
    @Transactional
    public AdminDtos.LockResult setLock(long adminId, long targetId, AdminDtos.LockRequest req) {
        if (Boolean.TRUE.equals(req.locked())) {
            if (req.reason() == null || req.reason().isBlank()) {
                throw BusinessException.validation("reason", "Cần nhập lý do khóa");
            }
            User u = lock(adminId, targetId, req.reason().trim(), req.lockedUntil(), UserLockHistory.SOURCE_MANUAL, null);
            return new AdminDtos.LockResult(u.getId(), u.getStatus(), u.getLockedUntil());
        }
        User u = requireLockable(adminId, targetId);
        if (u.getStatus() == UserStatus.LOCKED) {
            Map<String, Object> before = new HashMap<>();
            before.put("status", "LOCKED");
            before.put("lockedReason", u.getLockedReason());
            before.put("lockedUntil", u.getLockedUntil());
            u.setStatus(UserStatus.ACTIVE);
            u.setLockedReason(null);
            u.setLockedUntil(null);
            history(targetId, UserLockHistory.UNLOCK, null, null, UserLockHistory.SOURCE_MANUAL, null, adminId);
            userRepository.flush();
            statusCache.evict(targetId);
            audit.log("USER_UNLOCKED", "USER", targetId, before, Map.of("status", "ACTIVE"), null);
        }
        return new AdminDtos.LockResult(u.getId(), u.getStatus(), u.getLockedUntil());
    }

    /**
     * Khóa user: thu hồi mọi refresh token, evict cache, đóng phiên WS sau commit, ghi history + audit.
     * Bài đang bán tự ẩn qua quy tắc 5.4 (Q5).
     */
    @Transactional
    public User lock(long adminId, long targetId, String reason, Instant lockedUntil, String source, Long reportId) {
        User u = requireLockable(adminId, targetId);
        if (lockedUntil != null && !lockedUntil.isAfter(time.now())) {
            throw BusinessException.validation("lockedUntil", "lockedUntil phải ở tương lai");
        }
        Map<String, Object> before = new HashMap<>();
        before.put("status", u.getStatus().name());
        u.setStatus(UserStatus.LOCKED);
        u.setLockedReason(reason);
        u.setLockedUntil(lockedUntil);
        userRepository.flush();
        history(targetId, UserLockHistory.LOCK, reason, lockedUntil, source, reportId, adminId);
        tokenService.revokeAll(targetId, RevokeReason.ADMIN_LOCK);
        statusCache.evict(targetId);
        Map<String, Object> after = new HashMap<>();
        after.put("status", "LOCKED");
        after.put("lockedReason", reason);
        after.put("lockedUntil", lockedUntil);
        after.put("reportId", reportId);
        audit.log("USER_LOCKED", "USER", targetId, before, after, reason);
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override
            public void afterCommit() {
                statusCache.evict(targetId);
                wsRegistry.closeUser(targetId);
            }
        });
        return userRepository.findById(targetId).orElseThrow();
    }

    private User requireLockable(long adminId, long targetId) {
        User u = userRepository.findById(targetId).filter(x -> !x.isDeleted())
                .orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));
        if (u.getRole() == UserRole.ADMIN || targetId == adminId) {
            throw new BusinessException(ErrorCode.CANNOT_LOCK_ADMIN);
        }
        return u;
    }

    private void history(long userId, String action, String reason, Instant until, String source, Long reportId,
                         Long by) {
        UserLockHistory h = new UserLockHistory();
        h.setUserId(userId);
        h.setAction(action);
        h.setReason(reason);
        h.setLockedUntil(until);
        h.setSource(source);
        h.setReportId(reportId);
        h.setPerformedBy(by);
        h.setCreatedAt(time.now());
        historyRepository.save(h);
    }
}
