package com.techmarket.group.service;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.group.entity.GroupRole;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/** Quyền trong nhóm (mục 5.6). */
@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
public class GroupPermissionService {

    public record GroupInfo(long id, String name, String privacy, String status, long ownerId, boolean autoApprove) {

        public boolean locked() {
            return "LOCKED".equals(status);
        }

        public boolean isPrivate() {
            return "PRIVATE".equals(privacy);
        }
    }

    private final NamedParameterJdbcTemplate jdbc;

    /** Nhóm chưa giải tán; không có → 404 GROUP_NOT_FOUND. */
    public GroupInfo requireGroup(long groupId) {
        List<GroupInfo> rows = jdbc.query("""
                SELECT id, name, privacy, status, owner_id, auto_approve FROM groups
                WHERE id = :id AND deleted_at IS NULL""", new MapSqlParameterSource("id", groupId),
                (rs, i) -> new GroupInfo(rs.getLong("id"), rs.getString("name"), rs.getString("privacy"),
                        rs.getString("status"), rs.getLong("owner_id"), rs.getBoolean("auto_approve")));
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.GROUP_NOT_FOUND);
        }
        return rows.get(0);
    }

    /** Nhóm tồn tại và không LOCKED (cho thao tác ghi). */
    public GroupInfo requireWritableGroup(long groupId) {
        GroupInfo g = requireGroup(groupId);
        if (g.locked()) {
            throw new BusinessException(ErrorCode.GROUP_LOCKED);
        }
        return g;
    }

    /** OWNER / ADMIN / MEMBER hoặc null. */
    public GroupRole roleOf(long groupId, long userId) {
        List<String> r = jdbc.queryForList("SELECT role FROM group_members WHERE group_id = :g AND user_id = :u",
                new MapSqlParameterSource("g", groupId).addValue("u", userId), String.class);
        return r.isEmpty() ? null : GroupRole.valueOf(r.get(0));
    }

    public boolean isMember(long groupId, long userId) {
        return roleOf(groupId, userId) != null;
    }

    public GroupRole requireMember(long groupId, long userId) {
        GroupRole role = roleOf(groupId, userId);
        if (role == null) {
            throw new BusinessException(ErrorCode.NOT_GROUP_MEMBER);
        }
        return role;
    }

    public GroupRole requireAdminOrOwner(long groupId, long userId) {
        GroupRole role = roleOf(groupId, userId);
        if (role == null || !role.isManager()) {
            throw new BusinessException(ErrorCode.NOT_GROUP_ADMIN);
        }
        return role;
    }

    public void requireOwner(long groupId, long userId) {
        if (roleOf(groupId, userId) != GroupRole.OWNER) {
            throw new BusinessException(ErrorCode.NOT_GROUP_OWNER);
        }
    }

    public boolean isAdminOrOwner(long groupId, long userId) {
        GroupRole role = roleOf(groupId, userId);
        return role != null && role.isManager();
    }

    /** id OWNER + ADMIN của nhóm (nhận thông báo GROUP_JOIN_REQUESTED). */
    public List<Long> managerIds(long groupId) {
        return jdbc.queryForList("SELECT user_id FROM group_members WHERE group_id = :g AND role IN ('OWNER','ADMIN')",
                new MapSqlParameterSource("g", groupId), Long.class);
    }
}
