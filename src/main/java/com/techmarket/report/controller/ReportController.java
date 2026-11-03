package com.techmarket.report.controller;

import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.report.dto.ReportDtos;
import com.techmarket.report.service.ReportService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "Reports")
@RestController
@RequestMapping("/api/v1/reports")
public class ReportController {

    private final ReportService reportService;

    public ReportController(ReportService reportService) {
        this.reportService = reportService;
    }

    @Operation(summary = "RPT-01 Báo cáo vi phạm", description = "403 FORBIDDEN (Admin), 400 TOO_MANY_IMAGES/"
            + "CANNOT_REPORT_SELF, 404 TARGET_NOT_FOUND, 409 REPORT_ALREADY_PENDING")
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<ReportDtos.Created> create(@CurrentUser AuthUser user,
                                                  @Valid @RequestBody ReportDtos.CreateReport req) {
        return ApiResponse.ok(reportService.create(user, req));
    }

    @Operation(summary = "RPT-02 Báo cáo của tôi")
    @GetMapping("/me")
    public ApiResponse<PageResponse<ReportDtos.MyReport>> mine(@CurrentUser AuthUser user,
                                                               @RequestParam(required = false) String status,
                                                               @RequestParam(required = false) Integer page,
                                                               @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(reportService.mine(user.id(), status, PageQuery.of(page, size)));
    }
}
