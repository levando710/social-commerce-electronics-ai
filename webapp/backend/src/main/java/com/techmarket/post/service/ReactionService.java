package com.techmarket.post.service;

import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.post.dto.ReactionDtos;
import com.techmarket.user.dto.UserSummary;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * Thả tim bài đăng. Chỉ thao tác trên bài viewer xem được (quy tắc 5.4), ngược lại 404 POST_NOT_FOUND.
 * posts.reaction_count do trigger của post_reactions duy trì — không ghi từ Java, không đổi updated_at.
 * Không tạo thông báo.
 */
@Service
@RequiredArgsConstructor
public class ReactionService {

    private static final String HEART = "heart";

    private final NamedParameterJdbcTemplate jdbc;
    private final PostService postService;
    private final TimeProvider time;
    private final ApplicationEventPublisher events;

    /** Idempotent, an toàn khi gọi đồng thời nhờ khóa chính (post_id, user_id) + ON CONFLICT DO NOTHING. */
    @RateLimited(action = "post-reaction")
    @Transactional
    public ReactionDtos.ReactionState react(long userId, ViewerContext v, long postId, String type) {
        if (type != null && !HEART.equals(type)) {
            throw BusinessException.validation("type", "type phải là heart");
        }
        postService.requireViewable(postId, v);
        int added = jdbc.update("""
                INSERT INTO post_reactions (post_id, user_id, type, created_at) VALUES (:p, :u, :type, :now)
                ON CONFLICT (post_id, user_id) DO NOTHING""",
                new MapSqlParameterSource("p", postId).addValue("u", userId).addValue("type", HEART)
                        .addValue("now", Jdbc.ts(time.now())));
        // chỉ báo cho AI khi trạng thái thật sự đổi (gọi lại không tính thêm)
        if (added > 0) {
            events.publishEvent(new PostInteractionEvent(userId, postId, PostInteractionEvent.Type.LIKE));
        }
        return state(postId, true);
    }

    /** Idempotent. */
    @RateLimited(action = "post-reaction")
    @Transactional
    public ReactionDtos.ReactionState unreact(long userId, ViewerContext v, long postId) {
        postService.requireViewable(postId, v);
        int removed = jdbc.update("DELETE FROM post_reactions WHERE post_id = :p AND user_id = :u",
                new MapSqlParameterSource("p", postId).addValue("u", userId));
        if (removed > 0) {
            events.publishEvent(new PostInteractionEvent(userId, postId, PostInteractionEvent.Type.UNLIKE));
        }
        return state(postId, false);
    }

    /**
     * Người đã thả tim, mới nhất trước. Như danh sách bình luận/follow: bỏ người không ACTIVE và người có quan hệ
     * chặn với viewer (reactionCount vẫn đếm họ).
     */
    @Transactional(readOnly = true)
    public CursorResponse<ReactionDtos.Reactor> list(ViewerContext v, long postId, String cursor, Integer size) {
        postService.requireViewable(postId, v);
        int limit = PageQuery.clampSize(size, PageQuery.DEFAULT_SIZE);
        CursorCodec.Cursor c = CursorCodec.decode(cursor);
        MapSqlParameterSource p = new MapSqlParameterSource("p", postId)
                .addValue("blocked", SqlArrays.bigint(v.blockedIds()), SqlArrays.arrayType())
                .addValue("limit", limit + 1);
        String after = "";
        if (c != null) {
            p.addValue("cTs", Jdbc.ts(c.createdAt())).addValue("cId", c.id());
            after = " AND (r.created_at, r.user_id) < (:cTs, :cId)";
        }
        List<ReactionDtos.Reactor> items = jdbc.query("SELECT r.created_at, " + UserSummary.columns("u", "u_")
                        + " FROM post_reactions r JOIN users u ON u.id = r.user_id WHERE r.post_id = :p"
                        + " AND u.status = 'ACTIVE' AND u.deleted_at IS NULL AND u.id <> ALL(:blocked)" + after
                        + " ORDER BY r.created_at DESC, r.user_id DESC LIMIT :limit", p,
                (rs, i) -> new ReactionDtos.Reactor(UserSummary.map(rs, "u_"), Jdbc.instant(rs, "created_at")));
        String next = null;
        if (items.size() > limit) {
            items = items.subList(0, limit);
            ReactionDtos.Reactor last = items.get(limit - 1);
            next = CursorCodec.encode(last.reactedAt(), last.user().id());
        }
        return new CursorResponse<>(items, next);
    }

    private ReactionDtos.ReactionState state(long postId, boolean reacted) {
        Integer count = jdbc.queryForObject("SELECT reaction_count FROM posts WHERE id = :p",
                new MapSqlParameterSource("p", postId), Integer.class);
        return new ReactionDtos.ReactionState(postId, reacted, count == null ? 0 : count);
    }
}
