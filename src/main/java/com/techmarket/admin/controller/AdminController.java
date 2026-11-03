package com.techmarket.admin.controller;

import com.techmarket.admin.dto.AdminDtos;
import com.techmarket.admin.service.AdminCatalogService;
import com.techmarket.admin.service.AdminReportService;
import com.techmarket.admin.service.AdminStatsService;
import com.techmarket.admin.service.AdminUserService;
import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.format.annotation.DateTimeFormat;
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

import java.time.LocalDate;
import java.util.List;

/** /api/v1/admin/** — chỉ ADMIN (SecurityConfig). Không áp dụng rate limit theo user. */
@Tag(name = "Admin")
@RestController
@RequestMapping("/api/v1/admin")
public class AdminController {

    private final AdminUserService userService;
    private final AdminReportService reportService;
    private final AdminCatalogService catalogService;
    private final AdminStatsService statsService;

    public AdminController(AdminUserService userService, AdminReportService reportService,
                           AdminCatalogService catalogService, AdminStatsService statsService) {
        this.userService = userService;
        this.reportService = reportService;
        this.catalogService = catalogService;
        this.statsService = statsService;
    }

    // ===== Users =====

    @Operation(summary = "ADM-01 Danh sách người dùng")
    @GetMapping("/users")
    public ApiResponse<PageResponse<AdminDtos.UserRow>> users(@RequestParam(required = false) String q,
                                                              @RequestParam(required = false) UserStatus status,
                                                              @RequestParam(required = false) UserRole role,
                                                              @RequestParam(required = false) Integer page,
                                                              @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(userService.list(q, status, role, PageQuery.of(page, size)));
    }

    @Operation(summary = "ADM-03 Chi tiết người dùng")
    @GetMapping("/users/{id}")
    public ApiResponse<AdminDtos.UserDetail> user(@PathVariable long id) {
        return ApiResponse.ok(userService.detail(id));
    }

    @Operation(summary = "ADM-02 Khóa / mở khóa", description = "400 CANNOT_LOCK_ADMIN")
    @PatchMapping("/users/{id}/lock")
    public ApiResponse<AdminDtos.LockResult> lock(@CurrentUser AuthUser admin, @PathVariable long id,
                                                  @Valid @RequestBody AdminDtos.LockRequest req) {
        return ApiResponse.ok(userService.setLock(admin.id(), id, req));
    }

    // ===== Reports & groups =====

    @Operation(summary = "ADM-04 Danh sách báo cáo")
    @GetMapping("/reports")
    public ApiResponse<PageResponse<AdminDtos.ReportRow>> reports(@RequestParam(required = false) String status,
                                                                  @RequestParam(required = false) String targetType,
                                                                  @RequestParam(required = false) String reason,
                                                                  @RequestParam(required = false) Integer page,
                                                                  @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(reportService.list(status, targetType, reason, PageQuery.of(page, size)));
    }

    @Operation(summary = "ADM-05 Chi tiết báo cáo")
    @GetMapping("/reports/{id}")
    public ApiResponse<AdminDtos.ReportDetail> report(@PathVariable long id) {
        return ApiResponse.ok(reportService.detail(id));
    }

    @Operation(summary = "ADM-06 Xử lý báo cáo", description = "400 ACTION_NOT_VALID_FOR_TARGET, "
            + "409 REPORT_ALREADY_HANDLED")
    @PostMapping("/reports/{id}/resolve")
    public ApiResponse<AdminDtos.HandleResult> resolve(@CurrentUser AuthUser admin, @PathVariable long id,
                                                       @Valid @RequestBody AdminDtos.ResolveRequest req) {
        return ApiResponse.ok(reportService.resolve(admin.id(), id, req));
    }

    @Operation(summary = "ADM-06 Từ chối báo cáo")
    @PostMapping("/reports/{id}/reject")
    public ApiResponse<AdminDtos.HandleResult> reject(@CurrentUser AuthUser admin, @PathVariable long id,
                                                      @Valid @RequestBody(required = false) AdminDtos.RejectRequest req) {
        return ApiResponse.ok(reportService.reject(admin.id(), id, req == null ? null : req.note()));
    }

    @Operation(summary = "Khóa / mở khóa nhóm")
    @PatchMapping("/groups/{id}/lock")
    public ApiResponse<AdminDtos.GroupLockResult> lockGroup(@PathVariable long id,
                                                            @Valid @RequestBody AdminDtos.GroupLockRequest req) {
        return ApiResponse.ok(reportService.lockGroup(id, req.locked(), req.note()));
    }

    // ===== ADM-07 Catalog =====

    @Operation(summary = "ADM-07 Danh mục (gồm cả mục ẩn)")
    @GetMapping("/categories")
    public ApiResponse<List<AdminDtos.CategoryItem>> categories(@RequestParam(required = false) String q,
                                                                @RequestParam(required = false) Boolean isActive) {
        return ApiResponse.ok(catalogService.categories(q, isActive));
    }

    @Operation(summary = "ADM-07 Tạo danh mục", description = "409 DUPLICATE_NAME")
    @PostMapping("/categories")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<AdminDtos.CategoryItem> createCategory(@Valid @RequestBody AdminDtos.CategoryRequest req) {
        return ApiResponse.ok(catalogService.createCategory(req));
    }

    @Operation(summary = "ADM-07 Sửa danh mục")
    @PutMapping("/categories/{id}")
    public ApiResponse<AdminDtos.CategoryItem> updateCategory(@PathVariable long id,
                                                              @Valid @RequestBody AdminDtos.CategoryRequest req) {
        return ApiResponse.ok(catalogService.updateCategory(id, req));
    }

    @Operation(summary = "ADM-07 Ẩn/hiện danh mục")
    @PatchMapping("/categories/{id}")
    public ApiResponse<AdminDtos.CategoryItem> categoryActive(@PathVariable long id,
                                                              @Valid @RequestBody AdminDtos.ActiveRequest req) {
        return ApiResponse.ok(catalogService.setCategoryActive(id, req.isActive()));
    }

    @Operation(summary = "ADM-07 Xóa danh mục", description = "409 IN_USE_BY_POSTS/HAS_DEPENDENCIES")
    @DeleteMapping("/categories/{id}")
    public ResponseEntity<Void> deleteCategory(@PathVariable long id) {
        catalogService.deleteCategory(id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "ADM-07 Thương hiệu")
    @GetMapping("/brands")
    public ApiResponse<PageResponse<AdminDtos.BrandItem>> brands(@RequestParam(required = false) String q,
                                                                 @RequestParam(required = false) Boolean isActive,
                                                                 @RequestParam(required = false) Integer page,
                                                                 @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(catalogService.brands(q, isActive, PageQuery.of(page, size)));
    }

    @Operation(summary = "ADM-07 Tạo thương hiệu", description = "logoUrl phải upload qua UPL-01 với purpose=BRAND; "
            + "400 INVALID_IMAGE_URL")
    @PostMapping("/brands")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<AdminDtos.BrandItem> createBrand(@CurrentUser AuthUser admin,
                                                        @Valid @RequestBody AdminDtos.BrandRequest req) {
        return ApiResponse.ok(catalogService.createBrand(admin.id(), req));
    }

    @Operation(summary = "ADM-07 Sửa thương hiệu", description = "400 INVALID_IMAGE_URL")
    @PutMapping("/brands/{id}")
    public ApiResponse<AdminDtos.BrandItem> updateBrand(@CurrentUser AuthUser admin, @PathVariable long id,
                                                        @Valid @RequestBody AdminDtos.BrandRequest req) {
        return ApiResponse.ok(catalogService.updateBrand(admin.id(), id, req));
    }

    @Operation(summary = "ADM-07 Ẩn/hiện thương hiệu")
    @PatchMapping("/brands/{id}")
    public ApiResponse<AdminDtos.BrandItem> brandActive(@PathVariable long id,
                                                        @Valid @RequestBody AdminDtos.ActiveRequest req) {
        return ApiResponse.ok(catalogService.setBrandActive(id, req.isActive()));
    }

    @Operation(summary = "ADM-07 Xóa thương hiệu")
    @DeleteMapping("/brands/{id}")
    public ResponseEntity<Void> deleteBrand(@PathVariable long id) {
        catalogService.deleteBrand(id);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "ADM-07 Model")
    @GetMapping("/models")
    public ApiResponse<PageResponse<AdminDtos.ModelItem>> models(@RequestParam(required = false) String q,
                                                                 @RequestParam(required = false) Boolean isActive,
                                                                 @RequestParam(required = false) Integer page,
                                                                 @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(catalogService.models(q, isActive, PageQuery.of(page, size)));
    }

    @Operation(summary = "ADM-07 Tạo model")
    @PostMapping("/models")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<AdminDtos.ModelItem> createModel(@Valid @RequestBody AdminDtos.ModelRequest req) {
        return ApiResponse.ok(catalogService.createModel(req));
    }

    @Operation(summary = "ADM-07 Sửa model")
    @PutMapping("/models/{id}")
    public ApiResponse<AdminDtos.ModelItem> updateModel(@PathVariable long id,
                                                        @Valid @RequestBody AdminDtos.ModelRequest req) {
        return ApiResponse.ok(catalogService.updateModel(id, req));
    }

    @Operation(summary = "ADM-07 Ẩn/hiện model")
    @PatchMapping("/models/{id}")
    public ApiResponse<AdminDtos.ModelItem> modelActive(@PathVariable long id,
                                                        @Valid @RequestBody AdminDtos.ActiveRequest req) {
        return ApiResponse.ok(catalogService.setModelActive(id, req.isActive()));
    }

    @Operation(summary = "ADM-07 Xóa model")
    @DeleteMapping("/models/{id}")
    public ResponseEntity<Void> deleteModel(@PathVariable long id) {
        catalogService.deleteModel(id);
        return ResponseEntity.noContent().build();
    }

    // ===== ADM-12, ADM-13 =====

    @Operation(summary = "ADM-12 Thống kê", description = "chatbotQueries/priceSuggestions luôn 0 (chưa có AI)")
    @GetMapping("/stats")
    public ApiResponse<AdminDtos.Stats> stats(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(required = false) String groupBy) {
        return ApiResponse.ok(statsService.stats(from, to, groupBy));
    }

    @Operation(summary = "ADM-13 Nhật ký thao tác Admin (chỉ đọc)")
    @GetMapping("/audit-logs")
    public ApiResponse<PageResponse<AdminDtos.AuditItem>> auditLogs(
            @RequestParam(required = false) Long adminId, @RequestParam(required = false) String action,
            @RequestParam(required = false) String targetType, @RequestParam(required = false) Long targetId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(required = false) Integer page, @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(statsService.auditLogs(adminId, action, targetType, targetId, from, to,
                PageQuery.of(page, size)));
    }
}
