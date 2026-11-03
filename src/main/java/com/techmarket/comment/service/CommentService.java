package com.techmarket.comment.service;

import com.techmarket.admin.service.AdminAuditService;
import com.techmarket.comment.dto.CommentDtos;
import com.techmarket.comment.entity.Comment;
import com.techmarket.comment.repository.CommentRepository;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.group.service.GroupPermissionService;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.post.entity.Post;
import com.techmarket.post.repository.PostRepository;
import com.techmarket.post.service.PostService;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.social.service.BlockService;
import com.techmarket.user.dto.UserSummary;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** CMT-01..04. */
@Service
public class CommentService {

    /** Bình luận hiển thị: chưa xóa, tác giả ACTIVE, không có quan hệ chặn với viewer. */
    private static final String VISIBLE = """
             c.deleted_at IS NULL AND u.deleted_at IS NULL AND u.status = 'ACTIVE'
             AND c.user_id <> ALL(:blocked) """;

    private final CommentRepository repository;
    private final PostService postService;
    private final PostRepository postRepository;
    private final BlockService blockService;
    private final GroupPermissionService groupPermission;
    private final AdminAuditService audit;
    private final NamedParameterJdbcTemplate jdbc;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;

    public CommentService(CommentRepository repository, PostService postService, PostRepository postRepository,
                          BlockService blockService, GroupPermissionService groupPermission, AdminAuditService audit,
                          NamedParameterJdbcTemplate jdbc, ApplicationEventPublisher events, TimeProvider time) {
        this.repository = repository;
        this.postService = postService;
        this.postRepository = postRepository;
        this.blockService = blockService;
        this.groupPermission = groupPermission;
        this.audit = audit;
        this.jdbc = jdbc;
        this.events = events;
        this.time = time;
    }

    /** CMT-01: gốc cũ nhất trước; có parentId → trả lời của bình luận đó. */
    @Transactional(readOnly = true)
    public PageResponse<CommentDtos.CommentItem> list(ViewerContext v, long postId, Long parentId, PageQuery page) {
        Post post = postService.requireViewable(postId, v);
        boolean canModerate = !v.isGuest() && (v.admin() || post.getAuthorId() == v.viewerId()
                || (post.getGroupId() != null && groupPermission.isAdminOrOwner(post.getGroupId(), v.viewerId())));
        MapSqlParameterSource p = new MapSqlParameterSource("postId", postId).addValue("parentId", parentId)
                .addValue("blocked", SqlArrays.bigint(v.blockedIds()), SqlArrays.arrayType())
                .addValue("vId", v.viewerId()).addValue("limit", page.size()).addValue("offset", page.offset());
        String from = " FROM comments c JOIN users u ON u.id = c.user_id WHERE c.post_id = :postId AND "
                + (parentId == null ? "c.parent_id IS NULL" : "c.parent_id = :parentId") + " AND " + VISIBLE;
        List<CommentDtos.CommentItem> items = jdbc.query("SELECT c.*, " + UserSummary.columns("u", "u_") + """
                , (SELECT count(*) FROM comments r JOIN users ru ON ru.id = r.user_id
                   WHERE r.post_id = c.post_id AND r.parent_id = c.id AND r.deleted_at IS NULL
                     AND ru.deleted_at IS NULL
                     AND ru.status = 'ACTIVE' AND r.user_id <> ALL(:blocked)) AS reply_count
                """ + from + " ORDER BY c.created_at ASC, c.id ASC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> toItem(rs.getLong("id"), UserSummary.map(rs, "u_"), rs.getString("content"),
                        Jdbc.longOrNull(rs, "parent_id"), rs.getLong("reply_count"), Jdbc.instant(rs, "created_at"),
                        Jdbc.instant(rs, "updated_at"), canModerate || rs.getLong("user_id") == v.viewerId()));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** CMT-02. */
    @RateLimited(action = "comment-write")
    @Transactional
    public CommentDtos.CommentItem create(long userId, ViewerContext v, long postId, CommentDtos.CreateComment req) {
        Post post = postService.requireViewable(postId, v);
        if (post.getGroupId() != null) {
            groupPermission.requireWritableGroup(post.getGroupId());
            groupPermission.requireMember(post.getGroupId(), userId);
        }
        blockService.assertNotBlocked(userId, post.getAuthorId());
        Comment parent = null;
        if (req.parentId() != null) {
            parent = repository.findActive(req.parentId())
                    .filter(c -> Objects.equals(c.getPostId(), postId))
                    .orElseThrow(() -> new BusinessException(ErrorCode.COMMENT_NOT_FOUND));
            blockService.assertNotBlocked(userId, parent.getUserId());
            if (parent.getParentId() != null) {
                throw new BusinessException(ErrorCode.REPLY_DEPTH_EXCEEDED);
            }
        }
        Instant now = time.now();
        Comment c = new Comment();
        c.setPostId(postId);
        c.setUserId(userId);
        c.setParentId(req.parentId());
        c.setContent(req.content().trim());
        c.setCreatedAt(now);
        c.setUpdatedAt(now);
        c = repository.save(c);
        postRepository.addCommentCount(postId, 1);

        Map<String, Object> data = new HashMap<>();
        data.put("postTitle", post.getTitle());
        data.put("commentId", c.getId());
        data.put("commentExcerpt", NotificationEvent.excerpt(c.getContent()));
        if (parent != null) {
            events.publishEvent(new NotificationEvent(parent.getUserId(), NotificationEvent.COMMENT_REPLIED, userId,
                    "POST", postId, data));
        }
        if (parent == null || !Objects.equals(parent.getUserId(), post.getAuthorId())) {
            events.publishEvent(new NotificationEvent(post.getAuthorId(), NotificationEvent.POST_COMMENTED, userId,
                    "POST", postId, data));
        }
        return item(c, true);
    }

    /** CMT-03. */
    @RateLimited(action = "comment-write")
    @Transactional
    public CommentDtos.CommentItem update(long userId, long commentId, CommentDtos.UpdateComment req) {
        Comment c = repository.findActive(commentId).orElseThrow(() -> new BusinessException(ErrorCode.COMMENT_NOT_FOUND));
        if (c.getUserId() != userId) {
            throw new BusinessException(ErrorCode.NOT_COMMENT_OWNER);
        }
        c.setContent(req.content().trim());
        c.setUpdatedAt(time.now());
        return item(c, true);
    }

    /** CMT-04: tác giả, chủ bài, OWNER/ADMIN nhóm, Admin hệ thống. */
    @Transactional
    public void delete(AuthUser user, long commentId) {
        Comment c = repository.findActive(commentId).orElseThrow(() -> new BusinessException(ErrorCode.COMMENT_NOT_FOUND));
        Post post = postRepository.findById(c.getPostId()).orElseThrow(() -> new BusinessException(ErrorCode.COMMENT_NOT_FOUND));
        boolean allowed = c.getUserId() == user.id() || post.getAuthorId() == user.id() || user.isAdmin()
                || (post.getGroupId() != null && groupPermission.isAdminOrOwner(post.getGroupId(), user.id()));
        if (!allowed) {
            throw new BusinessException(ErrorCode.FORBIDDEN);
        }
        softDelete(c);
        if (user.isAdmin() && c.getUserId() != user.id()) {
            audit.log("COMMENT_DELETED", "COMMENT", c.getId(), Map.of("deleted", false), Map.of("deleted", true), null);
        }
    }

    /** Xóa mềm bình luận (+ trả lời nếu là gốc) và giảm comment_count đúng số đã xóa. Dùng chung cho ADM-06. */
    @Transactional
    public int softDelete(Comment c) {
        Instant now = time.now();
        c.setDeletedAt(now);
        int deleted = 1;
        if (c.getParentId() == null) {
            deleted += repository.softDeleteReplies(c.getId(), now);
        }
        postRepository.addCommentCount(c.getPostId(), -deleted);
        return deleted;
    }

    private CommentDtos.CommentItem item(Comment c, boolean canDelete) {
        UserSummary author = jdbc.queryForObject("SELECT " + UserSummary.columns("u", "u_")
                + " FROM users u WHERE u.id = :id", new MapSqlParameterSource("id", c.getUserId()),
                (rs, i) -> UserSummary.map(rs, "u_"));
        return toItem(c.getId(), author, c.getContent(), c.getParentId(), 0, c.getCreatedAt(), c.getUpdatedAt(),
                canDelete);
    }

    private static CommentDtos.CommentItem toItem(long id, UserSummary user, String content, Long parentId,
                                                  long replyCount, Instant createdAt, Instant updatedAt,
                                                  boolean canDelete) {
        boolean edited = updatedAt != null && updatedAt.isAfter(createdAt.plus(Duration.ofSeconds(1)));
        return new CommentDtos.CommentItem(id, user, content, parentId, replyCount, edited, canDelete, createdAt);
    }
}
