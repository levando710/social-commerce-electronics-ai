package com.techmarket.user.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.messaging.service.PresenceService;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.entity.PostStatus;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.social.dto.SocialDtos;
import com.techmarket.social.service.BlockService;
import com.techmarket.social.service.FollowService;
import com.techmarket.user.dto.UserDtos;
import com.techmarket.user.dto.UserProfileResponse;
import com.techmarket.user.dto.UserSummary;
import com.techmarket.user.service.UserService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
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
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@Tag(name = "Users & Social")
@RestController
@RequestMapping("/api/v1/users")
public class UserController {

    private final UserService userService;
    private final FollowService followService;
    private final BlockService blockService;
    private final PostQueryService postQueryService;
    private final ViewerContextFactory viewerFactory;
    private final PresenceService presenceService;

    public UserController(UserService userService, FollowService followService, BlockService blockService,
                          PostQueryService postQueryService, ViewerContextFactory viewerFactory,
                          PresenceService presenceService) {
        this.presenceService = presenceService;
        this.userService = userService;
        this.followService = followService;
        this.blockService = blockService;
        this.postQueryService = postQueryService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "USER-01 Cập nhật hồ sơ")
    @PutMapping("/me")
    public ApiResponse<UserProfileResponse> updateProfile(@CurrentUser AuthUser user,
                                                          @Valid @RequestBody UserDtos.UpdateProfile req) {
        return ApiResponse.ok(userService.updateProfile(user.id(), req));
    }

    @Operation(summary = "USER-02 Đổi ảnh đại diện / ảnh bìa", description = "400 INVALID_IMAGE_URL")
    @PatchMapping("/me/images")
    public ApiResponse<UserDtos.Images> updateImages(@CurrentUser AuthUser user,
                                                     @Valid @RequestBody UserDtos.UpdateImages req) {
        return ApiResponse.ok(userService.updateImages(user.id(), req));
    }

    @Operation(summary = "POST-07 Bài của tôi")
    @GetMapping("/me/posts")
    public ApiResponse<PageResponse<PostDtos.PostSummary>> myPosts(@CurrentUser AuthUser user,
                                                                   @RequestParam(required = false) PostStatus status,
                                                                   @RequestParam(required = false) Integer page,
                                                                   @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(postQueryService.myPosts(viewerFactory.of(user), status, PageQuery.of(page, size)));
    }

    @Operation(summary = "SOC-04 Bạn bè (follow chéo)")
    @GetMapping("/me/friends")
    public ApiResponse<PageResponse<UserSummary>> friends(@CurrentUser AuthUser user,
                                                          @RequestParam(required = false) String q,
                                                          @RequestParam(required = false) Integer page,
                                                          @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(followService.friends(user.id(), q, PageQuery.of(page, size)));
    }

    @Operation(summary = "SOC-07 Bài đã lưu")
    @GetMapping("/me/saved-posts")
    public ApiResponse<PageResponse<PostDtos.PostSummary>> savedPosts(@CurrentUser AuthUser user,
                                                                      @RequestParam(required = false) Integer page,
                                                                      @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(postQueryService.savedPosts(viewerFactory.of(user), PageQuery.of(page, size)));
    }

    @Operation(summary = "BLK-03 Danh sách đã chặn")
    @GetMapping("/me/blocks")
    public ApiResponse<PageResponse<SocialDtos.BlockedUser>> blocks(@CurrentUser AuthUser user,
                                                                   @RequestParam(required = false) Integer page,
                                                                   @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(blockService.list(user.id(), PageQuery.of(page, size)));
    }

    @Operation(summary = "Trạng thái hoạt động", description = "ids: tối đa 100 người. Cần đăng nhập. Người có quan hệ "
            + "chặn luôn trả online=false, lastSeenAt=null. Thay đổi realtime đẩy qua /user/queue/presence")
    @GetMapping("/presence")
    public ApiResponse<List<PresenceService.Presence>> presence(@CurrentUser AuthUser user,
                                                               @RequestParam List<Long> ids) {
        if (user == null) {
            throw new BusinessException(ErrorCode.UNAUTHORIZED);
        }
        return ApiResponse.ok(presenceService.presence(user.id(), ids));
    }

    @Operation(summary = "USER-03 Trang cá nhân", description = "404 USER_NOT_FOUND (kể cả khi có quan hệ chặn)")
    @GetMapping("/{id}")
    public ApiResponse<UserDtos.PublicProfile> profile(@CurrentUser AuthUser user, @PathVariable long id) {
        return ApiResponse.ok(userService.profile(id, viewerFactory.of(user)));
    }

    @Operation(summary = "USER-04 Bài đăng của người dùng")
    @GetMapping("/{id}/posts")
    public ApiResponse<PageResponse<PostDtos.PostSummary>> userPosts(@CurrentUser AuthUser user, @PathVariable long id,
                                                                     @RequestParam(required = false) PostStatus status,
                                                                     @RequestParam(required = false) Integer page,
                                                                     @RequestParam(required = false) Integer size) {
        if (status != null && status != PostStatus.AVAILABLE && status != PostStatus.SOLD) {
            throw BusinessException.validation("status", "status phải là AVAILABLE hoặc SOLD");
        }
        PageQuery pq = PageQuery.of(page, size);
        ViewerContext v = viewerFactory.of(user);
        userService.requireViewable(id, v);
        return ApiResponse.ok(postQueryService.userPosts(v, id, status, pq));
    }

    @Operation(summary = "Dòng thời gian trang cá nhân", description = "Bài đang bán / đã bán và các lượt chia sẻ "
            + "của người dùng, phân trang cursor. 404 USER_NOT_FOUND")
    @GetMapping("/{id}/timeline")
    public ApiResponse<CursorResponse<PostDtos.PostSummary>> timeline(@CurrentUser AuthUser user, @PathVariable long id,
                                                                      @RequestParam(required = false) String cursor,
                                                                      @RequestParam(required = false) Integer size) {
        ViewerContext v = viewerFactory.of(user);
        userService.requireViewable(id, v);
        return ApiResponse.ok(postQueryService.timeline(v, id, cursor, size));
    }

    @Operation(summary = "SOC-03 Người theo dõi")
    @GetMapping("/{id}/followers")
    public ApiResponse<PageResponse<UserSummary>> followers(@CurrentUser AuthUser user, @PathVariable long id,
                                                            @RequestParam(required = false) Integer page,
                                                            @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(follows(user, id, true, page, size));
    }

    @Operation(summary = "SOC-03 Đang theo dõi")
    @GetMapping("/{id}/following")
    public ApiResponse<PageResponse<UserSummary>> following(@CurrentUser AuthUser user, @PathVariable long id,
                                                            @RequestParam(required = false) Integer page,
                                                            @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(follows(user, id, false, page, size));
    }

    @Operation(summary = "SOC-01 Theo dõi", description = "400 CANNOT_FOLLOW_SELF, 403 BLOCKED_RELATIONSHIP, "
            + "409 ALREADY_FOLLOWING")
    @PostMapping("/{id}/follow")
    public ApiResponse<SocialDtos.FollowResult> follow(@CurrentUser AuthUser user, @PathVariable long id) {
        return ApiResponse.ok(followService.follow(user.id(), id));
    }

    @Operation(summary = "SOC-02 Bỏ theo dõi", description = "404 NOT_FOLLOWING")
    @DeleteMapping("/{id}/follow")
    public ResponseEntity<Void> unfollow(@CurrentUser AuthUser user, @PathVariable long id) {
        followService.unfollow(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "BLK-01 Chặn", description = "400 CANNOT_BLOCK_SELF, 409 ALREADY_BLOCKED")
    @PostMapping("/{id}/block")
    public ResponseEntity<Void> block(@CurrentUser AuthUser user, @PathVariable long id) {
        blockService.block(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "BLK-02 Bỏ chặn", description = "404 NOT_BLOCKED")
    @DeleteMapping("/{id}/block")
    public ResponseEntity<Void> unblock(@CurrentUser AuthUser user, @PathVariable long id) {
        blockService.unblock(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    private PageResponse<UserSummary> follows(AuthUser user, long id, boolean followers, Integer page, Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        ViewerContext v = viewerFactory.of(user);
        userService.requireViewable(id, v);
        return followService.list(v, id, followers, pq);
    }
}
