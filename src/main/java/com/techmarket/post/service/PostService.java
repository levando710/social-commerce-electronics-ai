package com.techmarket.post.service;

import com.techmarket.admin.service.AdminAuditService;
import com.techmarket.catalog.dto.CatalogDtos;
import com.techmarket.catalog.service.CatalogService;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.util.JsonUtil;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.group.service.GroupPermissionService;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.entity.Post;
import com.techmarket.post.entity.PostCondition;
import com.techmarket.post.entity.PostImage;
import com.techmarket.post.entity.PostStatus;
import com.techmarket.post.entity.PostVisibility;
import com.techmarket.post.repository.PostImageRepository;
import com.techmarket.post.repository.PostRepository;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

@Service
public class PostService {

    private final PostRepository postRepository;
    private final PostImageRepository imageRepository;
    private final CatalogService catalogService;
    private final GroupPermissionService groupPermission;
    private final UploadService uploadService;
    private final PostVisibilityService visibility;
    private final ViewerContextFactory viewerFactory;
    private final AdminAuditService audit;
    private final NamedParameterJdbcTemplate jdbc;
    private final ApplicationEventPublisher events;
    private final AppMetrics metrics;
    private final JsonUtil json;
    private final TimeProvider time;

    public PostService(PostRepository postRepository, PostImageRepository imageRepository,
                       CatalogService catalogService, GroupPermissionService groupPermission,
                       UploadService uploadService, PostVisibilityService visibility,
                       ViewerContextFactory viewerFactory, AdminAuditService audit, NamedParameterJdbcTemplate jdbc,
                       ApplicationEventPublisher events, AppMetrics metrics, JsonUtil json, TimeProvider time) {
        this.postRepository = postRepository;
        this.imageRepository = imageRepository;
        this.catalogService = catalogService;
        this.groupPermission = groupPermission;
        this.uploadService = uploadService;
        this.visibility = visibility;
        this.viewerFactory = viewerFactory;
        this.audit = audit;
        this.jdbc = jdbc;
        this.events = events;
        this.metrics = metrics;
        this.json = json;
        this.time = time;
    }

    /** POST-01. */
    @RateLimited(action = "post-create")
    @Transactional
    public PostDtos.PostDetail create(long userId, PostDtos.PostRequest req) {
        List<String> images = validateRequest(req);
        catalogService.validateForPost(req.categoryId(), req.brandId(), req.modelId());
        PostVisibility vis = req.visibility() == null ? PostVisibility.PUBLIC : req.visibility();
        if (req.groupId() != null) {
            groupPermission.requireWritableGroup(req.groupId());
            groupPermission.requireMember(req.groupId(), userId);
            vis = PostVisibility.PUBLIC; // Q8
        }
        uploadService.assertOwnedUrls(userId, images, UploadPurpose.POST);

        Instant now = time.now();
        Post post = new Post();
        post.setAuthorId(userId);
        post.setGroupId(req.groupId());
        apply(post, req);
        post.setVisibility(vis);
        post.setStatus(PostStatus.AVAILABLE);
        post.setCreatedAt(now);
        post.setUpdatedAt(now);
        post = postRepository.saveAndFlush(post);
        saveImages(post.getId(), images);
        events.publishEvent(new PostChangedEvent(post.getId(), PostChangedEvent.Type.CREATED));
        metrics.postCreated(req.groupId() != null);
        return detail(post.getId(), viewerFactory.of(new AuthUser(userId, null)));
    }

    /** POST-02: thay toàn bộ ảnh; URL đang thuộc bài được giữ, URL mới phải owned. */
    @RateLimited(action = "post-update")
    @Transactional
    public PostDtos.PostDetail update(long userId, long postId, PostDtos.PostRequest req) {
        Post post = requireOwnedEditable(userId, postId);
        List<String> images = validateRequest(req);
        catalogService.validateForPost(req.categoryId(), req.brandId(), req.modelId());
        List<PostImage> current = imageRepository.findByPostIdOrderBySortOrder(postId);
        Set<String> currentUrls = new HashSet<>(current.stream().map(PostImage::getUrl).toList());
        uploadService.assertOwnedUrls(userId, images.stream().filter(u -> !currentUrls.contains(u)).toList(),
                UploadPurpose.POST);
        apply(post, req);
        if (post.getGroupId() == null && req.visibility() != null) {
            post.setVisibility(req.visibility());
        }
        Map<String, String> oldThumbs = new LinkedHashMap<>();
        current.forEach(i -> oldThumbs.put(i.getUrl(), i.getThumbnailUrl()));
        imageRepository.deleteByPostId(postId);
        saveImages(postId, images, oldThumbs);
        postRepository.flush();
        events.publishEvent(new PostChangedEvent(postId, PostChangedEvent.Type.UPDATED));
        return detail(postId, viewerFactory.of(new AuthUser(userId, null)));
    }

    /** POST-03. */
    @RateLimited(action = "post-update")
    @Transactional
    public PostDtos.VisibilityResult changeVisibility(long userId, long postId, PostVisibility vis) {
        Post post = requireOwnedEditable(userId, postId);
        if (post.getGroupId() != null) {
            throw new BusinessException(ErrorCode.NOT_ALLOWED_IN_GROUP);
        }
        post.setVisibility(vis);
        events.publishEvent(new PostChangedEvent(postId, PostChangedEvent.Type.UPDATED));
        return new PostDtos.VisibilityResult(postId, vis);
    }

    /** POST-05: AVAILABLE / SOLD / HIDDEN; REMOVED gửi lên → 400. */
    @RateLimited(action = "post-update")
    @Transactional
    public PostDtos.StatusResult changeStatus(long userId, long postId, PostStatus status) {
        if (status == PostStatus.REMOVED) {
            throw BusinessException.validation("status", "Trạng thái phải là AVAILABLE, SOLD hoặc HIDDEN");
        }
        Post post = requireOwnedEditable(userId, postId);
        post.setStatus(status);
        events.publishEvent(new PostChangedEvent(postId, PostChangedEvent.Type.STATUS_CHANGED));
        return new PostDtos.StatusResult(postId, status);
    }

    /** POST-06: chủ bài hoặc Admin; Admin xóa bài người khác → audit POST_DELETED. */
    @Transactional
    public void delete(AuthUser user, long postId) {
        Post post = postRepository.findActive(postId).orElseThrow(() -> new BusinessException(ErrorCode.POST_NOT_FOUND));
        boolean owner = post.getAuthorId() == user.id();
        if (!owner && !user.isAdmin()) {
            throw new BusinessException(ErrorCode.NOT_POST_OWNER);
        }
        post.setDeletedAt(time.now());
        if (!owner) {
            audit.log("POST_DELETED", "POST", postId, Map.of("deletedAt", "null"),
                    Map.of("deletedAt", post.getDeletedAt().toString()), null);
        }
        events.publishEvent(new PostChangedEvent(postId, PostChangedEvent.Type.DELETED));
    }

    /** Xóa mềm bài (dùng cho GRP-15). */
    @Transactional
    public void softDelete(Post post) {
        post.setDeletedAt(time.now());
        events.publishEvent(new PostChangedEvent(post.getId(), PostChangedEvent.Type.DELETED));
    }

    /** POST-04: kiểm tra quyền xem rồi tăng view_count nếu viewer không phải chủ bài (Q12). */
    @Transactional
    public PostDtos.PostDetail view(AuthUser user, long postId) {
        ViewerContext v = viewerFactory.of(user);
        ViewMode mode = user != null && user.isAdmin() ? ViewMode.ADMIN_DETAIL : ViewMode.NORMAL;
        if (!visibility.canView(postId, v, mode)) {
            throw new BusinessException(ErrorCode.POST_NOT_FOUND);
        }
        PostDtos.PostDetail d = detail(postId, v);
        if (!d.isOwner()) {
            postRepository.incrementViewCount(postId);
        }
        return d;
    }

    /** Bài chưa xóa mà viewer xem được (NORMAL) — dùng cho lưu bài, bình luận, nhắn tin, báo cáo. */
    @Transactional(readOnly = true)
    public Post requireViewable(long postId, ViewerContext v) {
        if (!visibility.canView(postId, v, ViewMode.NORMAL)) {
            throw new BusinessException(ErrorCode.POST_NOT_FOUND);
        }
        return postRepository.findActive(postId).orElseThrow(() -> new BusinessException(ErrorCode.POST_NOT_FOUND));
    }

    @Transactional(readOnly = true)
    public boolean canViewNormal(long postId, ViewerContext v) {
        return visibility.canView(postId, v, ViewMode.NORMAL);
    }

    private Post requireOwnedEditable(long userId, long postId) {
        Post post = postRepository.findActive(postId).orElseThrow(() -> new BusinessException(ErrorCode.POST_NOT_FOUND));
        if (post.getAuthorId() != userId) {
            throw new BusinessException(ErrorCode.NOT_POST_OWNER);
        }
        if (post.getStatus() == PostStatus.REMOVED) {
            throw new BusinessException(ErrorCode.POST_REMOVED_BY_ADMIN);
        }
        return post;
    }

    private void apply(Post post, PostDtos.PostRequest req) {
        post.setTitle(req.title().trim());
        post.setDescription(req.description());
        post.setPrice(req.price());
        post.setCondition(req.condition());
        post.setConditionPercent(req.conditionPercent());
        post.setSpecs(req.specs() == null ? new LinkedHashMap<>() : new LinkedHashMap<>(req.specs()));
        post.setAccessories(req.accessories());
        post.setLocation(req.location());
        post.setCategoryId(req.categoryId());
        post.setBrandId(req.brandId());
        post.setModelId(req.modelId());
    }

    /** Bước 1 của POST-01: specs (mục 6.4), số ảnh 1–10 không trùng. Trả danh sách ảnh. */
    private List<String> validateRequest(PostDtos.PostRequest req) {
        validateSpecs(req.specs());
        List<String> images = req.imageUrls() == null ? List.of() : req.imageUrls();
        if (images.isEmpty() || images.size() > 10 || new HashSet<>(images).size() != images.size()) {
            throw new BusinessException(ErrorCode.INVALID_IMAGE_COUNT);
        }
        return images;
    }

    private void validateSpecs(Map<String, Object> specs) {
        if (specs == null) {
            return;
        }
        if (json.write(specs).getBytes(StandardCharsets.UTF_8).length > 4096) {
            throw BusinessException.validation("specs", "specs tối đa 4 KB");
        }
        for (Map.Entry<String, Object> e : specs.entrySet()) {
            Object v = e.getValue();
            if (v != null && !(v instanceof String) && !(v instanceof Number) && !(v instanceof Boolean)) {
                throw BusinessException.validation("specs." + e.getKey(), "Chỉ chấp nhận string/number/boolean/null");
            }
        }
        positiveInt(specs, "ramGb");
        positiveInt(specs, "storageGb");
        Object battery = specs.get("batteryHealth");
        if (battery != null && (!(battery instanceof Number n) || n.doubleValue() < 0 || n.doubleValue() > 100)) {
            throw BusinessException.validation("specs.batteryHealth", "batteryHealth phải từ 0 đến 100");
        }
        Object screen = specs.get("screenInch");
        if (screen != null && (!(screen instanceof Number n) || n.doubleValue() <= 0)) {
            throw BusinessException.validation("specs.screenInch", "screenInch phải > 0");
        }
    }

    private static void positiveInt(Map<String, Object> specs, String key) {
        Object v = specs.get(key);
        if (v == null) {
            return;
        }
        boolean ok = (v instanceof Integer || v instanceof Long) && ((Number) v).longValue() > 0;
        if (!ok) {
            throw BusinessException.validation("specs." + key, key + " phải là số nguyên dương");
        }
    }

    private void saveImages(long postId, List<String> urls) {
        saveImages(postId, urls, Map.of());
    }

    private void saveImages(long postId, List<String> urls, Map<String, String> knownThumbs) {
        Map<String, String> thumbs = new LinkedHashMap<>(uploadService.thumbnails(urls));
        thumbs.putAll(knownThumbs);
        List<PostImage> list = new ArrayList<>();
        for (int i = 0; i < urls.size(); i++) {
            PostImage img = new PostImage();
            img.setPostId(postId);
            img.setUrl(urls.get(i));
            img.setThumbnailUrl(Objects.requireNonNullElse(thumbs.get(urls.get(i)), urls.get(i)));
            img.setSortOrder((short) i);
            list.add(img);
        }
        imageRepository.saveAll(list);
    }

    /** PostDetail (POST-04). Không kiểm tra quyền — nơi gọi đã kiểm tra. */
    @Transactional(readOnly = true)
    public PostDtos.PostDetail detail(long postId, ViewerContext v) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", postId).addValue("vId", v.viewerId());
        PostDtos.PostDetail d = jdbc.queryForObject("""
                SELECT p.*, c.name AS c_name, c.slug AS c_slug, b.name AS b_name, b.logo_url AS b_logo,
                  m.name AS m_name, m.release_year AS m_year, u.full_name AS u_name, u.avatar_url AS u_avatar,
                  u.rating_avg AS u_avg, u.rating_count AS u_count, g.name AS g_name, g.cover_url AS g_cover,
                  EXISTS (SELECT 1 FROM saved_posts s WHERE s.user_id = :vId AND s.post_id = p.id) AS saved
                FROM posts p
                JOIN categories c ON c.id = p.category_id
                JOIN brands b ON b.id = p.brand_id
                LEFT JOIN product_models m ON m.id = p.model_id
                JOIN users u ON u.id = p.author_id
                LEFT JOIN groups g ON g.id = p.group_id
                WHERE p.id = :id""", p, (rs, i) -> {
            long modelId = rs.getLong("model_id");
            CatalogDtos.ModelItem model = rs.wasNull() ? null : new CatalogDtos.ModelItem(modelId,
                    rs.getString("m_name"), rs.getObject("m_year") == null ? null : rs.getShort("m_year"));
            long groupId = rs.getLong("group_id");
            PostDtos.GroupRef group = rs.wasNull() ? null : new PostDtos.GroupRef(groupId, rs.getString("g_name"),
                    rs.getString("g_cover"));
            long authorId = rs.getLong("author_id");
            Short cp = rs.getObject("condition_percent") == null ? null : rs.getShort("condition_percent");
            return new PostDtos.PostDetail(rs.getLong("id"), rs.getString("title"), rs.getString("description"),
                    rs.getLong("price"), PostCondition.valueOf(rs.getString("condition")), cp,
                    json.readMap(rs.getString("specs")), rs.getString("accessories"), rs.getString("location"),
                    PostVisibility.valueOf(rs.getString("visibility")), PostStatus.valueOf(rs.getString("status")),
                    List.of(),
                    new CatalogDtos.CategoryRef(rs.getLong("category_id"), rs.getString("c_name"),
                            rs.getString("c_slug")),
                    new PostDtos.BrandRef(rs.getLong("brand_id"), rs.getString("b_name"), rs.getString("b_logo")),
                    model,
                    new PostDtos.Author(authorId, rs.getString("u_name"), rs.getString("u_avatar"),
                            rs.getBigDecimal("u_avg"), rs.getInt("u_count")),
                    group, rs.getInt("view_count"), rs.getInt("comment_count"), rs.getBoolean("saved"),
                    authorId == v.viewerId(), Jdbc.instant(rs, "created_at"), Jdbc.instant(rs, "updated_at"));
        });
        List<PostDtos.Image> images = imageRepository.findByPostIdOrderBySortOrder(postId).stream()
                .map(i -> new PostDtos.Image(i.getUrl(), i.getSortOrder())).toList();
        return new PostDtos.PostDetail(d.id(), d.title(), d.description(), d.price(), d.condition(),
                d.conditionPercent(), d.specs(), d.accessories(), d.location(), d.visibility(), d.status(), images,
                d.category(), d.brand(), d.model(), d.author(), d.group(), d.viewCount(), d.commentCount(),
                d.isSaved(), d.isOwner(), d.createdAt(), d.updatedAt());
    }
}
