package com.techmarket.rating.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.post.service.ViewerContextFactory;
import com.techmarket.rating.dto.RatingDtos;
import com.techmarket.rating.service.RatingService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Ratings")
@RestController
@RequestMapping("/api/v1/users/{id}")
public class RatingController {

    private final RatingService ratingService;
    private final ViewerContextFactory viewerFactory;

    public RatingController(RatingService ratingService, ViewerContextFactory viewerFactory) {
        this.ratingService = ratingService;
        this.viewerFactory = viewerFactory;
    }

    @Operation(summary = "RATE-01 Đánh giá của người dùng")
    @GetMapping("/ratings")
    public ApiResponse<RatingDtos.RatingList> list(@CurrentUser AuthUser user, @PathVariable long id,
                                                   @RequestParam(required = false) Integer stars,
                                                   @RequestParam(required = false) Integer page,
                                                   @RequestParam(required = false) Integer size) {
        PageQuery pq = PageQuery.of(page, size);
        return ApiResponse.ok(ratingService.list(viewerFactory.of(user), id, stars, pq));
    }

    @Operation(summary = "RATE-02 Đánh giá / sửa đánh giá", description = "400 CANNOT_RATE_SELF/INVALID_STARS, "
            + "403 BLOCKED_RELATIONSHIP/RATING_NOT_ALLOWED")
    @PutMapping("/rating")
    public ApiResponse<RatingDtos.RateResult> rate(@CurrentUser AuthUser user, @PathVariable long id,
                                                   @Valid @RequestBody RatingDtos.RateRequest req) {
        return ApiResponse.ok(ratingService.rate(user.id(), id, req));
    }

    @Operation(summary = "RATE-03 Xóa đánh giá", description = "404 RATING_NOT_FOUND")
    @DeleteMapping("/rating")
    public ResponseEntity<Void> delete(@CurrentUser AuthUser user, @PathVariable long id) {
        ratingService.delete(user.id(), id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "RATE-04 Đánh giá của tôi cho người này", description = "404 RATING_NOT_FOUND")
    @GetMapping("/rating/me")
    public ApiResponse<RatingDtos.Rating> mine(@CurrentUser AuthUser user, @PathVariable long id) {
        return ApiResponse.ok(ratingService.mine(user.id(), id));
    }
}
