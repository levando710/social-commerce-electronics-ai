package com.techmarket.feed.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.feed.service.FeedService;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.service.ViewerContext;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Feed")
@RestController
@RequestMapping("/api/v1/feed")
@RequiredArgsConstructor
public class FeedController {

    private final FeedService feedService;

    @Operation(summary = "FEED-01 Bảng tin", description = "Phân trang cursor; 400 VALIDATION_ERROR khi cursor sai. "
            + "Với người đã đăng nhập, một phần của trang là bài gợi ý (recommendation khác null): "
            + "mỗi 10 mục gồm 4 bài thường, 3 gợi ý theo nội dung và 3 gợi ý của mô hình đồ thị")
    @GetMapping
    public ApiResponse<CursorResponse<PostDtos.PostSummary>> feed(ViewerContext viewer,
                                                                  @RequestParam(required = false) String cursor,
                                                                  @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(feedService.feed(viewer, cursor, size));
    }
}
