package com.techmarket.post.service;

import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.group.service.GroupPermissionService;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.entity.Post;
import com.techmarket.post.entity.PostVisibility;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Chia sẻ bài lên trang cá nhân hoặc vào nhóm. Người xem lượt chia sẻ vẫn phải xem được bài gốc (5.4), nên
 * chia sẻ không làm lộ bài "Bạn bè" hay bài nhóm riêng tư. Không cho chia sẻ bài từ nhóm riêng tư.
 */
@Service
public class ShareService {

    private final NamedParameterJdbcTemplate jdbc;
    private final PostService postService;
    private final PostQueryService postQueryService;
    private final GroupPermissionService groupPermission;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;

    public ShareService(NamedParameterJdbcTemplate jdbc, PostService postService, PostQueryService postQueryService,
                        GroupPermissionService groupPermission, ApplicationEventPublisher events, TimeProvider time) {
        this.jdbc = jdbc;
        this.postService = postService;
        this.postQueryService = postQueryService;
        this.groupPermission = groupPermission;
        this.events = events;
        this.time = time;
    }

    /** Dùng chung giới hạn "post-create" (20 lượt / giờ) với đăng bài. */
    @RateLimited(action = "post-create")
    @Transactional
    public PostDtos.PostSummary share(long userId, ViewerContext v, long postId, PostDtos.ShareRequest req) {
        Post post = postService.requireViewable(postId, v);
        if (post.getGroupId() != null && groupPermission.requireGroup(post.getGroupId()).isPrivate()) {
            throw BusinessException.validation("postId", "Không thể chia sẻ bài từ nhóm riêng tư");
        }
        PostVisibility visibility = req.visibility() == null ? PostVisibility.PUBLIC : req.visibility();
        String groupName = null;
        if (req.groupId() != null) {
            groupName = groupPermission.requireWritableGroup(req.groupId()).name();
            groupPermission.requireMember(req.groupId(), userId);
            visibility = PostVisibility.PUBLIC;
        }
        String caption = req.caption() == null || req.caption().isBlank() ? null : req.caption().trim();
        long shareId = jdbc.queryForObject("""
                INSERT INTO post_shares (user_id, post_id, group_id, caption, visibility, created_at)
                VALUES (:u, :p, :g, :caption, :vis, :now) RETURNING id""",
                new MapSqlParameterSource("u", userId).addValue("p", postId).addValue("g", req.groupId())
                        .addValue("caption", caption).addValue("vis", visibility.name())
                        .addValue("now", Jdbc.ts(time.now())), Long.class);
        Map<String, Object> data = new HashMap<>();
        data.put("postTitle", post.getTitle());
        data.put("shareId", shareId);
        if (groupName != null) {
            data.put("groupName", groupName);
        }
        events.publishEvent(new NotificationEvent(post.getAuthorId(), NotificationEvent.POST_SHARED, userId, "POST",
                postId, data));
        return postQueryService.shareItem(shareId, postId, v);
    }

    /** Người chia sẻ hoặc Admin xóa lượt chia sẻ (xóa mềm). */
    @Transactional
    public void delete(AuthUser user, long shareId) {
        List<Long> owner = jdbc.queryForList("SELECT user_id FROM post_shares WHERE id = :id AND deleted_at IS NULL",
                new MapSqlParameterSource("id", shareId), Long.class);
        if (owner.isEmpty()) {
            throw new BusinessException(ErrorCode.NOT_FOUND);
        }
        if (owner.get(0) != user.id() && !user.isAdmin()) {
            throw new BusinessException(ErrorCode.FORBIDDEN);
        }
        jdbc.update("UPDATE post_shares SET deleted_at = :now WHERE id = :id",
                new MapSqlParameterSource("id", shareId).addValue("now", Jdbc.ts(time.now())));
    }
}
