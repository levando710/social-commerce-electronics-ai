package com.techmarket.admin.service;

import com.techmarket.admin.dto.AdminDtos;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.util.JsonUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.dto.UserSummary;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.List;

/** ADM-12 thống kê, ADM-13 nhật ký thao tác Admin (chỉ đọc). */
@Service
@Transactional(readOnly = true)
public class AdminStatsService {

    private final NamedParameterJdbcTemplate jdbc;
    private final JsonUtil json;
    private final TimeProvider time;
    private final ZoneId zone;

    public AdminStatsService(NamedParameterJdbcTemplate jdbc, JsonUtil json, TimeProvider time, ZoneId appZone) {
        this.jdbc = jdbc;
        this.json = json;
        this.time = time;
        this.zone = appZone;
    }

    /** Mặc định 30 ngày gần nhất; from ≤ to; tối đa 366 ngày; tính theo Asia/Ho_Chi_Minh. */
    public AdminDtos.Stats stats(LocalDate from, LocalDate to, String groupBy) {
        LocalDate end = to != null ? to : LocalDate.ofInstant(time.now(), zone);
        LocalDate start = from != null ? from : end.minusDays(29);
        if (start.isAfter(end)) {
            throw BusinessException.validation("from", "from phải trước hoặc bằng to");
        }
        if (ChronoUnit.DAYS.between(start, end) + 1 > 366) {
            throw BusinessException.validation("to", "Khoảng thời gian tối đa 366 ngày");
        }
        String unit = groupBy == null || groupBy.isBlank() ? "day" : groupBy;
        if (!List.of("day", "week", "month").contains(unit)) {
            throw BusinessException.validation("groupBy", "groupBy phải là day, week hoặc month");
        }
        MapSqlParameterSource p = new MapSqlParameterSource("from", start).addValue("to", end)
                .addValue("unit", unit).addValue("tz", zone.getId()).addValue("step", "1 " + unit);
        AdminDtos.Totals totals = jdbc.queryForObject("""
                SELECT (SELECT count(*) FROM users WHERE deleted_at IS NULL) AS users,
                       (SELECT count(*) FROM posts WHERE deleted_at IS NULL) AS posts,
                       (SELECT count(*) FROM groups WHERE deleted_at IS NULL) AS groups,
                       (SELECT count(*) FROM reports WHERE status = 'PENDING') AS pending""", p,
                (rs, i) -> new AdminDtos.Totals(rs.getLong("users"), rs.getLong("posts"), rs.getLong("groups"),
                        rs.getLong("pending")));
        List<AdminDtos.Period> series = jdbc.query("""
                WITH periods AS (
                  SELECT generate_series(date_trunc(:unit, CAST(:from AS date)), date_trunc(:unit, CAST(:to AS date)),
                                         CAST(:step AS interval))::date AS d),
                u AS (SELECT date_trunc(:unit, created_at AT TIME ZONE :tz)::date AS d, count(*) AS n FROM users
                      WHERE (created_at AT TIME ZONE :tz)::date BETWEEN :from AND :to GROUP BY 1),
                p AS (SELECT date_trunc(:unit, created_at AT TIME ZONE :tz)::date AS d, count(*) AS n FROM posts
                      WHERE (created_at AT TIME ZONE :tz)::date BETWEEN :from AND :to GROUP BY 1)
                SELECT periods.d, COALESCE(u.n, 0) AS users, COALESCE(p.n, 0) AS posts
                FROM periods LEFT JOIN u ON u.d = periods.d LEFT JOIN p ON p.d = periods.d
                ORDER BY periods.d""", p,
                (rs, i) -> new AdminDtos.Period(rs.getDate("d").toLocalDate(), rs.getLong("users"),
                        rs.getLong("posts"), 0, 0));
        return new AdminDtos.Stats(totals, series);
    }

    /** ADM-13. */
    public PageResponse<AdminDtos.AuditItem> auditLogs(Long adminId, String action, String targetType, Long targetId,
                                                       LocalDate from, LocalDate to, PageQuery page) {
        StringBuilder where = new StringBuilder(" WHERE TRUE");
        MapSqlParameterSource p = new MapSqlParameterSource("limit", page.size()).addValue("offset", page.offset())
                .addValue("tz", zone.getId());
        if (adminId != null) {
            where.append(" AND l.admin_id = :admin");
            p.addValue("admin", adminId);
        }
        if (action != null && !action.isBlank()) {
            where.append(" AND l.action = :action");
            p.addValue("action", action);
        }
        if (targetType != null && !targetType.isBlank()) {
            where.append(" AND l.target_type = :tt");
            p.addValue("tt", targetType);
        }
        if (targetId != null) {
            where.append(" AND l.target_id = :tid");
            p.addValue("tid", targetId);
        }
        if (from != null) {
            where.append(" AND (l.created_at AT TIME ZONE :tz)::date >= :from");
            p.addValue("from", from);
        }
        if (to != null) {
            where.append(" AND (l.created_at AT TIME ZONE :tz)::date <= :to");
            p.addValue("to", to);
        }
        List<AdminDtos.AuditItem> items = jdbc.query("SELECT l.*, " + UserSummary.columns("a", "a_")
                + " FROM admin_audit_logs l JOIN users a ON a.id = l.admin_id" + where
                + " ORDER BY l.created_at DESC, l.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new AdminDtos.AuditItem(rs.getLong("id"), UserSummary.map(rs, "a_"), rs.getString("action"),
                        rs.getString("target_type"), rs.getLong("target_id"), parse(rs.getString("before_data")),
                        parse(rs.getString("after_data")), rs.getString("note"), rs.getString("ip_address"),
                        Jdbc.instant(rs, "created_at")));
        Long total = jdbc.queryForObject("SELECT count(*) FROM admin_audit_logs l" + where, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    private Object parse(String s) {
        return s == null ? null : json.readMap(s);
    }
}
