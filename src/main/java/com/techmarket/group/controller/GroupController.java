package com.techmarket.group.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.group.dto.GroupDtos;
import com.techmarket.group.service.GroupService;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContextFactory;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Groups")
@RestController
@RequestMapping("/api/v1/groups")
public class GroupController {

    private final GroupService groupService;
    private final PostQueryService postQueryService;
    private final ViewerContextFactory viewerFactory;

    public GroupController(GroupService groupService, PostQueryService postQueryService,
                           ViewerContextFactory viewerFactory) {
        this.groupService = groupService;
        this.postQueryService = postQueryService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "GRP-01 Tạo nhóm")
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<GroupDtos.GroupDetail> create(@CurrentUser AuthUser user,
                                                     @Valid @RequestBody GroupDtos.CreateGroup req) {
        return ApiResponse.ok(groupService.create(user.id(), req));
    }

    @Operation(summary = "GRP-05 Danh sách / tìm nhóm", description = "joined=true cần đăng nhập")
    @GetMapping
    public ApiResponse<PageResponse<GroupDtos.GroupItem>> list(@CurrentUser AuthUser user,
                                                               @RequestParam(required = false) String q,
                                                               @RequestParam(required = false) Boolean joined,
                                                               @RequestParam(required = false) Integer page,
                                                               @RequestParam(required = false) Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        return ApiResponse.ok(groupService.list(user, q, Boolean.TRUE.equals(joined), pq));
    }

    @Operation(summary = "GRP-17 Chi tiết nhóm", description = "404 GROUP_NOT_FOUND")
    @GetMapping("/{id}")
    public ApiResponse<GroupDtos.GroupDetail> detail(@CurrentUser AuthUser user, @PathVariable long id) {
        return ApiResponse.ok(groupService.detail(user, id));
    }

    @Operation(summary = "GRP-02 Sửa nhóm", description = "403 NOT_GROUP_ADMIN/GROUP_LOCKED")
    @PutMapping("/{id}")
    public ApiResponse<GroupDtos.GroupDetail> update(@CurrentUser AuthUser user, @PathVariable long id,
                                                     @Valid @RequestBody GroupDtos.UpdateGroup req) {
        return ApiResponse.ok(groupService.update(user.id(), id, req));
    }

    @Operation(summary = "GRP-03 Cài đặt quyền riêng tư / tự duyệt", description = "400 CONFIRMATION_REQUIRED")
    @PatchMapping("/{id}/settings")
    public ApiResponse<GroupDtos.SettingsResult> settings(@CurrentUser AuthUser user, @PathVariable long id,
                                                          @Valid @RequestBody GroupDtos.Settings req) {
        return ApiResponse.ok(groupService.settings(user.id(), id, req));
    }

    @Operation(summary = "GRP-04 Giải tán nhóm", description = "403 NOT_GROUP_OWNER")
    @DeleteMapping("/{id}")
    public ResponseEntity<Void> dissolve(@CurrentUser AuthUser user, @PathVariable long id) {
        groupService.dissolve(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "GRP-06 Tham gia nhóm", description = "403 BANNED_FROM_GROUP/GROUP_LOCKED, "
            + "409 ALREADY_MEMBER/REQUEST_ALREADY_PENDING")
    @PostMapping("/{id}/join")
    public ApiResponse<GroupDtos.JoinResult> join(@CurrentUser AuthUser user, @PathVariable long id,
                                                  @Valid @RequestBody(required = false) GroupDtos.JoinRequest req) {
        return ApiResponse.ok(groupService.join(user.id(), id, req == null ? null : req.message()));
    }

    @Operation(summary = "GRP-07 Hủy yêu cầu tham gia", description = "404 REQUEST_NOT_FOUND")
    @DeleteMapping("/{id}/join-requests/me")
    public ResponseEntity<Void> cancelRequest(@CurrentUser AuthUser user, @PathVariable long id) {
        groupService.cancelRequest(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "GRP-08 Yêu cầu tham gia")
    @GetMapping("/{id}/join-requests")
    public ApiResponse<PageResponse<GroupDtos.JoinRequestItem>> requests(@CurrentUser AuthUser user,
                                                                         @PathVariable long id,
                                                                         @RequestParam(required = false) String status,
                                                                         @RequestParam(required = false) Integer page,
                                                                         @RequestParam(required = false) Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        return ApiResponse.ok(groupService.requests(user.id(), id, status, pq));
    }

    @Operation(summary = "GRP-09 Duyệt yêu cầu", description = "409 REQUEST_ALREADY_HANDLED")
    @PostMapping("/{id}/join-requests/{requestId}/approve")
    public ApiResponse<GroupDtos.RequestResult> approve(@CurrentUser AuthUser user, @PathVariable long id,
                                                        @PathVariable long requestId) {
        return ApiResponse.ok(groupService.review(user.id(), id, requestId, true));
    }

    @Operation(summary = "GRP-09 Từ chối yêu cầu")
    @PostMapping("/{id}/join-requests/{requestId}/reject")
    public ApiResponse<GroupDtos.RequestResult> reject(@CurrentUser AuthUser user, @PathVariable long id,
                                                       @PathVariable long requestId) {
        return ApiResponse.ok(groupService.review(user.id(), id, requestId, false));
    }

    @Operation(summary = "GRP-10 Thành viên", description = "403 PRIVATE_GROUP")
    @GetMapping("/{id}/members")
    public ApiResponse<PageResponse<GroupDtos.Member>> members(@CurrentUser AuthUser user, @PathVariable long id,
                                                               @RequestParam(required = false) String role,
                                                               @RequestParam(required = false) String q,
                                                               @RequestParam(required = false) Integer page,
                                                               @RequestParam(required = false) Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        return ApiResponse.ok(groupService.members(user, id, role, q, pq));
    }

    @Operation(summary = "GRP-18 Rời nhóm", description = "400 OWNER_MUST_TRANSFER_FIRST")
    @DeleteMapping("/{id}/members/me")
    public ResponseEntity<Void> leave(@CurrentUser AuthUser user, @PathVariable long id) {
        groupService.leave(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "GRP-11 Đổi vai trò", description = "400 CANNOT_CHANGE_OWNER, 403 ONLY_OWNER_CAN_DEMOTE")
    @PatchMapping("/{id}/members/{userId}/role")
    public ApiResponse<GroupDtos.RoleResult> role(@CurrentUser AuthUser user, @PathVariable long id,
                                                  @PathVariable long userId,
                                                  @Valid @RequestBody GroupDtos.RoleRequest req) {
        return ApiResponse.ok(groupService.changeRole(user.id(), id, userId, req.role()));
    }

    @Operation(summary = "GRP-12 Chuyển quyền sở hữu", description = "400 NEW_OWNER_MUST_BE_ADMIN")
    @PostMapping("/{id}/transfer-ownership")
    public ApiResponse<GroupDtos.OwnerResult> transfer(@CurrentUser AuthUser user, @PathVariable long id,
                                                       @Valid @RequestBody GroupDtos.TransferRequest req) {
        return ApiResponse.ok(groupService.transfer(user.id(), id, req.newOwnerId()));
    }

    @Operation(summary = "GRP-13 Xóa thành viên", description = "403 CANNOT_REMOVE_ADMIN")
    @DeleteMapping("/{id}/members/{userId}")
    public ResponseEntity<Void> removeMember(@CurrentUser AuthUser user, @PathVariable long id,
                                             @PathVariable long userId) {
        groupService.removeMember(user.id(), id, userId);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "GRP-14 Cấm thành viên", description = "409 ALREADY_BANNED")
    @PostMapping("/{id}/bans")
    public ResponseEntity<Void> ban(@CurrentUser AuthUser user, @PathVariable long id,
                                    @Valid @RequestBody GroupDtos.BanRequest req) {
        groupService.ban(user.id(), id, req);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "GRP-14 Bỏ cấm", description = "404 NOT_BANNED")
    @DeleteMapping("/{id}/bans/{userId}")
    public ResponseEntity<Void> unban(@CurrentUser AuthUser user, @PathVariable long id, @PathVariable long userId) {
        groupService.unban(user.id(), id, userId);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "GRP-15 Gỡ bài khỏi nhóm")
    @DeleteMapping("/{id}/posts/{postId}")
    public ResponseEntity<Void> removePost(@CurrentUser AuthUser user, @PathVariable long id,
                                           @PathVariable long postId) {
        groupService.removePost(user.id(), id, postId);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "Bảng tin các nhóm đã tham gia", description = "Bài AVAILABLE + SOLD từ mọi nhóm của người "
            + "dùng, phân trang cursor; khách nhận danh sách rỗng")
    @GetMapping("/feed")
    public ApiResponse<CursorResponse<PostDtos.PostSummary>> joinedFeed(@CurrentUser AuthUser user,
                                                                        @RequestParam(required = false) String cursor,
                                                                        @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(postQueryService.joinedGroupsFeed(viewerFactory.of(user), cursor, size));
    }

    @Operation(summary = "GRP-16 Bảng tin nhóm", description = "403 PRIVATE_GROUP")
    @GetMapping("/{id}/posts")
    public ApiResponse<CursorResponse<PostDtos.PostSummary>> posts(@CurrentUser AuthUser user, @PathVariable long id,
                                                                   @RequestParam(required = false) String cursor,
                                                                   @RequestParam(required = false) Integer size) {
        groupService.requireContentAccess(user, id);
        return ApiResponse.ok(postQueryService.groupPosts(viewerFactory.of(user), id, cursor, size));
    }
}
