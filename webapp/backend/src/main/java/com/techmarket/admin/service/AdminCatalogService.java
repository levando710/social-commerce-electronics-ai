package com.techmarket.admin.service;

import com.techmarket.common.db.LikeSql;
import com.techmarket.admin.dto.AdminDtos;
import com.techmarket.catalog.entity.Brand;
import com.techmarket.catalog.entity.Category;
import com.techmarket.catalog.entity.ProductModel;
import com.techmarket.catalog.repository.BrandRepository;
import com.techmarket.catalog.repository.CategoryRepository;
import com.techmarket.catalog.repository.ProductModelRepository;
import com.techmarket.catalog.service.CatalogService;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.SlugUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** ADM-07. Mọi thay đổi: evict cache catalog + audit trong cùng transaction. */
@Service
public class AdminCatalogService {

    private final CategoryRepository categoryRepository;
    private final BrandRepository brandRepository;
    private final ProductModelRepository modelRepository;
    private final CatalogService catalogService;
    private final AdminAuditService audit;
    private final UploadService uploadService;
    private final NamedParameterJdbcTemplate jdbc;
    private final TimeProvider time;

    public AdminCatalogService(CategoryRepository categoryRepository, BrandRepository brandRepository,
                               ProductModelRepository modelRepository, CatalogService catalogService,
                               AdminAuditService audit, UploadService uploadService, NamedParameterJdbcTemplate jdbc,
                               TimeProvider time) {
        this.uploadService = uploadService;
        this.categoryRepository = categoryRepository;
        this.brandRepository = brandRepository;
        this.modelRepository = modelRepository;
        this.catalogService = catalogService;
        this.audit = audit;
        this.jdbc = jdbc;
        this.time = time;
    }

    // ===== Categories =====

    @Transactional(readOnly = true)
    public List<AdminDtos.CategoryItem> categories(String q, Boolean isActive) {
        return categoryRepository.findAll().stream()
                .filter(c -> isActive == null || c.isActive() == isActive)
                .filter(c -> q == null || q.isBlank() || SlugUtil.unaccent(c.getName()).toLowerCase()
                        .contains(SlugUtil.unaccent(q.trim()).toLowerCase()))
                .sorted((a, b) -> a.getId().compareTo(b.getId()))
                .map(AdminCatalogService::toItem).toList();
    }

    @Transactional
    public AdminDtos.CategoryItem createCategory(AdminDtos.CategoryRequest req) {
        Category c = new Category();
        applyCategory(c, req);
        c.setCreatedAt(time.now());
        c = categoryRepository.saveAndFlush(c);
        audit.log("CATEGORY_CREATED", "CATEGORY", c.getId(), null, snapshot(c), null);
        catalogService.evictCache();
        return toItem(c);
    }

    @Transactional
    public AdminDtos.CategoryItem updateCategory(long id, AdminDtos.CategoryRequest req) {
        Category c = categoryRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.CATEGORY_NOT_FOUND));
        Map<String, Object> before = snapshot(c);
        applyCategory(c, req);
        categoryRepository.saveAndFlush(c);
        audit.log("CATEGORY_UPDATED", "CATEGORY", id, before, snapshot(c), null);
        catalogService.evictCache();
        return toItem(c);
    }

    @Transactional
    public AdminDtos.CategoryItem setCategoryActive(long id, boolean active) {
        Category c = categoryRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.CATEGORY_NOT_FOUND));
        boolean old = c.isActive();
        c.setActive(active);
        categoryRepository.saveAndFlush(c);
        audit.log("CATEGORY_VISIBILITY_CHANGED", "CATEGORY", id, Map.of("isActive", old), Map.of("isActive", active), null);
        catalogService.evictCache();
        return toItem(c);
    }

    /** IN_USE_BY_POSTS kiểm tra trước HAS_DEPENDENCIES (Q22). */
    @Transactional
    public void deleteCategory(long id) {
        Category c = categoryRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.CATEGORY_NOT_FOUND));
        if (exists("SELECT 1 FROM posts WHERE category_id = :id", id)) {
            throw new BusinessException(ErrorCode.IN_USE_BY_POSTS);
        }
        if (categoryRepository.existsByParentId(id) || modelRepository.existsByCategoryId(id)) {
            throw new BusinessException(ErrorCode.HAS_DEPENDENCIES);
        }
        Map<String, Object> before = snapshot(c);
        categoryRepository.delete(c);
        categoryRepository.flush();
        audit.log("CATEGORY_DELETED", "CATEGORY", id, before, null, null);
        catalogService.evictCache();
    }

    /** slug tự sinh nếu không gửi; cây tối đa 2 cấp, không tạo vòng. */
    private void applyCategory(Category c, AdminDtos.CategoryRequest req) {
        if (req.parentId() != null) {
            if (Objects.equals(req.parentId(), c.getId())) {
                throw BusinessException.validation("parentId", "Danh mục cha không hợp lệ");
            }
            Category parent = categoryRepository.findById(req.parentId())
                    .orElseThrow(() -> BusinessException.validation("parentId", "Danh mục cha không tồn tại"));
            if (parent.getParentId() != null) {
                throw BusinessException.validation("parentId", "Cây danh mục tối đa 2 cấp");
            }
            if (c.getId() != null && categoryRepository.existsByParentId(c.getId())) {
                throw BusinessException.validation("parentId", "Danh mục đang có danh mục con, không thể làm con");
            }
        }
        String slug = req.slug() == null || req.slug().isBlank() ? SlugUtil.slugify(req.name()) : req.slug().trim();
        if (slug.isEmpty() || !slug.matches("[a-z0-9]+(-[a-z0-9]+)*")) {
            throw BusinessException.validation("slug", "slug chỉ gồm chữ thường, số và dấu gạch ngang");
        }
        c.setName(req.name().trim());
        c.setSlug(slug);
        c.setParentId(req.parentId());
    }

    // ===== Brands =====

    @Transactional(readOnly = true)
    public PageResponse<AdminDtos.BrandItem> brands(String q, Boolean isActive, PageQuery page) {
        MapSqlParameterSource p = filters(q, isActive, page);
        String where = where(q, isActive);
        List<AdminDtos.BrandItem> items = jdbc.query("SELECT * FROM brands" + where
                + " ORDER BY lower(name), id LIMIT :limit OFFSET :offset", p, (rs, i) -> new AdminDtos.BrandItem(
                rs.getLong("id"), rs.getString("name"), rs.getString("logo_url"), rs.getBoolean("is_active"),
                rs.getTimestamp("created_at").toInstant(), rs.getTimestamp("updated_at").toInstant()));
        Long total = jdbc.queryForObject("SELECT count(*) FROM brands" + where, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    @Transactional
    public AdminDtos.BrandItem createBrand(long adminId, AdminDtos.BrandRequest req) {
        assertLogo(adminId, req.logoUrl(), null);
        Brand b = new Brand();
        b.setName(req.name().trim());
        b.setLogoUrl(req.logoUrl());
        b.setCreatedAt(time.now());
        b = brandRepository.saveAndFlush(b);
        audit.log("BRAND_CREATED", "BRAND", b.getId(), null, Map.of("name", b.getName()), null);
        catalogService.evictCache();
        return toItem(b);
    }

    @Transactional
    public AdminDtos.BrandItem updateBrand(long adminId, long id, AdminDtos.BrandRequest req) {
        Brand b = brandRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.BRAND_NOT_FOUND));
        assertLogo(adminId, req.logoUrl(), b.getLogoUrl());
        Map<String, Object> before = new HashMap<>();
        before.put("name", b.getName());
        before.put("logoUrl", b.getLogoUrl());
        b.setName(req.name().trim());
        b.setLogoUrl(req.logoUrl());
        brandRepository.saveAndFlush(b);
        Map<String, Object> after = new HashMap<>();
        after.put("name", b.getName());
        after.put("logoUrl", b.getLogoUrl());
        audit.log("BRAND_UPDATED", "BRAND", id, before, after, null);
        catalogService.evictCache();
        return toItem(b);
    }

    @Transactional
    public AdminDtos.BrandItem setBrandActive(long id, boolean active) {
        Brand b = brandRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.BRAND_NOT_FOUND));
        boolean old = b.isActive();
        b.setActive(active);
        brandRepository.saveAndFlush(b);
        audit.log("BRAND_VISIBILITY_CHANGED", "BRAND", id, Map.of("isActive", old), Map.of("isActive", active), null);
        catalogService.evictCache();
        return toItem(b);
    }

    @Transactional
    public void deleteBrand(long id) {
        Brand b = brandRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.BRAND_NOT_FOUND));
        if (exists("SELECT 1 FROM posts WHERE brand_id = :id", id)) {
            throw new BusinessException(ErrorCode.IN_USE_BY_POSTS);
        }
        if (modelRepository.existsByBrandId(id)) {
            throw new BusinessException(ErrorCode.HAS_DEPENDENCIES);
        }
        brandRepository.delete(b);
        brandRepository.flush();
        audit.log("BRAND_DELETED", "BRAND", id, Map.of("name", b.getName()), null, null);
        catalogService.evictCache();
    }

    // ===== Models =====

    @Transactional(readOnly = true)
    public PageResponse<AdminDtos.ModelItem> models(String q, Boolean isActive, PageQuery page) {
        MapSqlParameterSource p = filters(q, isActive, page);
        String where = where(q, isActive);
        List<AdminDtos.ModelItem> items = jdbc.query("SELECT * FROM product_models" + where
                + " ORDER BY lower(name), id LIMIT :limit OFFSET :offset", p, (rs, i) -> new AdminDtos.ModelItem(
                rs.getLong("id"), rs.getLong("brand_id"), rs.getLong("category_id"), rs.getString("name"),
                rs.getObject("release_year") == null ? null : rs.getShort("release_year"), rs.getBoolean("is_active"),
                rs.getTimestamp("created_at").toInstant(), rs.getTimestamp("updated_at").toInstant()));
        Long total = jdbc.queryForObject("SELECT count(*) FROM product_models" + where, p, Long.class);
        return PageResponse.of(items, page, total == null ? 0 : total);
    }

    @Transactional
    public AdminDtos.ModelItem createModel(AdminDtos.ModelRequest req) {
        ProductModel m = new ProductModel();
        applyModel(m, req);
        m.setCreatedAt(time.now());
        m = modelRepository.saveAndFlush(m);
        audit.log("MODEL_CREATED", "MODEL", m.getId(), null, modelSnapshot(m), null);
        catalogService.evictCache();
        return toItem(m);
    }

    @Transactional
    public AdminDtos.ModelItem updateModel(long id, AdminDtos.ModelRequest req) {
        ProductModel m = modelRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.MODEL_NOT_FOUND));
        Map<String, Object> before = modelSnapshot(m);
        applyModel(m, req);
        modelRepository.saveAndFlush(m);
        audit.log("MODEL_UPDATED", "MODEL", id, before, modelSnapshot(m), null);
        catalogService.evictCache();
        return toItem(m);
    }

    @Transactional
    public AdminDtos.ModelItem setModelActive(long id, boolean active) {
        ProductModel m = modelRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.MODEL_NOT_FOUND));
        boolean old = m.isActive();
        m.setActive(active);
        modelRepository.saveAndFlush(m);
        audit.log("MODEL_VISIBILITY_CHANGED", "MODEL", id, Map.of("isActive", old), Map.of("isActive", active), null);
        catalogService.evictCache();
        return toItem(m);
    }

    @Transactional
    public void deleteModel(long id) {
        ProductModel m = modelRepository.findById(id).orElseThrow(() -> new BusinessException(ErrorCode.MODEL_NOT_FOUND));
        if (exists("SELECT 1 FROM posts WHERE model_id = :id", id)) {
            throw new BusinessException(ErrorCode.IN_USE_BY_POSTS);
        }
        Map<String, Object> before = modelSnapshot(m);
        modelRepository.delete(m);
        modelRepository.flush();
        audit.log("MODEL_DELETED", "MODEL", id, before, null, null);
        catalogService.evictCache();
    }

    private void applyModel(ProductModel m, AdminDtos.ModelRequest req) {
        if (!brandRepository.existsById(req.brandId())) {
            throw new BusinessException(ErrorCode.BRAND_NOT_FOUND);
        }
        if (!categoryRepository.existsById(req.categoryId())) {
            throw new BusinessException(ErrorCode.CATEGORY_NOT_FOUND);
        }
        m.setBrandId(req.brandId());
        m.setCategoryId(req.categoryId());
        m.setName(req.name().trim());
        m.setReleaseYear(req.releaseYear());
    }

    // ===== Nội bộ =====

    /** Logo mới phải do chính Admin upload với purpose BRAND; giữ nguyên logo hiện tại thì không kiểm tra lại. */
    private void assertLogo(long adminId, String logoUrl, String currentLogo) {
        if (logoUrl != null && !logoUrl.equals(currentLogo)) {
            uploadService.assertOwnedUrls(adminId, List.of(logoUrl), UploadPurpose.BRAND);
        }
    }

    private boolean exists(String sql, long id) {
        return Boolean.TRUE.equals(jdbc.queryForObject("SELECT EXISTS (" + sql + ")",
                new MapSqlParameterSource("id", id), Boolean.class));
    }

    private static String where(String q, Boolean isActive) {
        StringBuilder w = new StringBuilder(" WHERE TRUE");
        if (q != null && !q.isBlank()) {
            w.append(" AND unaccent_immutable(name) ILIKE").append(LikeSql.unaccentContains(":q"));
        }
        if (isActive != null) {
            w.append(" AND is_active = :active");
        }
        return w.toString();
    }

    private static MapSqlParameterSource filters(String q, Boolean isActive, PageQuery page) {
        return new MapSqlParameterSource("q", q == null ? null : q.trim())
                .addValue("active", isActive).addValue("limit", page.size()).addValue("offset", page.offset());
    }

    private static Map<String, Object> snapshot(Category c) {
        Map<String, Object> m = new HashMap<>();
        m.put("name", c.getName());
        m.put("slug", c.getSlug());
        m.put("parentId", c.getParentId());
        return m;
    }

    private static Map<String, Object> modelSnapshot(ProductModel p) {
        Map<String, Object> m = new HashMap<>();
        m.put("name", p.getName());
        m.put("brandId", p.getBrandId());
        m.put("categoryId", p.getCategoryId());
        m.put("releaseYear", p.getReleaseYear());
        return m;
    }

    private static AdminDtos.CategoryItem toItem(Category c) {
        return new AdminDtos.CategoryItem(c.getId(), c.getName(), c.getSlug(), c.getParentId(), c.isActive(),
                c.getCreatedAt(), c.getUpdatedAt());
    }

    private static AdminDtos.BrandItem toItem(Brand b) {
        return new AdminDtos.BrandItem(b.getId(), b.getName(), b.getLogoUrl(), b.isActive(), b.getCreatedAt(),
                b.getUpdatedAt());
    }

    private static AdminDtos.ModelItem toItem(ProductModel m) {
        return new AdminDtos.ModelItem(m.getId(), m.getBrandId(), m.getCategoryId(), m.getName(), m.getReleaseYear(),
                m.isActive(), m.getCreatedAt(), m.getUpdatedAt());
    }
}
