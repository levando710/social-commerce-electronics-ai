package com.techmarket.group.repository;

import com.techmarket.common.db.LikeSql;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.group.dto.GroupDtos;
import com.techmarket.group.entity.GroupRole;
import com.techmarket.user.dto.UserSummary;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;

/** Truy vấn đọc của module nhóm (danh sách, thành viên, yêu cầu tham gia, chi tiết). Không kiểm tra quyền. */
@Repository
@RequiredArgsConstructor
public class GroupQueries {

    private final NamedParameterJdbcTemplate jdbc;

    /**
     * GRP-05. joined → chỉ nhóm viewer đã tham gia; ngược lại includeLocked = false thì ẩn nhóm LOCKED.
     * viewer = -1 với khách.
     */
    public PageResponse<GroupDtos.GroupItem> list(long viewer, boolean joined, boolean includeLocked, String q,
                                                 PageQuery page) {
        StringBuilder from = new StringBuilder(
                " FROM groups g LEFT JOIN group_members m ON m.group_id = g.id AND m.user_id = :viewer"
                        + " WHERE g.deleted_at IS NULL");
        MapSqlParameterSource p = new MapSqlParameterSource("viewer", viewer).addValue("limit", page.size())
                .addValue("offset", page.offset());
        if (joined) {
            from.append(" AND m.user_id IS NOT NULL");
        } else if (!includeLocked) {
            from.append(" AND g.status = 'ACTIVE'");
        }
        if (q != null && !q.isBlank()) {
            from.append(" AND unaccent_immutable(g.name) ILIKE").append(LikeSql.unaccentContains(":q"));
            p.addValue("q", q.trim());
        }
        List<GroupDtos.GroupItem> items = jdbc.query("SELECT g.id, g.name, g.cover_url, g.privacy, g.member_count,"
                + " m.role, g.status" + from + " ORDER BY g.member_count DESC, g.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new GroupDtos.GroupItem(rs.getLong("id"), rs.getString("name"), rs.getString("cover_url"),
                        rs.getString("privacy"), rs.getInt("member_count"), rs.getString("role"),
                        rs.getString("status")));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** GRP-10: OWNER, ADMIN rồi MEMBER theo joined_at; role = null → mọi vai trò. */
    public PageResponse<GroupDtos.Member> members(long groupId, GroupRole role, String q, PageQuery page) {
        StringBuilder from = new StringBuilder(
                " FROM group_members m JOIN users u ON u.id = m.user_id WHERE m.group_id = :g AND u.deleted_at IS NULL");
        MapSqlParameterSource p = new MapSqlParameterSource("g", groupId).addValue("limit", page.size())
                .addValue("offset", page.offset());
        if (role != null) {
            from.append(" AND m.role = :role");
            p.addValue("role", role.name());
        }
        if (q != null && !q.isBlank()) {
            from.append(" AND unaccent_immutable(u.full_name) ILIKE").append(LikeSql.unaccentContains(":q"));
            p.addValue("q", q.trim());
        }
        List<GroupDtos.Member> items = jdbc.query("SELECT m.role, m.joined_at, " + UserSummary.columns("u", "u_")
                + from + " " + """
                 ORDER BY CASE m.role WHEN 'OWNER' THEN 0 WHEN 'ADMIN' THEN 1 ELSE 2 END, m.joined_at, u.id
                 LIMIT :limit OFFSET :offset""", p,
                (rs, i) -> new GroupDtos.Member(UserSummary.map(rs, "u_"), rs.getString("role"),
                        Jdbc.instant(rs, "joined_at")));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** GRP-08: yêu cầu tham gia theo trạng thái, mới nhất trước. */
    public PageResponse<GroupDtos.JoinRequestItem> requests(long groupId, String status, PageQuery page) {
        MapSqlParameterSource p = new MapSqlParameterSource("g", groupId).addValue("st", status)
                .addValue("limit", page.size()).addValue("offset", page.offset());
        String from = " FROM group_join_requests r JOIN users u ON u.id = r.user_id WHERE r.group_id = :g"
                + " AND r.status = :st";
        List<GroupDtos.JoinRequestItem> items = jdbc.query("SELECT r.*, " + UserSummary.columns("u", "u_") + from
                        + " ORDER BY r.created_at DESC, r.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new GroupDtos.JoinRequestItem(rs.getLong("id"), UserSummary.map(rs, "u_"),
                        rs.getString("message"), rs.getString("status"), Jdbc.instant(rs, "created_at")));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** Chi tiết nhóm kèm vai trò / yêu cầu đang chờ của viewer (viewer = -1 với khách). */
    public GroupDtos.GroupDetail detail(long groupId, long viewerId) {
        return jdbc.queryForObject("SELECT g.*, m.role AS my_role, " + UserSummary.columns("o", "o_") + """
                , (SELECT r.status FROM group_join_requests r WHERE r.group_id = g.id AND r.user_id = :v
                   AND r.status = 'PENDING' LIMIT 1) AS my_request
                FROM groups g JOIN users o ON o.id = g.owner_id
                LEFT JOIN group_members m ON m.group_id = g.id AND m.user_id = :v
                WHERE g.id = :g""", new MapSqlParameterSource("g", groupId).addValue("v", viewerId),
                (rs, i) -> new GroupDtos.GroupDetail(rs.getLong("id"), rs.getString("name"),
                        rs.getString("description"), rs.getString("cover_url"), rs.getString("privacy"),
                        rs.getBoolean("auto_approve"), rs.getInt("member_count"), rs.getString("status"),
                        UserSummary.map(rs, "o_"), rs.getString("my_role"), rs.getString("my_request"),
                        Jdbc.instant(rs, "created_at")));
    }

    public String coverUrl(long groupId) {
        return jdbc.queryForObject("SELECT cover_url FROM groups WHERE id = :g",
                new MapSqlParameterSource("g", groupId), String.class);
    }
}
