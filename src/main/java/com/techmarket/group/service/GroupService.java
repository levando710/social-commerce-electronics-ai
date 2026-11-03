package com.techmarket.group.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.SlugUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.group.dto.GroupDtos;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.post.entity.Post;
import com.techmarket.post.repository.PostRepository;
import com.techmarket.post.service.PostService;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import com.techmarket.user.dto.UserSummary;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

import static com.techmarket.group.service.GroupPermissionService.ADMIN;
import static com.techmarket.group.service.GroupPermissionService.MEMBER;
import static com.techmarket.group.service.GroupPermissionService.OWNER;

/** GRP-01..18 (trừ GRP-16 — PostQueryService). */
@Service
public class GroupService {

    private final NamedParameterJdbcTemplate jdbc;
    private final GroupPermissionService perm;
    private final UploadService uploadService;
    private final PostRepository postRepository;
    private final PostService postService;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;

    public GroupService(NamedParameterJdbcTemplate jdbc, GroupPermissionService perm, UploadService uploadService,
                        PostRepository postRepository, PostService postService, ApplicationEventPublisher events,
                        TimeProvider time) {
        this.jdbc = jdbc;
        this.perm = perm;
        this.uploadService = uploadService;
        this.postRepository = postRepository;
        this.postService = postService;
        this.events = events;
        this.time = time;
    }

    // ===== Tạo / sửa / giải tán =====

    /** GRP-01. autoApprove mặc định: PUBLIC → true, PRIVATE → false (Q23). */
    @RateLimited(action = "group-create")
    @Transactional
    public GroupDtos.GroupDetail create(long userId, GroupDtos.CreateGroup req) {
        if (req.coverUrl() != null) {
            uploadService.assertOwnedUrls(userId, List.of(req.coverUrl()), UploadPurpose.GROUP);
        }
        String privacy = req.privacy() == null ? "PUBLIC" : req.privacy();
        boolean autoApprove = req.autoApprove() != null ? req.autoApprove() : "PUBLIC".equals(privacy);
        Timestamp now = Jdbc.ts(time.now());
        Long id = jdbc.queryForObject("""
                INSERT INTO groups (name, description, cover_url, privacy, auto_approve, owner_id, member_count,
                  created_at, updated_at)
                VALUES (:name, :desc, :cover, :privacy, :auto, :owner, 1, :now, :now) RETURNING id""",
                new MapSqlParameterSource("name", req.name().trim()).addValue("desc", req.description())
                        .addValue("cover", req.coverUrl()).addValue("privacy", privacy).addValue("auto", autoApprove)
                        .addValue("owner", userId).addValue("now", now), Long.class);
        jdbc.update("INSERT INTO group_members (group_id, user_id, role, joined_at) VALUES (:g, :u, 'OWNER', :now)",
                new MapSqlParameterSource("g", id).addValue("u", userId).addValue("now", now));
        return detailOf(id, userId);
    }

    /** GRP-02. */
    @Transactional
    public GroupDtos.GroupDetail update(long userId, long groupId, GroupDtos.UpdateGroup req) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        if (req.coverUrl() != null && !req.coverUrl().equals(currentCover(groupId))) {
            uploadService.assertOwnedUrls(userId, List.of(req.coverUrl()), UploadPurpose.GROUP);
        }
        jdbc.update("""
                UPDATE groups SET name = :name, description = :desc, cover_url = :cover, updated_at = :now
                WHERE id = :id""", new MapSqlParameterSource("name", req.name().trim())
                .addValue("desc", req.description()).addValue("cover", req.coverUrl())
                .addValue("now", Jdbc.ts(time.now())).addValue("id", g.id()));
        return detailOf(groupId, userId);
    }

    /** GRP-03: PRIVATE → PUBLIC cần confirm; không tự đổi autoApprove, không tự duyệt yêu cầu chờ (Q15). */
    @Transactional
    public GroupDtos.SettingsResult settings(long userId, long groupId, GroupDtos.Settings req) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        String privacy = req.privacy() == null ? g.privacy() : req.privacy();
        if (g.isPrivate() && "PUBLIC".equals(privacy) && !Boolean.TRUE.equals(req.confirm())) {
            throw new BusinessException(ErrorCode.CONFIRMATION_REQUIRED);
        }
        boolean auto = req.autoApprove() == null ? g.autoApprove() : req.autoApprove();
        jdbc.update("UPDATE groups SET privacy = :p, auto_approve = :a, updated_at = :now WHERE id = :id",
                new MapSqlParameterSource("p", privacy).addValue("a", auto).addValue("now", Jdbc.ts(time.now()))
                        .addValue("id", groupId));
        return new GroupDtos.SettingsResult(privacy, auto);
    }

    /** GRP-04: xóa mềm nhóm, hủy yêu cầu chờ; bài trong nhóm tự ẩn qua quy tắc 5.4. */
    @Transactional
    public void dissolve(long userId, long groupId) {
        perm.requireWritableGroup(groupId);
        perm.requireOwner(groupId, userId);
        MapSqlParameterSource p = new MapSqlParameterSource("id", groupId).addValue("now", Jdbc.ts(time.now()));
        jdbc.update("UPDATE groups SET deleted_at = :now WHERE id = :id", p);
        jdbc.update("UPDATE group_join_requests SET status = 'CANCELLED' WHERE group_id = :id AND status = 'PENDING'", p);
    }

    // ===== Xem =====

    /** GRP-17: LOCKED chỉ thành viên & Admin hệ thống xem được. */
    @Transactional(readOnly = true)
    public GroupDtos.GroupDetail detail(AuthUser user, long groupId) {
        requireReadable(user, groupId);
        return detailOf(groupId, user == null ? -1 : user.id());
    }

    /** Nhóm chưa giải tán; LOCKED → 404 với người ngoài. Trả GroupInfo. */
    @Transactional(readOnly = true)
    public GroupPermissionService.GroupInfo requireReadable(AuthUser user, long groupId) {
        GroupPermissionService.GroupInfo g = perm.requireGroup(groupId);
        if (g.locked() && (user == null || (!user.isAdmin() && !perm.isMember(groupId, user.id())))) {
            throw new BusinessException(ErrorCode.GROUP_NOT_FOUND);
        }
        return g;
    }

    /** GRP-10, GRP-16: nhóm riêng tư chỉ thành viên / Admin hệ thống. */
    @Transactional(readOnly = true)
    public void requireContentAccess(AuthUser user, long groupId) {
        GroupPermissionService.GroupInfo g = requireReadable(user, groupId);
        if (g.isPrivate() && (user == null || (!user.isAdmin() && !perm.isMember(groupId, user.id())))) {
            throw new BusinessException(ErrorCode.PRIVATE_GROUP);
        }
    }

    /** GRP-05. */
    @Transactional(readOnly = true)
    public PageResponse<GroupDtos.GroupItem> list(AuthUser user, String q, boolean joined, PageQuery page) {
        if (joined && user == null) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }
        long viewer = user == null ? -1 : user.id();
        StringBuilder from = new StringBuilder(
                " FROM groups g LEFT JOIN group_members m ON m.group_id = g.id AND m.user_id = :viewer"
                        + " WHERE g.deleted_at IS NULL");
        MapSqlParameterSource p = new MapSqlParameterSource("viewer", viewer).addValue("limit", page.size())
                .addValue("offset", page.offset());
        if (joined) {
            from.append(" AND m.user_id IS NOT NULL");
        } else if (user == null || !user.isAdmin()) {
            from.append(" AND g.status = 'ACTIVE'");
        }
        if (q != null && !q.isBlank()) {
            from.append(" AND unaccent_immutable(g.name) ILIKE unaccent_immutable(:q)");
            p.addValue("q", "%" + SlugUtil.likeEscape(q.trim()) + "%");
        }
        List<GroupDtos.GroupItem> items = jdbc.query("SELECT g.id, g.name, g.cover_url, g.privacy, g.member_count,"
                + " m.role" + from + " ORDER BY g.member_count DESC, g.id DESC LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new GroupDtos.GroupItem(rs.getLong("id"), rs.getString("name"), rs.getString("cover_url"),
                        rs.getString("privacy"), rs.getInt("member_count"), rs.getString("role")));
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    /** GRP-10: OWNER, ADMIN rồi MEMBER theo joined_at. */
    @Transactional(readOnly = true)
    public PageResponse<GroupDtos.Member> members(AuthUser user, long groupId, String role, String q, PageQuery page) {
        requireContentAccess(user, groupId);
        StringBuilder from = new StringBuilder(
                " FROM group_members m JOIN users u ON u.id = m.user_id WHERE m.group_id = :g AND u.deleted_at IS NULL");
        MapSqlParameterSource p = new MapSqlParameterSource("g", groupId).addValue("limit", page.size())
                .addValue("offset", page.offset());
        if (role != null && !role.isBlank()) {
            if (!List.of(OWNER, ADMIN, MEMBER).contains(role)) {
                throw BusinessException.validation("role", "role phải là OWNER, ADMIN hoặc MEMBER");
            }
            from.append(" AND m.role = :role");
            p.addValue("role", role);
        }
        if (q != null && !q.isBlank()) {
            from.append(" AND unaccent_immutable(u.full_name) ILIKE unaccent_immutable(:q)");
            p.addValue("q", "%" + SlugUtil.likeEscape(q.trim()) + "%");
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

    // ===== Tham gia =====

    /** GRP-06. */
    @RateLimited(action = "group-join")
    @Transactional
    public GroupDtos.JoinResult join(long userId, long groupId, String message) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        MapSqlParameterSource p = new MapSqlParameterSource("g", groupId).addValue("u", userId)
                .addValue("msg", message).addValue("now", Jdbc.ts(time.now()));
        if (Boolean.TRUE.equals(jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM group_bans WHERE group_id = :g AND user_id = :u)", p, Boolean.class))) {
            throw new BusinessException(ErrorCode.BANNED_FROM_GROUP);
        }
        if (perm.isMember(groupId, userId)) {
            throw new BusinessException(ErrorCode.ALREADY_MEMBER);
        }
        if (Boolean.TRUE.equals(jdbc.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM group_join_requests WHERE group_id = :g AND user_id = :u
                  AND status = 'PENDING')""", p, Boolean.class))) {
            throw new BusinessException(ErrorCode.REQUEST_ALREADY_PENDING);
        }
        if (g.autoApprove()) {
            jdbc.update("""
                    INSERT INTO group_join_requests (group_id, user_id, message, status, reviewed_at, created_at)
                    VALUES (:g, :u, :msg, 'APPROVED', :now, :now)""", p);
            addMember(groupId, userId);
            return new GroupDtos.JoinResult("JOINED", null);
        }
        Long requestId = jdbc.queryForObject("""
                INSERT INTO group_join_requests (group_id, user_id, message, status, created_at)
                VALUES (:g, :u, :msg, 'PENDING', :now) RETURNING id""", p, Long.class);
        for (Long manager : perm.managerIds(groupId)) {
            events.publishEvent(new NotificationEvent(manager, NotificationEvent.GROUP_JOIN_REQUESTED, userId, "GROUP",
                    groupId, Map.of("groupName", g.name(), "requestId", requestId)));
        }
        return new GroupDtos.JoinResult("PENDING", requestId);
    }

    /** GRP-07. */
    @Transactional
    public void cancelRequest(long userId, long groupId) {
        perm.requireGroup(groupId);
        int n = jdbc.update("""
                UPDATE group_join_requests SET status = 'CANCELLED'
                WHERE group_id = :g AND user_id = :u AND status = 'PENDING'""",
                new MapSqlParameterSource("g", groupId).addValue("u", userId));
        if (n == 0) {
            throw new BusinessException(ErrorCode.REQUEST_NOT_FOUND);
        }
    }

    /** GRP-08. */
    @Transactional(readOnly = true)
    public PageResponse<GroupDtos.JoinRequestItem> requests(long userId, long groupId, String status, PageQuery page) {
        perm.requireGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        String st = status == null || status.isBlank() ? "PENDING" : status;
        if (!List.of("PENDING", "APPROVED", "REJECTED", "CANCELLED").contains(st)) {
            throw BusinessException.validation("status", "status không hợp lệ");
        }
        MapSqlParameterSource p = new MapSqlParameterSource("g", groupId).addValue("st", st)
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

    /** GRP-09. */
    @Transactional
    public GroupDtos.RequestResult review(long userId, long groupId, long requestId, boolean approve) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        MapSqlParameterSource p = new MapSqlParameterSource("id", requestId).addValue("g", groupId)
                .addValue("by", userId).addValue("now", Jdbc.ts(time.now()))
                .addValue("st", approve ? "APPROVED" : "REJECTED");
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT user_id, status FROM group_join_requests WHERE id = :id AND group_id = :g FOR UPDATE", p);
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.REQUEST_NOT_FOUND);
        }
        if (!"PENDING".equals(rows.get(0).get("status"))) {
            throw new BusinessException(ErrorCode.REQUEST_ALREADY_HANDLED);
        }
        long requester = ((Number) rows.get(0).get("user_id")).longValue();
        jdbc.update("""
                UPDATE group_join_requests SET status = :st, reviewed_by = :by, reviewed_at = :now WHERE id = :id""", p);
        if (approve) {
            addMember(groupId, requester);
        }
        events.publishEvent(new NotificationEvent(requester, approve ? NotificationEvent.GROUP_JOIN_APPROVED
                : NotificationEvent.GROUP_JOIN_REJECTED, userId, "GROUP", groupId, Map.of("groupName", g.name())));
        return new GroupDtos.RequestResult(requestId, approve ? "APPROVED" : "REJECTED");
    }

    // ===== Thành viên & quyền =====

    /** GRP-11. */
    @Transactional
    public GroupDtos.RoleResult changeRole(long userId, long groupId, long targetId, String role) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        String myRole = perm.requireAdminOrOwner(groupId, userId);
        String targetRole = requireTargetMember(groupId, targetId);
        if (OWNER.equals(targetRole) || OWNER.equals(role)) {
            throw new BusinessException(ErrorCode.CANNOT_CHANGE_OWNER);
        }
        if (role.equals(targetRole)) {
            return new GroupDtos.RoleResult(targetId, role);
        }
        if (ADMIN.equals(targetRole) && MEMBER.equals(role) && !OWNER.equals(myRole)) {
            throw new BusinessException(ErrorCode.ONLY_OWNER_CAN_DEMOTE);
        }
        setRole(groupId, targetId, role);
        events.publishEvent(new NotificationEvent(targetId, NotificationEvent.GROUP_ROLE_CHANGED, userId, "GROUP",
                groupId, Map.of("groupName", g.name(), "role", role)));
        return new GroupDtos.RoleResult(targetId, role);
    }

    /** GRP-12. */
    @Transactional
    public GroupDtos.OwnerResult transfer(long userId, long groupId, long newOwnerId) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireOwner(groupId, userId);
        if (!ADMIN.equals(perm.roleOf(groupId, newOwnerId))) {
            throw new BusinessException(ErrorCode.NEW_OWNER_MUST_BE_ADMIN);
        }
        setRole(groupId, userId, ADMIN);
        setRole(groupId, newOwnerId, OWNER);
        jdbc.update("UPDATE groups SET owner_id = :o, updated_at = :now WHERE id = :g",
                new MapSqlParameterSource("o", newOwnerId).addValue("g", groupId).addValue("now", Jdbc.ts(time.now())));
        events.publishEvent(new NotificationEvent(newOwnerId, NotificationEvent.GROUP_OWNERSHIP_TRANSFERRED, userId,
                "GROUP", groupId, Map.of("groupName", g.name())));
        return new GroupDtos.OwnerResult(newOwnerId);
    }

    /** GRP-13: bài cũ giữ nguyên (Q16). */
    @Transactional
    public void removeMember(long userId, long groupId, long targetId) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        String myRole = perm.requireAdminOrOwner(groupId, userId);
        if (targetId == userId) {
            throw BusinessException.validation("userId", "Dùng API rời nhóm để tự rời nhóm");
        }
        String targetRole = requireTargetMember(groupId, targetId);
        assertCanRemove(myRole, targetRole);
        deleteMember(groupId, targetId);
        events.publishEvent(new NotificationEvent(targetId, NotificationEvent.GROUP_MEMBER_REMOVED, userId, "GROUP",
                groupId, Map.of("groupName", g.name(), "banned", false)));
    }

    /** GRP-14 cấm. */
    @Transactional
    public void ban(long userId, long groupId, GroupDtos.BanRequest req) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        String myRole = perm.requireAdminOrOwner(groupId, userId);
        long targetId = req.userId();
        if (targetId == userId) {
            throw BusinessException.validation("userId", "Không thể tự cấm chính mình");
        }
        if (!Boolean.TRUE.equals(jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM users WHERE id = :u AND deleted_at IS NULL)",
                new MapSqlParameterSource("u", targetId), Boolean.class))) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
        String targetRole = perm.roleOf(groupId, targetId);
        if (targetRole != null) {
            assertCanRemove(myRole, targetRole);
        }
        MapSqlParameterSource p = new MapSqlParameterSource("g", groupId).addValue("u", targetId)
                .addValue("by", userId).addValue("reason", req.reason()).addValue("now", Jdbc.ts(time.now()));
        int n = jdbc.update("""
                INSERT INTO group_bans (group_id, user_id, banned_by, reason, created_at)
                VALUES (:g, :u, :by, :reason, :now) ON CONFLICT DO NOTHING""", p);
        if (n == 0) {
            throw new BusinessException(ErrorCode.ALREADY_BANNED);
        }
        if (targetRole != null) {
            deleteMember(groupId, targetId);
        }
        jdbc.update("""
                UPDATE group_join_requests SET status = 'CANCELLED'
                WHERE group_id = :g AND user_id = :u AND status = 'PENDING'""", p);
        events.publishEvent(new NotificationEvent(targetId, NotificationEvent.GROUP_MEMBER_REMOVED, userId, "GROUP",
                groupId, Map.of("groupName", g.name(), "banned", true)));
    }

    /** GRP-14 bỏ cấm: không tự thêm lại vào nhóm. */
    @Transactional
    public void unban(long userId, long groupId, long targetId) {
        perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        int n = jdbc.update("DELETE FROM group_bans WHERE group_id = :g AND user_id = :u",
                new MapSqlParameterSource("g", groupId).addValue("u", targetId));
        if (n == 0) {
            throw new BusinessException(ErrorCode.NOT_BANNED);
        }
    }

    /** GRP-15: xóa mềm bài (Q17). */
    @Transactional
    public void removePost(long userId, long groupId, long postId) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        Post post = postRepository.findActive(postId).filter(p -> Objects.equals(p.getGroupId(), groupId))
                .orElseThrow(() -> new BusinessException(ErrorCode.POST_NOT_FOUND));
        postService.softDelete(post);
        Map<String, Object> data = new HashMap<>();
        data.put("groupName", g.name());
        data.put("postTitle", post.getTitle());
        events.publishEvent(new NotificationEvent(post.getAuthorId(), NotificationEvent.GROUP_POST_REMOVED, userId,
                "GROUP", groupId, data));
    }

    /** GRP-18: được rời kể cả khi nhóm LOCKED. */
    @Transactional
    public void leave(long userId, long groupId) {
        perm.requireGroup(groupId);
        String role = requireTargetMember(groupId, userId);
        if (OWNER.equals(role)) {
            throw new BusinessException(ErrorCode.OWNER_MUST_TRANSFER_FIRST);
        }
        deleteMember(groupId, userId);
    }

    // ===== Nội bộ =====

    private String requireTargetMember(long groupId, long userId) {
        String role = perm.roleOf(groupId, userId);
        if (role == null) {
            throw BusinessException.withStatus(ErrorCode.NOT_GROUP_MEMBER, HttpStatus.NOT_FOUND);
        }
        return role;
    }

    /** Không xóa/cấm OWNER; ADMIN không xóa/cấm ADMIN. */
    private static void assertCanRemove(String myRole, String targetRole) {
        if (OWNER.equals(targetRole) || (ADMIN.equals(myRole) && ADMIN.equals(targetRole))) {
            throw new BusinessException(ErrorCode.CANNOT_REMOVE_ADMIN);
        }
    }

    private void addMember(long groupId, long userId) {
        int n = jdbc.update("""
                INSERT INTO group_members (group_id, user_id, role, joined_at) VALUES (:g, :u, 'MEMBER', :now)
                ON CONFLICT DO NOTHING""", new MapSqlParameterSource("g", groupId).addValue("u", userId)
                .addValue("now", Jdbc.ts(time.now())));
        if (n > 0) {
            jdbc.update("UPDATE groups SET member_count = member_count + 1 WHERE id = :g",
                    new MapSqlParameterSource("g", groupId));
        }
    }

    private void deleteMember(long groupId, long userId) {
        int n = jdbc.update("DELETE FROM group_members WHERE group_id = :g AND user_id = :u",
                new MapSqlParameterSource("g", groupId).addValue("u", userId));
        if (n > 0) {
            jdbc.update("UPDATE groups SET member_count = GREATEST(member_count - 1, 0) WHERE id = :g",
                    new MapSqlParameterSource("g", groupId));
        }
    }

    private void setRole(long groupId, long userId, String role) {
        jdbc.update("UPDATE group_members SET role = :r WHERE group_id = :g AND user_id = :u",
                new MapSqlParameterSource("r", role).addValue("g", groupId).addValue("u", userId));
    }

    private String currentCover(long groupId) {
        return jdbc.queryForObject("SELECT cover_url FROM groups WHERE id = :g",
                new MapSqlParameterSource("g", groupId), String.class);
    }

    private GroupDtos.GroupDetail detailOf(long groupId, long viewerId) {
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
}
