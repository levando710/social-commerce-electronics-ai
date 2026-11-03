package com.techmarket.group.repository;

import com.techmarket.common.db.Jdbc;
import com.techmarket.group.entity.GroupRole;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.Instant;

/** Ghi bảng group_members và giữ groups.member_count khớp. */
@Repository
@RequiredArgsConstructor
public class GroupMemberRepository {

    private final NamedParameterJdbcTemplate jdbc;

    /** Thêm MEMBER (bỏ qua nếu đã là thành viên). */
    public void addMember(long groupId, long userId, Instant now) {
        int n = jdbc.update("""
                INSERT INTO group_members (group_id, user_id, role, joined_at) VALUES (:g, :u, 'MEMBER', :now)
                ON CONFLICT DO NOTHING""", new MapSqlParameterSource("g", groupId).addValue("u", userId)
                .addValue("now", Jdbc.ts(now)));
        if (n > 0) {
            jdbc.update("UPDATE groups SET member_count = member_count + 1 WHERE id = :g",
                    new MapSqlParameterSource("g", groupId));
        }
    }

    public void deleteMember(long groupId, long userId) {
        int n = jdbc.update("DELETE FROM group_members WHERE group_id = :g AND user_id = :u",
                new MapSqlParameterSource("g", groupId).addValue("u", userId));
        if (n > 0) {
            jdbc.update("UPDATE groups SET member_count = GREATEST(member_count - 1, 0) WHERE id = :g",
                    new MapSqlParameterSource("g", groupId));
        }
    }

    public void setRole(long groupId, long userId, GroupRole role) {
        jdbc.update("UPDATE group_members SET role = :r WHERE group_id = :g AND user_id = :u",
                new MapSqlParameterSource("r", role.name()).addValue("g", groupId).addValue("u", userId));
    }
}
