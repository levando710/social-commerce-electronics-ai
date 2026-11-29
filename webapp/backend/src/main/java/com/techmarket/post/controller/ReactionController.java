package com.techmarket.post.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.dto.ReactionDtos;
import com.techmarket.post.service.ReactionService;
import com.techmarket.post.service.ViewerContext;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Reactions")
@RestController
@RequestMapping("/api/v1/posts/{postId}/reactions")
@RequiredArgsConstructor
public class ReactionController {

    private final ReactionService reactionService;

    @Operation(summary = "Thả tim bài đăng (idempotent)",
            description = "400 VALIDATION_ERROR (type khác heart), 404 POST_NOT_FOUND")
    @PutMapping
    public ApiResponse<ReactionDtos.ReactionState> react(@CurrentUser AuthUser user, ViewerContext viewer,
            @PathVariable long postId, @RequestBody(required = false) ReactionDtos.ReactionRequest req) {
        return ApiResponse.ok(reactionService.react(user.id(), viewer, postId, req == null ? null : req.type()));
    }

    @Operation(summary = "Bỏ tim (idempotent)", description = "404 POST_NOT_FOUND")
    @DeleteMapping
    public ApiResponse<ReactionDtos.ReactionState> unreact(@CurrentUser AuthUser user, ViewerContext viewer,
                                                           @PathVariable long postId) {
        return ApiResponse.ok(reactionService.unreact(user.id(), viewer, postId));
    }

    @Operation(summary = "Người đã thả tim", description = "404 POST_NOT_FOUND")
    @GetMapping
    public ApiResponse<CursorResponse<ReactionDtos.Reactor>> list(ViewerContext viewer, @PathVariable long postId,
            @RequestParam(required = false) String cursor, @RequestParam(required = false) Integer limit) {
        return ApiResponse.ok(reactionService.list(viewer, postId, cursor, limit));
    }
}
