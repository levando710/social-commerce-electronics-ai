package com.techmarket.post.service;

import com.techmarket.common.security.AuthUser;
import com.techmarket.social.service.BlockService;
import com.techmarket.user.entity.UserRole;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.HashSet;

@Component
public class ViewerContextFactory {

    private final BlockService blockService;
    private final NamedParameterJdbcTemplate jdbc;

    public ViewerContextFactory(BlockService blockService, NamedParameterJdbcTemplate jdbc) {
        this.blockService = blockService;
        this.jdbc = jdbc;
    }

    /** ViewerContext cho một userId (đọc role thật từ DB) — dùng trong service khi chỉ có id người dùng. */
    public ViewerContext forUser(long userId) {
        String role = jdbc.queryForObject("SELECT role FROM users WHERE id = :u",
                new MapSqlParameterSource("u", userId), String.class);
        return of(new AuthUser(userId, UserRole.valueOf(role)));
    }

    public ViewerContext of(AuthUser user) {
        if (user == null) {
            return ViewerContext.guest();
        }
        return new ViewerContext(user.id(), user.isAdmin(), blockService.blockedIdsOf(user.id()),
                new HashSet<>(jdbc.queryForList("SELECT group_id FROM group_members WHERE user_id = :u",
                        new MapSqlParameterSource("u", user.id()), Long.class)));
    }
}
