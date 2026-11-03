package com.techmarket.comment.controller;

import com.techmarket.comment.dto.CommentDtos;
import com.techmarket.comment.service.CommentService;
import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.service.ViewerContextFactory;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Comments")
@RestController
@RequestMapping("/api/v1")
public class CommentController {

    private final CommentService commentService;
    private final ViewerContextFactory viewerFactory;

    public CommentController(CommentService commentService, ViewerContextFactory viewerFactory) {
        this.commentService = commentService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "CMT-01 Danh sách bình luận", description = "404 POST_NOT_FOUND")
    @GetMapping("/posts/{postId}/comments")
    public ApiResponse<PageResponse<CommentDtos.CommentItem>> list(@CurrentUser AuthUser user,
                                                                    @PathVariable long postId,
                                                                    @RequestParam(required = false) Long parentId,
                                                                    @RequestParam(required = false) Integer page,
                                                                    @RequestParam(required = false) Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        return ApiResponse.ok(commentService.list(viewerFactory.of(user), postId, parentId, pq));
    }

    @Operation(summary = "CMT-02 Bình luận", description = "403 BLOCKED_RELATIONSHIP/NOT_GROUP_MEMBER, "
            + "404 COMMENT_NOT_FOUND, 400 REPLY_DEPTH_EXCEEDED")
    @PostMapping("/posts/{postId}/comments")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<CommentDtos.CommentItem> create(@CurrentUser AuthUser user, @PathVariable long postId,
                                                       @Valid @RequestBody CommentDtos.CreateComment req) {
        return ApiResponse.ok(commentService.create(user.id(), viewerFactory.of(user), postId, req));
    }

    @Operation(summary = "CMT-03 Sửa bình luận", description = "403 NOT_COMMENT_OWNER")
    @PutMapping("/comments/{id}")
    public ApiResponse<CommentDtos.CommentItem> update(@CurrentUser AuthUser user, @PathVariable long id,
                                                       @Valid @RequestBody CommentDtos.UpdateComment req) {
        return ApiResponse.ok(commentService.update(user.id(), id, req));
    }

    @Operation(summary = "CMT-04 Xóa bình luận", description = "403 FORBIDDEN")
    @DeleteMapping("/comments/{id}")
    public ResponseEntity<Void> delete(@CurrentUser AuthUser user, @PathVariable long id) {
        commentService.delete(user, id);
        return ResponseEntity.noContent().build();
    }
}
