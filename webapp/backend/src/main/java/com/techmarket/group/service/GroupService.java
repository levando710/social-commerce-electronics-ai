package com.techmarket.group.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.group.dto.GroupDtos;
import com.techmarket.group.entity.GroupRole;
import com.techmarket.group.entity.JoinRequestStatus;
import com.techmarket.group.repository.GroupMemberRepository;
import com.techmarket.group.repository.GroupQueries;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.notification.event.NotificationType;
import com.techmarket.post.entity.Post;
import com.techmarket.post.repository.PostRepository;
import com.techmarket.post.service.PostService;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import lombok.RequiredArgsConstructor;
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

import static com.techmarket.group.entity.GroupRole.ADMIN;
import static com.techmarket.group.entity.GroupRole.MEMBER;
import static com.techmarket.group.entity.GroupRole.OWNER;

/** GRP-01..18 (trừ GRP-16 — PostQueryService). */
@Service
@RequiredArgsConstructor
public class GroupService {

    private final NamedParameterJdbcTemplate jdbc;
    private final GroupPermissionService perm;
    private final UploadService uploadService;
    private final PostRepository postRepository;
    private final PostService postService;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;
    private final GroupQueries queries;
    private final GroupMemberRepository members;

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
        return queries.detail(id, userId);
    }

    /** GRP-02. */
    @Transactional
    public GroupDtos.GroupDetail update(long userId, long groupId, GroupDtos.UpdateGroup req) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        if (req.coverUrl() != null && !req.coverUrl().equals(queries.coverUrl(groupId))) {
            uploadService.assertOwnedUrls(userId, List.of(req.coverUrl()), UploadPurpose.GROUP);
        }
        jdbc.update("""
                UPDATE groups SET name = :name, description = :desc, cover_url = :cover, updated_at = :now
                WHERE id = :id""", new MapSqlParameterSource("name", req.name().trim())
                .addValue("desc", req.description()).addValue("cover", req.coverUrl())
                .addValue("now", Jdbc.ts(time.now())).addValue("id", g.id()));
        return queries.detail(groupId, userId);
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
        if (req.privacy() != null) {
            events.publishEvent(new GroupPostAccessChangedEvent(groupId));
        }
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
        events.publishEvent(new GroupPostAccessChangedEvent(groupId));
    }

    // ===== Xem =====

    /** GRP-17: LOCKED chỉ thành viên & Admin hệ thống xem được. */
    @Transactional(readOnly = true)
    public GroupDtos.GroupDetail detail(AuthUser user, long groupId) {
        requireReadable(user, groupId);
        return queries.detail(groupId, user == null ? -1 : user.id());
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
        return queries.list(user == null ? -1 : user.id(), joined, user != null && user.isAdmin(), q, page);
    }

    /** GRP-10: OWNER, ADMIN rồi MEMBER theo joined_at. */
    @Transactional(readOnly = true)
    public PageResponse<GroupDtos.Member> members(AuthUser user, long groupId, String role, String q, PageQuery page) {
        requireContentAccess(user, groupId);
        GroupRole r = null;
        if (role != null && !role.isBlank()) {
            r = GroupRole.parse(role);
            if (r == null) {
                throw BusinessException.validation("role", "role phải là OWNER, ADMIN hoặc MEMBER");
            }
        }
        return queries.members(groupId, r, q, page);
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
            members.addMember(groupId, userId, time.now());
            return new GroupDtos.JoinResult("JOINED", null);
        }
        Long requestId = jdbc.queryForObject("""
                INSERT INTO group_join_requests (group_id, user_id, message, status, created_at)
                VALUES (:g, :u, :msg, 'PENDING', :now) RETURNING id""", p, Long.class);
        for (Long manager : perm.managerIds(groupId)) {
            events.publishEvent(new NotificationEvent(manager, NotificationType.GROUP_JOIN_REQUESTED, userId, "GROUP",
                    groupId, Map.of("groupName", g.name(), "requestId", requestId)));
        }
        return new GroupDtos.JoinResult(JoinRequestStatus.PENDING.name(), requestId);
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
        String st = status == null || status.isBlank() ? JoinRequestStatus.PENDING.name() : status;
        if (!JoinRequestStatus.isValid(st)) {
            throw BusinessException.validation("status", "status không hợp lệ");
        }
        return queries.requests(groupId, st, page);
    }

    /** GRP-09. */
    @Transactional
    public GroupDtos.RequestResult review(long userId, long groupId, long requestId, boolean approve) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireAdminOrOwner(groupId, userId);
        JoinRequestStatus decision = approve ? JoinRequestStatus.APPROVED : JoinRequestStatus.REJECTED;
        MapSqlParameterSource p = new MapSqlParameterSource("id", requestId).addValue("g", groupId)
                .addValue("by", userId).addValue("now", Jdbc.ts(time.now()))
                .addValue("st", decision.name());
        List<Map<String, Object>> rows = jdbc.queryForList(
                "SELECT user_id, status FROM group_join_requests WHERE id = :id AND group_id = :g FOR UPDATE", p);
        if (rows.isEmpty()) {
            throw new BusinessException(ErrorCode.REQUEST_NOT_FOUND);
        }
        if (!JoinRequestStatus.PENDING.name().equals(rows.get(0).get("status"))) {
            throw new BusinessException(ErrorCode.REQUEST_ALREADY_HANDLED);
        }
        long requester = ((Number) rows.get(0).get("user_id")).longValue();
        jdbc.update("""
                UPDATE group_join_requests SET status = :st, reviewed_by = :by, reviewed_at = :now WHERE id = :id""", p);
        if (approve) {
            members.addMember(groupId, requester, time.now());
        }
        events.publishEvent(new NotificationEvent(requester, approve ? NotificationType.GROUP_JOIN_APPROVED
                : NotificationType.GROUP_JOIN_REJECTED, userId, "GROUP", groupId, Map.of("groupName", g.name())));
        return new GroupDtos.RequestResult(requestId, decision.name());
    }

    // ===== Thành viên & quyền =====

    /** GRP-11. */
    @Transactional
    public GroupDtos.RoleResult changeRole(long userId, long groupId, long targetId, GroupRole role) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        GroupRole myRole = perm.requireAdminOrOwner(groupId, userId);
        GroupRole targetRole = requireTargetMember(groupId, targetId);
        if (targetRole == OWNER || role == OWNER) {
            throw new BusinessException(ErrorCode.CANNOT_CHANGE_OWNER);
        }
        if (role == targetRole) {
            return new GroupDtos.RoleResult(targetId, role);
        }
        if (targetRole == ADMIN && role == MEMBER && myRole != OWNER) {
            throw new BusinessException(ErrorCode.ONLY_OWNER_CAN_DEMOTE);
        }
        members.setRole(groupId, targetId, role);
        events.publishEvent(new NotificationEvent(targetId, NotificationType.GROUP_ROLE_CHANGED, userId, "GROUP",
                groupId, Map.of("groupName", g.name(), "role", role.name())));
        return new GroupDtos.RoleResult(targetId, role);
    }

    /** GRP-12. */
    @Transactional
    public GroupDtos.OwnerResult transfer(long userId, long groupId, long newOwnerId) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        perm.requireOwner(groupId, userId);
        if (perm.roleOf(groupId, newOwnerId) != ADMIN) {
            throw new BusinessException(ErrorCode.NEW_OWNER_MUST_BE_ADMIN);
        }
        members.setRole(groupId, userId, ADMIN);
        members.setRole(groupId, newOwnerId, OWNER);
        jdbc.update("UPDATE groups SET owner_id = :o, updated_at = :now WHERE id = :g",
                new MapSqlParameterSource("o", newOwnerId).addValue("g", groupId).addValue("now", Jdbc.ts(time.now())));
        events.publishEvent(new NotificationEvent(newOwnerId, NotificationType.GROUP_OWNERSHIP_TRANSFERRED, userId,
                "GROUP", groupId, Map.of("groupName", g.name())));
        return new GroupDtos.OwnerResult(newOwnerId);
    }

    /** GRP-13: bài cũ giữ nguyên (Q16). */
    @Transactional
    public void removeMember(long userId, long groupId, long targetId) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        GroupRole myRole = perm.requireAdminOrOwner(groupId, userId);
        if (targetId == userId) {
            throw BusinessException.validation("userId", "Dùng API rời nhóm để tự rời nhóm");
        }
        GroupRole targetRole = requireTargetMember(groupId, targetId);
        assertCanRemove(myRole, targetRole);
        members.deleteMember(groupId, targetId);
        events.publishEvent(new NotificationEvent(targetId, NotificationType.GROUP_MEMBER_REMOVED, userId, "GROUP",
                groupId, Map.of("groupName", g.name(), "banned", false)));
    }

    /** GRP-14 cấm. */
    @Transactional
    public void ban(long userId, long groupId, GroupDtos.BanRequest req) {
        GroupPermissionService.GroupInfo g = perm.requireWritableGroup(groupId);
        GroupRole myRole = perm.requireAdminOrOwner(groupId, userId);
        long targetId = req.userId();
        if (targetId == userId) {
            throw BusinessException.validation("userId", "Không thể tự cấm chính mình");
        }
        if (!Boolean.TRUE.equals(jdbc.queryForObject(
                "SELECT EXISTS (SELECT 1 FROM users WHERE id = :u AND deleted_at IS NULL)",
                new MapSqlParameterSource("u", targetId), Boolean.class))) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
        GroupRole targetRole = perm.roleOf(groupId, targetId);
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
            members.deleteMember(groupId, targetId);
        }
        jdbc.update("""
                UPDATE group_join_requests SET status = 'CANCELLED'
                WHERE group_id = :g AND user_id = :u AND status = 'PENDING'""", p);
        events.publishEvent(new NotificationEvent(targetId, NotificationType.GROUP_MEMBER_REMOVED, userId, "GROUP",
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
        events.publishEvent(new NotificationEvent(post.getAuthorId(), NotificationType.GROUP_POST_REMOVED, userId,
                "GROUP", groupId, data));
    }

    /** GRP-18: được rời kể cả khi nhóm LOCKED. */
    @Transactional
    public void leave(long userId, long groupId) {
        perm.requireGroup(groupId);
        GroupRole role = requireTargetMember(groupId, userId);
        if (role == OWNER) {
            throw new BusinessException(ErrorCode.OWNER_MUST_TRANSFER_FIRST);
        }
        members.deleteMember(groupId, userId);
    }

    // ===== Nội bộ =====

    private GroupRole requireTargetMember(long groupId, long userId) {
        GroupRole role = perm.roleOf(groupId, userId);
        if (role == null) {
            throw BusinessException.withStatus(ErrorCode.NOT_GROUP_MEMBER, HttpStatus.NOT_FOUND);
        }
        return role;
    }

    /** Không xóa/cấm OWNER; ADMIN không xóa/cấm ADMIN. */
    private static void assertCanRemove(GroupRole myRole, GroupRole targetRole) {
        if (targetRole == OWNER || (myRole == ADMIN && targetRole == ADMIN)) {
            throw new BusinessException(ErrorCode.CANNOT_REMOVE_ADMIN);
        }
    }
}
