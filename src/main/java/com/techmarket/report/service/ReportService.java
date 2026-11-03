package com.techmarket.report.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.post.service.PostService;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.report.dto.ReportDtos;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Array;
import java.time.Instant;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

/** RPT-01, RPT-02. */
@Service
public class ReportService {

    private final NamedParameterJdbcTemplate jdbc;
    private final PostService postService;
    private final ViewerContextFactory viewerFactory;
    private final UploadService uploadService;
    private final AppMetrics metrics;
    private final TimeProvider time;

    public ReportService(NamedParameterJdbcTemplate jdbc, PostService postService,
                         ViewerContextFactory viewerFactory, UploadService uploadService, AppMetrics metrics,
                         TimeProvider time) {
        this.jdbc = jdbc;
        this.postService = postService;
        this.viewerFactory = viewerFactory;
        this.uploadService = uploadService;
        this.metrics = metrics;
        this.time = time;
    }

    /** RPT-01. Admin không được gửi báo cáo. */
    @RateLimited(action = "report-create")
    @Transactional
    public ReportDtos.Created create(AuthUser user, ReportDtos.CreateReport req) {
        if (user.isAdmin()) {
            throw new BusinessException(ErrorCode.FORBIDDEN);
        }
        List<String> images = req.imageUrls() == null ? List.of() : req.imageUrls();
        if (images.size() > 2) {
            throw new BusinessException(ErrorCode.TOO_MANY_IMAGES);
        }
        uploadService.assertOwnedUrls(user.id(), images, UploadPurpose.REPORT);
        long ownerOfTarget = resolveTargetOwner(user.id(), req.targetType(), req.targetId());
        if (ownerOfTarget == user.id()) {
            throw new BusinessException(ErrorCode.CANNOT_REPORT_SELF);
        }
        Instant now = time.now();
        List<Long> ids = jdbc.queryForList("""
                INSERT INTO reports (reporter_id, target_type, target_id, reason, description, created_at)
                VALUES (:me, :tt, :tid, :reason, :desc, :now)
                ON CONFLICT (reporter_id, target_type, target_id) WHERE status = 'PENDING' DO NOTHING
                RETURNING id""", new MapSqlParameterSource("me", user.id()).addValue("tt", req.targetType())
                .addValue("tid", req.targetId()).addValue("reason", req.reason()).addValue("desc", req.description())
                .addValue("now", Jdbc.ts(now)), Long.class);
        if (ids.isEmpty()) {
            throw new BusinessException(ErrorCode.REPORT_ALREADY_PENDING);
        }
        long id = ids.get(0);
        for (int i = 0; i < images.size(); i++) {
            jdbc.update("INSERT INTO report_images (report_id, url, sort_order) VALUES (:r, :url, :o)",
                    new MapSqlParameterSource("r", id).addValue("url", images.get(i)).addValue("o", i + 1));
        }
        metrics.reportCreated(req.targetType());
        return new ReportDtos.Created(id, "PENDING", now);
    }

    /** RPT-02. */
    @Transactional(readOnly = true)
    public PageResponse<ReportDtos.MyReport> mine(long me, String status, PageQuery page) {
        if (status != null && !List.of("PENDING", "RESOLVED", "REJECTED").contains(status)) {
            throw BusinessException.validation("status", "status không hợp lệ");
        }
        MapSqlParameterSource p = new MapSqlParameterSource("me", me).addValue("st", status)
                .addValue("limit", page.size()).addValue("offset", page.offset());
        String where = " WHERE r.reporter_id = :me" + (status == null ? "" : " AND r.status = :st");
        List<ReportDtos.MyReport> items = jdbc.query("""
                SELECT r.*, ARRAY(SELECT url FROM report_images i WHERE i.report_id = r.id ORDER BY sort_order) AS imgs
                FROM reports r""" + where + " ORDER BY r.created_at DESC, r.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new ReportDtos.MyReport(rs.getLong("id"), rs.getString("target_type"),
                        rs.getLong("target_id"), rs.getString("reason"), rs.getString("status"),
                        textArray(rs.getArray("imgs")), Jdbc.instant(rs, "created_at"),
                        Jdbc.instant(rs, "handled_at")));
        Long total = jdbc.queryForObject("SELECT count(*) FROM reports r" + where, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /**
     * Đối tượng phải tồn tại, chưa xóa và người báo cáo được phép thấy; trả id "chủ sở hữu" để chặn tự báo cáo.
     * Không đạt → 404 TARGET_NOT_FOUND. Báo cáo tin nhắn vẫn được phép khi có quan hệ chặn (Q39).
     */
    private long resolveTargetOwner(long me, String type, long id) {
        ViewerContext v = viewerFactory.of(new AuthUser(me, null));
        MapSqlParameterSource p = new MapSqlParameterSource("id", id).addValue("me", me)
                .addValue("now", Jdbc.ts(time.now()));
        List<Long> owner = switch (type) {
            case "POST" -> postService.canViewNormal(id, v)
                    ? jdbc.queryForList("SELECT author_id FROM posts WHERE id = :id", p, Long.class) : List.of();
            case "COMMENT" -> {
                List<Map<String, Object>> rows = jdbc.queryForList(
                        "SELECT user_id, post_id FROM comments WHERE id = :id AND deleted_at IS NULL", p);
                yield !rows.isEmpty() && postService.canViewNormal(((Number) rows.get(0).get("post_id")).longValue(), v)
                        ? List.of(((Number) rows.get(0).get("user_id")).longValue()) : List.of();
            }
            case "USER" -> jdbc.queryForList(
                    "SELECT id FROM users WHERE id = :id AND deleted_at IS NULL AND status <> 'PENDING_VERIFY'", p,
                    Long.class);
            case "GROUP" -> jdbc.queryForList("SELECT owner_id FROM groups WHERE id = :id AND deleted_at IS NULL", p,
                    Long.class);
            case "MESSAGE" -> jdbc.queryForList("""
                    SELECT m.sender_id FROM messages m JOIN conversations c ON c.id = m.conversation_id
                    WHERE m.id = :id AND m.removed_at IS NULL AND (m.expires_at IS NULL OR m.expires_at > :now)
                      AND (c.user1_id = :me OR c.user2_id = :me)""", p,
                    Long.class);
            default -> throw BusinessException.validation("targetType", "targetType không hợp lệ");
        };
        if (owner.isEmpty()) {
            throw new BusinessException(ErrorCode.TARGET_NOT_FOUND);
        }
        return owner.get(0);
    }

    public static List<String> textArray(Array array) throws java.sql.SQLException {
        return array == null ? List.of() : Arrays.asList((String[]) array.getArray());
    }
}
