package com.techmarket.post.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.service.ShareService;
import com.techmarket.post.service.ViewerContextFactory;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Posts")
@RestController
@RequestMapping("/api/v1")
public class ShareController {

    private final ShareService shareService;
    private final ViewerContextFactory viewerFactory;

    public ShareController(ShareService shareService, ViewerContextFactory viewerFactory) {
        this.shareService = shareService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "Chia sẻ bài lên trang cá nhân hoặc vào nhóm",
            description = "404 POST_NOT_FOUND, 400 VALIDATION_ERROR (bài từ nhóm riêng tư), 403 NOT_GROUP_MEMBER/GROUP_LOCKED")
    @PostMapping("/posts/{id}/shares")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<PostDtos.PostSummary> share(@CurrentUser AuthUser user, @PathVariable long id,
                                                   @Valid @RequestBody(required = false) PostDtos.ShareRequest req) {
        PostDtos.ShareRequest body = req == null ? new PostDtos.ShareRequest(null, null, null) : req;
        return ApiResponse.ok(shareService.share(user.id(), viewerFactory.of(user), id, body));
    }

    @Operation(summary = "Xóa lượt chia sẻ", description = "Người chia sẻ hoặc Admin. 403 FORBIDDEN, 404 NOT_FOUND")
    @DeleteMapping("/shares/{id}")
    public ResponseEntity<Void> delete(@CurrentUser AuthUser user, @PathVariable long id) {
        shareService.delete(user, id);
        return ResponseEntity.noContent().build();
    }
}
