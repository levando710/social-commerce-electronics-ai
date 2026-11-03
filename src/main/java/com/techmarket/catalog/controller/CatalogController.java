package com.techmarket.catalog.controller;

import com.techmarket.catalog.dto.CatalogDtos;
import com.techmarket.catalog.service.CatalogService;
import com.techmarket.common.api.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@Tag(name = "Catalog")
@RestController
@RequestMapping("/api/v1")
public class CatalogController {

    private final CatalogService catalogService;

    public CatalogController(CatalogService catalogService) {
        this.catalogService = catalogService;
    }

    @Operation(summary = "CAT-01 Cây danh mục")
    @GetMapping("/categories")
    public ApiResponse<List<CatalogDtos.CategoryNode>> categories() {
        return ApiResponse.ok(catalogService.categoryTree());
    }

    @Operation(summary = "CAT-02 Thương hiệu")
    @GetMapping("/brands")
    public ApiResponse<List<CatalogDtos.BrandItem>> brands(@RequestParam(required = false) Long categoryId) {
        return ApiResponse.ok(catalogService.brands(categoryId));
    }

    @Operation(summary = "CAT-03 Model sản phẩm (tối đa 100)")
    @GetMapping("/models")
    public ApiResponse<List<CatalogDtos.ModelItem>> models(@RequestParam(required = false) Long brandId,
                                                           @RequestParam(required = false) Long categoryId,
                                                           @RequestParam(required = false) String q) {
        return ApiResponse.ok(catalogService.models(brandId, categoryId, q));
    }
}
