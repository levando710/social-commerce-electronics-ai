package com.techmarket.user.service;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

/** Kiểm tra "người dùng đang hoạt động" (ACTIVE, chưa xóa) dùng chung cho các service. */
@Component
@RequiredArgsConstructor
public class UserLookup {

    private final NamedParameterJdbcTemplate jdbc;

    public boolean isActive(long userId) {
        return Boolean.TRUE.equals(jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM users WHERE id = :id AND status = 'ACTIVE' AND deleted_at IS NULL)""",
                new MapSqlParameterSource("id", userId), Boolean.class));
    }

    /** Không ACTIVE hoặc đã xóa → 404 USER_NOT_FOUND. */
    public void requireActive(long userId) {
        if (!isActive(userId)) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
    }
}
