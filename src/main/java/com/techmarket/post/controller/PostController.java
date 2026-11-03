package com.techmarket.post.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.entity.PostCondition;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.PostService;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.social.service.SavedPostService;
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

import java.util.List;

@Tag(name = "Posts")
@RestController
@RequestMapping("/api/v1/posts")
public class PostController {

    private final PostService postService;
    private final PostQueryService postQueryService;
    private final SavedPostService savedPostService;
    private final ViewerContextFactory viewerFactory;

    public PostController(PostService postService, PostQueryService postQueryService,
                          SavedPostService savedPostService, ViewerContextFactory viewerFactory) {
        this.postService = postService;
        this.postQueryService = postQueryService;
        this.savedPostService = savedPostService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "POST-01 Đăng bài", description = "400 INVALID_IMAGE_COUNT/INVALID_IMAGE_URL/MODEL_MISMATCH,"
            + " 404 CATEGORY/BRAND/MODEL/GROUP_NOT_FOUND, 403 GROUP_LOCKED/NOT_GROUP_MEMBER")
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<PostDtos.PostDetail> create(@CurrentUser AuthUser user,
                                                   @Valid @RequestBody PostDtos.PostRequest req) {
        return ApiResponse.ok(postService.create(user.id(), req));
    }

    @Operation(summary = "POST-08 Tìm kiếm", description = "400 INVALID_PRICE_RANGE")
    @GetMapping("/search")
    public ApiResponse<PageResponse<PostDtos.PostSummary>> search(
            @CurrentUser AuthUser user,
            @RequestParam(required = false) String q, @RequestParam(required = false) Long categoryId,
            @RequestParam(required = false) Long brandId, @RequestParam(required = false) Long modelId,
            @RequestParam(required = false) Long minPrice, @RequestParam(required = false) Long maxPrice,
            @RequestParam(required = false) List<PostCondition> condition,
            @RequestParam(required = false) String location, @RequestParam(required = false) String sort,
            @RequestParam(required = false) Integer page, @RequestParam(required = false) Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        return ApiResponse.ok(postQueryService.search(viewerFactory.of(user), new PostDtos.SearchParams(q, categoryId,
                brandId, modelId, minPrice, maxPrice, condition, location, sort), pq));
    }

    @Operation(summary = "POST-04 Chi tiết bài", description = "404 POST_NOT_FOUND")
    @GetMapping("/{id}")
    public ApiResponse<PostDtos.PostDetail> detail(@CurrentUser AuthUser user, @PathVariable long id) {
        return ApiResponse.ok(postService.view(user, id));
    }

    @Operation(summary = "POST-02 Sửa bài", description = "403 NOT_POST_OWNER, 409 POST_REMOVED_BY_ADMIN")
    @PutMapping("/{id}")
    public ApiResponse<PostDtos.PostDetail> update(@CurrentUser AuthUser user, @PathVariable long id,
                                                   @Valid @RequestBody PostDtos.PostRequest req) {
        return ApiResponse.ok(postService.update(user.id(), id, req));
    }

    @Operation(summary = "POST-03 Đổi quyền xem", description = "400 NOT_ALLOWED_IN_GROUP")
    @PatchMapping("/{id}/visibility")
    public ApiResponse<PostDtos.VisibilityResult> visibility(@CurrentUser AuthUser user, @PathVariable long id,
                                                             @Valid @RequestBody PostDtos.VisibilityRequest req) {
        return ApiResponse.ok(postService.changeVisibility(user.id(), id, req.visibility()));
    }

    @Operation(summary = "POST-05 Đổi trạng thái")
    @PatchMapping("/{id}/status")
    public ApiResponse<PostDtos.StatusResult> status(@CurrentUser AuthUser user, @PathVariable long id,
                                                     @Valid @RequestBody PostDtos.StatusRequest req) {
        return ApiResponse.ok(postService.changeStatus(user.id(), id, req.status()));
    }

    @Operation(summary = "POST-06 Xóa bài", description = "Chủ bài hoặc Admin. 403 NOT_POST_OWNER")
    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@CurrentUser AuthUser user, @PathVariable long id) {
        postService.delete(user, id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "SOC-05 Lưu bài", description = "404 POST_NOT_FOUND, 409 ALREADY_SAVED")
    @PostMapping("/{id}/save")
    public ResponseEntity<Void> save(@CurrentUser AuthUser user, @PathVariable long id) {
        savedPostService.save(viewerFactory.of(user), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "SOC-06 Bỏ lưu bài")
    @DeleteMapping("/{id}/save")
    public ResponseEntity<Void> unsave(@CurrentUser AuthUser user, @PathVariable long id) {
        savedPostService.unsave(user.id(), id);
        return ResponseEntity.noContent().build();
    }
}
