package com.techmarket.social.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.social.dto.SocialDtos;
import com.techmarket.user.dto.UserSummary;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Quan hệ chặn (mục 5.5) — luôn kiểm tra hai chiều. */
@Service
public class BlockService {

    private final NamedParameterJdbcTemplate jdbc;
    private final TimeProvider time;

    public BlockService(NamedParameterJdbcTemplate jdbc, TimeProvider time) {
        this.jdbc = jdbc;
        this.time = time;
    }

    @Transactional(readOnly = true)
    public boolean isBlockedEitherWay(long a, long b) {
        Boolean r = jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM user_blocks
                  WHERE (blocker_id = :a AND blocked_id = :b) OR (blocker_id = :b AND blocked_id = :a))""",
                new MapSqlParameterSource("a", a).addValue("b", b), Boolean.class);
        return Boolean.TRUE.equals(r);
    }

    public void assertNotBlocked(long a, long b) {
        if (isBlockedEitherWay(a, b)) {
            throw new BusinessException(ErrorCode.BLOCKED_RELATIONSHIP);
        }
    }

    /** Hợp hai chiều: người mình chặn + người chặn mình. */
    @Transactional(readOnly = true)
    public Set<Long> blockedIdsOf(long userId) {
        return new HashSet<>(jdbc.queryForList("""
                SELECT blocked_id FROM user_blocks WHERE blocker_id = :u
                UNION SELECT blocker_id FROM user_blocks WHERE blocked_id = :u""",
                new MapSqlParameterSource("u", userId), Long.class));
    }

    /** BLK-01: insert user_blocks + xóa follow hai chiều trong một transaction. */
    @RateLimited(action = "follow-block", user = "me")
    @Transactional
    public void block(long me, long targetId) {
        if (me == targetId) {
            throw new BusinessException(ErrorCode.CANNOT_BLOCK_SELF);
        }
        requireExistingUser(targetId);
        MapSqlParameterSource p = new MapSqlParameterSource("me", me).addValue("t", targetId)
                .addValue("now", Jdbc.ts(time.now()));
        int inserted = jdbc.update("""
                INSERT INTO user_blocks (blocker_id, blocked_id, created_at) VALUES (:me, :t, :now)
                ON CONFLICT DO NOTHING""", p);
        if (inserted == 0) {
            throw new BusinessException(ErrorCode.ALREADY_BLOCKED);
        }
        jdbc.update("""
                DELETE FROM follows WHERE (follower_id = :me AND following_id = :t)
                   OR (follower_id = :t AND following_id = :me)""", p);
    }

    /** BLK-02: bỏ chặn không khôi phục follow. */
    @RateLimited(action = "follow-block", user = "me")
    @Transactional
    public void unblock(long me, long targetId) {
        int n = jdbc.update("DELETE FROM user_blocks WHERE blocker_id = :me AND blocked_id = :t",
                new MapSqlParameterSource("me", me).addValue("t", targetId));
        if (n == 0) {
            throw new BusinessException(ErrorCode.NOT_BLOCKED);
        }
    }

    /** BLK-03. */
    @Transactional(readOnly = true)
    public PageResponse<SocialDtos.BlockedUser> list(long me, PageQuery page) {
        MapSqlParameterSource p = new MapSqlParameterSource("me", me).addValue("limit", page.size())
                .addValue("offset", page.offset());
        List<SocialDtos.BlockedUser> items = jdbc.query("SELECT " + UserSummary.columns("u", "u_") + """
                        , b.created_at FROM user_blocks b JOIN users u ON u.id = b.blocked_id
                        WHERE b.blocker_id = :me ORDER BY b.created_at DESC, u.id DESC
                        LIMIT :limit OFFSET :offset""", p,
                (rs, i) -> new SocialDtos.BlockedUser(UserSummary.map(rs, "u_"), Jdbc.instant(rs, "created_at")));
        Long total = jdbc.queryForObject("SELECT count(*) FROM user_blocks WHERE blocker_id = :me", p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    private void requireExistingUser(long id) {
        Boolean exists = jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM users WHERE id = :id AND deleted_at IS NULL
                  AND status <> 'PENDING_VERIFY')""", new MapSqlParameterSource("id", id), Boolean.class);
        if (!Boolean.TRUE.equals(exists)) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
    }
}
