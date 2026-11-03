package com.techmarket.feed.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContextFactory;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Feed")
@RestController
@RequestMapping("/api/v1/feed")
public class FeedController {

    private final PostQueryService postQueryService;
    private final ViewerContextFactory viewerFactory;

    public FeedController(PostQueryService postQueryService, ViewerContextFactory viewerFactory) {
        this.postQueryService = postQueryService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "FEED-01 Bảng tin", description = "Phân trang cursor; 400 VALIDATION_ERROR khi cursor sai")
    @GetMapping
    public ApiResponse<CursorResponse<PostDtos.PostSummary>> feed(@CurrentUser AuthUser user,
                                                                  @RequestParam(required = false) String cursor,
                                                                  @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(postQueryService.feed(viewerFactory.of(user), cursor, size));
    }
}
