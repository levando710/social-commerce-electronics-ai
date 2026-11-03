package com.techmarket.catalog.service;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.techmarket.catalog.dto.CatalogDtos;
import com.techmarket.catalog.entity.Brand;
import com.techmarket.catalog.entity.Category;
import com.techmarket.catalog.entity.ProductModel;
import com.techmarket.catalog.repository.BrandRepository;
import com.techmarket.catalog.repository.CategoryRepository;
import com.techmarket.catalog.repository.ProductModelRepository;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.SlugUtil;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;

/** CAT-01..03 (công khai) + kiểm tra danh mục khi tạo/sửa bài. Cache Caffeine 5 phút, evict khi Admin sửa. */
@Service
public class CatalogService {

    private final CategoryRepository categoryRepository;
    private final BrandRepository brandRepository;
    private final ProductModelRepository modelRepository;
    private final NamedParameterJdbcTemplate jdbc;
    private final Cache<String, Object> cache = Caffeine.newBuilder()
            .expireAfterWrite(Duration.ofMinutes(5))
            .maximumSize(2_000)
            .build();

    public CatalogService(CategoryRepository categoryRepository, BrandRepository brandRepository,
                          ProductModelRepository modelRepository, NamedParameterJdbcTemplate jdbc) {
        this.categoryRepository = categoryRepository;
        this.brandRepository = brandRepository;
        this.modelRepository = modelRepository;
        this.jdbc = jdbc;
    }

    public void evictCache() {
        cache.invalidateAll();
    }

    /** CAT-01: cây danh mục active; cha ẩn thì ẩn cả con. */
    @SuppressWarnings("unchecked")
    @Transactional(readOnly = true)
    public List<CatalogDtos.CategoryNode> categoryTree() {
        return (List<CatalogDtos.CategoryNode>) cache.get("categories", k -> {
            List<Category> all = categoryRepository.findAll().stream().filter(Category::isActive)
                    .sorted((a, b) -> a.getId().compareTo(b.getId())).toList();
            Map<Long, List<Category>> byParent = all.stream().filter(c -> c.getParentId() != null)
                    .collect(Collectors.groupingBy(Category::getParentId));
            List<CatalogDtos.CategoryNode> roots = new ArrayList<>();
            for (Category c : all) {
                if (c.getParentId() == null) {
                    List<CatalogDtos.CategoryNode> children = byParent.getOrDefault(c.getId(), List.of()).stream()
                            .map(ch -> new CatalogDtos.CategoryNode(ch.getId(), ch.getName(), ch.getSlug(), List.of()))
                            .toList();
                    roots.add(new CatalogDtos.CategoryNode(c.getId(), c.getName(), c.getSlug(), children));
                }
            }
            return List.copyOf(roots);
        });
    }

    /** CAT-02. */
    @SuppressWarnings("unchecked")
    @Transactional(readOnly = true)
    public List<CatalogDtos.BrandItem> brands(Long categoryId) {
        return (List<CatalogDtos.BrandItem>) cache.get("brands:" + categoryId, k -> {
            String sql = categoryId == null
                    ? "SELECT id, name, logo_url FROM brands WHERE is_active ORDER BY lower(name)"
                    : """
                    SELECT b.id, b.name, b.logo_url FROM brands b
                    WHERE b.is_active AND EXISTS (SELECT 1 FROM product_models m
                      WHERE m.brand_id = b.id AND m.category_id = :cat AND m.is_active)
                    ORDER BY lower(b.name)""";
            return List.copyOf(jdbc.query(sql, new MapSqlParameterSource("cat", categoryId),
                    (rs, i) -> new CatalogDtos.BrandItem(rs.getLong("id"), rs.getString("name"),
                            rs.getString("logo_url"))));
        });
    }

    /** CAT-03: tối đa 100 dòng. */
    @SuppressWarnings("unchecked")
    @Transactional(readOnly = true)
    public List<CatalogDtos.ModelItem> models(Long brandId, Long categoryId, String q) {
        String query = q == null ? "" : q.trim();
        if (query.length() > 100) {
            throw BusinessException.validation("q", "Từ khóa tối đa 100 ký tự");
        }
        return (List<CatalogDtos.ModelItem>) cache.get("models:" + brandId + ":" + categoryId + ":" + query, k -> {
            StringBuilder sql = new StringBuilder("SELECT id, name, release_year FROM product_models WHERE is_active");
            MapSqlParameterSource p = new MapSqlParameterSource();
            if (brandId != null) {
                sql.append(" AND brand_id = :brand");
                p.addValue("brand", brandId);
            }
            if (categoryId != null) {
                sql.append(" AND category_id = :cat");
                p.addValue("cat", categoryId);
            }
            if (!query.isEmpty()) {
                sql.append(" AND unaccent_immutable(name) ILIKE unaccent_immutable(:q)");
                p.addValue("q", "%" + SlugUtil.likeEscape(query) + "%");
            }
            sql.append(" ORDER BY lower(name) LIMIT 100");
            return List.copyOf(jdbc.query(sql.toString(), p, (rs, i) -> new CatalogDtos.ModelItem(rs.getLong("id"),
                    rs.getString("name"), rs.getObject("release_year") == null ? null : rs.getShort("release_year"))));
        });
    }

    /** Kiểm tra category/brand/model khi tạo/sửa bài (POST-01 bước 2). */
    @Transactional(readOnly = true)
    public void validateForPost(long categoryId, long brandId, Long modelId) {
        Category c = categoryRepository.findById(categoryId).filter(Category::isActive)
                .orElseThrow(() -> new BusinessException(ErrorCode.CATEGORY_NOT_FOUND));
        if (c.getParentId() != null && !categoryRepository.findById(c.getParentId()).map(Category::isActive)
                .orElse(false)) {
            throw new BusinessException(ErrorCode.CATEGORY_NOT_FOUND);
        }
        brandRepository.findById(brandId).filter(Brand::isActive)
                .orElseThrow(() -> new BusinessException(ErrorCode.BRAND_NOT_FOUND));
        if (modelId != null) {
            ProductModel m = modelRepository.findById(modelId).filter(ProductModel::isActive)
                    .orElseThrow(() -> new BusinessException(ErrorCode.MODEL_NOT_FOUND));
            if (!Objects.equals(m.getBrandId(), brandId) || !Objects.equals(m.getCategoryId(), categoryId)) {
                throw new BusinessException(ErrorCode.MODEL_MISMATCH);
            }
        }
    }
}
