package com.techmarket.social.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.util.SlugUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.social.dto.SocialDtos;
import com.techmarket.user.dto.UserSummary;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;

/** SOC-01..04. Bạn bè = follow chéo (không có bảng riêng). */
@Service
public class FollowService {

    private final NamedParameterJdbcTemplate jdbc;
    private final BlockService blockService;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;

    public FollowService(NamedParameterJdbcTemplate jdbc, BlockService blockService,
                         ApplicationEventPublisher events, TimeProvider time) {
        this.jdbc = jdbc;
        this.blockService = blockService;
        this.events = events;
        this.time = time;
    }

    /** SOC-01. */
    @RateLimited(action = "follow-block", user = "me")
    @Transactional
    public SocialDtos.FollowResult follow(long me, long targetId) {
        if (me == targetId) {
            throw new BusinessException(ErrorCode.CANNOT_FOLLOW_SELF);
        }
        Boolean active = jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM users WHERE id = :id AND status = 'ACTIVE' AND deleted_at IS NULL)""",
                new MapSqlParameterSource("id", targetId), Boolean.class);
        if (!Boolean.TRUE.equals(active)) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
        blockService.assertNotBlocked(me, targetId);
        int n = jdbc.update("""
                INSERT INTO follows (follower_id, following_id, created_at) VALUES (:me, :t, :now)
                ON CONFLICT DO NOTHING""", new MapSqlParameterSource("me", me).addValue("t", targetId)
                .addValue("now", Jdbc.ts(time.now())));
        if (n == 0) {
            throw new BusinessException(ErrorCode.ALREADY_FOLLOWING);
        }
        boolean friend = isFollowing(targetId, me);
        events.publishEvent(new NotificationEvent(targetId, NotificationEvent.NEW_FOLLOWER, me, "USER", me,
                Map.of("becameFriends", friend)));
        return new SocialDtos.FollowResult(true, friend);
    }

    /** SOC-02. */
    @RateLimited(action = "follow-block", user = "me")
    @Transactional
    public void unfollow(long me, long targetId) {
        int n = jdbc.update("DELETE FROM follows WHERE follower_id = :me AND following_id = :t",
                new MapSqlParameterSource("me", me).addValue("t", targetId));
        if (n == 0) {
            throw new BusinessException(ErrorCode.NOT_FOLLOWING);
        }
    }

    @Transactional(readOnly = true)
    public boolean isFollowing(long follower, long following) {
        Boolean r = jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM follows WHERE follower_id = :a AND following_id = :b)",
                new MapSqlParameterSource("a", follower).addValue("b", following), Boolean.class);
        return Boolean.TRUE.equals(r);
    }

    @Transactional(readOnly = true)
    public long count(String column, long userId) {
        Long n = jdbc.queryForObject("SELECT count(*) FROM follows WHERE " + column + " = :u",
                new MapSqlParameterSource("u", userId), Long.class);
        return n == null ? 0 : n;
    }

    /**
     * SOC-03: followers (followers=true) hoặc following. Bỏ người có quan hệ chặn với viewer và người không ACTIVE.
     * Nơi gọi đã kiểm tra quyền xem user.
     */
    @Transactional(readOnly = true)
    public PageResponse<UserSummary> list(ViewerContext v, long userId, boolean followers, PageQuery page) {
        String other = followers ? "f.follower_id" : "f.following_id";
        String self = followers ? "f.following_id" : "f.follower_id";
        String from = " FROM follows f JOIN users u ON u.id = " + other + " WHERE " + self + " = :u"
                + " AND u.status = 'ACTIVE' AND u.deleted_at IS NULL AND u.id <> ALL(:blocked)";
        MapSqlParameterSource p = new MapSqlParameterSource("u", userId)
                .addValue("blocked", SqlArrays.bigint(v.blockedIds()), SqlArrays.arrayType())
                .addValue("limit", page.size()).addValue("offset", page.offset());
        List<UserSummary> items = jdbc.query("SELECT " + UserSummary.columns("u", "u_") + from
                + " ORDER BY f.created_at DESC, u.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> UserSummary.map(rs, "u_"));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** SOC-04: follow chéo, lọc theo tên (không dấu). */
    @Transactional(readOnly = true)
    public PageResponse<UserSummary> friends(long me, String q, PageQuery page) {
        StringBuilder from = new StringBuilder("""
                 FROM follows f1 JOIN users u ON u.id = f1.following_id
                 WHERE f1.follower_id = :me AND u.deleted_at IS NULL AND u.status = 'ACTIVE'
                   AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = f1.following_id AND f2.following_id = :me)""");
        MapSqlParameterSource p = new MapSqlParameterSource("me", me).addValue("limit", page.size())
                .addValue("offset", page.offset());
        if (q != null && !q.isBlank()) {
            from.append(" AND unaccent_immutable(u.full_name) ILIKE unaccent_immutable(:q)");
            p.addValue("q", "%" + SlugUtil.likeEscape(q.trim()) + "%");
        }
        List<UserSummary> items = jdbc.query("SELECT " + UserSummary.columns("u", "u_") + from
                + " ORDER BY f1.created_at DESC, u.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> UserSummary.map(rs, "u_"));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }
}
