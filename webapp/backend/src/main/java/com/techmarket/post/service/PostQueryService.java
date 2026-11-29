package com.techmarket.post.service;

import com.techmarket.common.db.LikeSql;
import com.techmarket.common.api.CursorResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.util.CursorCodec;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.entity.PostCondition;
import com.techmarket.post.entity.PostStatus;
import com.techmarket.post.entity.PostVisibility;
import com.techmarket.user.dto.UserSummary;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Các danh sách bài (mục 12.2): bước (a) lấy id của trang theo predicate quyền xem; bước (b) nạp PostSummary
 * cho các id đó bằng một truy vấn IN. Bảng tin dùng keyset cursor, không OFFSET.
 */
@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
public class PostQueryService {

    private static final String ORDER_NEWEST = " ORDER BY p.created_at DESC, p.id DESC ";

    private final NamedParameterJdbcTemplate jdbc;
    private final PostVisibilityService visibility;
    private final AppMetrics metrics;

    /**
     * FEED-01 (kèm lượt chia sẻ). Khách: bài/lượt chia sẻ công khai; Member: theo dõi ∪ nhóm đã tham gia ∪
     * công khai ∪ của mình.
     */
    public CursorResponse<PostDtos.PostSummary> feed(ViewerContext v, String cursor, Integer size) {
        return feed(v, cursor, size, List.of());
    }

    /**
     * Như trên, bỏ các bài trong excludePostIds (đã hiện ở trang trước dưới dạng gợi ý). Chỉ bỏ bài đăng;
     * lượt chia sẻ của chúng vẫn hiện.
     */
    public CursorResponse<PostDtos.PostSummary> feed(ViewerContext v, String cursor, Integer size,
                                                     List<Long> excludePostIds) {
        return metrics.timeFeed(!v.isGuest(), () -> {
            String postScope = v.isGuest() ? "" : """
                     AND (p.author_id IN (SELECT following_id FROM follows WHERE follower_id = :vId)
                          OR p.group_id = ANY(:vGroupIds)
                          OR p.visibility = 'PUBLIC'
                          OR p.author_id = :vId) """;
            String shareScope = v.isGuest() ? "" : """
                     AND (s.user_id IN (SELECT following_id FROM follows WHERE follower_id = :vId)
                          OR s.group_id = ANY(:vGroupIds)
                          OR s.visibility = 'PUBLIC'
                          OR s.user_id = :vId) """;
            MapSqlParameterSource p = new MapSqlParameterSource();
            String postWhere = " AND p.status = 'AVAILABLE' " + postScope;
            if (!excludePostIds.isEmpty()) {
                postWhere += " AND p.id <> ALL(:feedExclude)";
                p.addValue("feedExclude", SqlArrays.bigint(excludePostIds), SqlArrays.arrayType());
            }
            return mixedPage(v, ViewMode.NORMAL, postWhere, shareScope, p, cursor, size);
        });
    }

    /**
     * Bảng tin nhóm của tôi: bài AVAILABLE + SOLD và lượt chia sẻ từ mọi nhóm viewer đã tham gia.
     * Khách hoặc chưa tham gia nhóm nào → danh sách rỗng.
     */
    public CursorResponse<PostDtos.PostSummary> joinedGroupsFeed(ViewerContext v, String cursor, Integer size) {
        if (v.memberGroupIds().isEmpty()) {
            CursorCodec.decode(cursor); // vẫn kiểm tra cursor hợp lệ
            return new CursorResponse<>(List.of(), null);
        }
        return mixedPage(v, ViewMode.NORMAL,
                " AND p.group_id = ANY(:vGroupIds) AND p.status IN ('AVAILABLE','SOLD')",
                " AND s.group_id = ANY(:vGroupIds)", new MapSqlParameterSource(), cursor, size);
    }

    /** GRP-16: bài AVAILABLE + SOLD và lượt chia sẻ vào nhóm. */
    public CursorResponse<PostDtos.PostSummary> groupPosts(ViewerContext v, long groupId, String cursor,
                                                           Integer size) {
        return mixedPage(v, ViewMode.ADMIN_GROUP,
                " AND p.group_id = :groupId AND p.status IN ('AVAILABLE','SOLD')", " AND s.group_id = :groupId",
                new MapSqlParameterSource("groupId", groupId), cursor, size);
    }

    /** Dòng thời gian trang cá nhân: bài AVAILABLE + SOLD của người dùng và các lượt họ chia sẻ. */
    public CursorResponse<PostDtos.PostSummary> timeline(ViewerContext v, long userId, String cursor, Integer size) {
        return mixedPage(v, ViewMode.NORMAL,
                " AND p.author_id = :uid AND p.status IN ('AVAILABLE','SOLD')", " AND s.user_id = :uid",
                new MapSqlParameterSource("uid", userId), cursor, size);
    }

    /** Một lượt chia sẻ dạng PostSummary (vừa tạo) — không kiểm tra quyền xem. */
    public PostDtos.PostSummary shareItem(long shareId, long postId, ViewerContext v) {
        PostDtos.PostSummary post = summaries(List.of(postId), v).get(0);
        return post.withShare(loadShares(List.of(shareId)).get(shareId));
    }

    /** POST-08: chỉ AVAILABLE, chế độ NORMAL (Admin như Member). */
    public PageResponse<PostDtos.PostSummary> search(ViewerContext v, PostDtos.SearchParams s, PageQuery page) {
        String q = s.q() == null ? "" : s.q().trim();
        if (q.length() > 100) {
            throw BusinessException.validation("q", "Từ khóa tối đa 100 ký tự");
        }
        if ((s.minPrice() != null && s.minPrice() < 0) || (s.maxPrice() != null && s.maxPrice() < 0)) {
            throw BusinessException.validation("minPrice", "Giá không được âm");
        }
        if (s.minPrice() != null && s.maxPrice() != null && s.minPrice() > s.maxPrice()) {
            throw new BusinessException(ErrorCode.INVALID_PRICE_RANGE);
        }
        String orderBy = switch (s.sort() == null || s.sort().isBlank() ? "newest" : s.sort()) {
            case "newest" -> ORDER_NEWEST;
            case "price_asc" -> " ORDER BY p.price ASC, p.id ASC ";
            case "price_desc" -> " ORDER BY p.price DESC, p.id DESC ";
            default -> throw BusinessException.validation("sort", "sort phải là newest, price_asc hoặc price_desc");
        };
        StringBuilder where = new StringBuilder(" AND p.status = 'AVAILABLE'");
        MapSqlParameterSource p = new MapSqlParameterSource();
        if (!q.isEmpty()) {
            where.append(" AND p.search_vector @@ plainto_tsquery('simple', unaccent_immutable(:q))");
            p.addValue("q", q);
        }
        if (s.categoryId() != null) {
            where.append(" AND p.category_id IN (SELECT id FROM categories WHERE id = :cat OR parent_id = :cat)");
            p.addValue("cat", s.categoryId());
        }
        if (s.brandId() != null) {
            where.append(" AND p.brand_id = :brand");
            p.addValue("brand", s.brandId());
        }
        if (s.modelId() != null) {
            where.append(" AND p.model_id = :model");
            p.addValue("model", s.modelId());
        }
        if (s.minPrice() != null) {
            where.append(" AND p.price >= :minPrice");
            p.addValue("minPrice", s.minPrice());
        }
        if (s.maxPrice() != null) {
            where.append(" AND p.price <= :maxPrice");
            p.addValue("maxPrice", s.maxPrice());
        }
        if (s.conditions() != null && !s.conditions().isEmpty()) {
            where.append(" AND p.condition IN (:conditions)");
            p.addValue("conditions", s.conditions().stream().map(PostCondition::name).toList());
        }
        if (s.location() != null && !s.location().isBlank()) {
            where.append(" AND unaccent_immutable(p.location) ILIKE").append(LikeSql.unaccentContains(":loc"));
            p.addValue("loc", s.location().trim());
        }
        String finalOrder = orderBy;
        return metrics.timeSearch(!q.isEmpty(),
                () -> offsetPage(v, ViewMode.NORMAL, where.toString(), p, finalOrder, page));
    }

    /** USER-04: bài trên trang cá nhân lẫn trong nhóm, không bao giờ HIDDEN/REMOVED. */
    public PageResponse<PostDtos.PostSummary> userPosts(ViewerContext v, long authorId, PostStatus status,
                                                        PageQuery page) {
        String statusCond = status == null ? " AND p.status IN ('AVAILABLE','SOLD')" : " AND p.status = :status";
        MapSqlParameterSource p = new MapSqlParameterSource("authorId", authorId)
                .addValue("status", status == null ? null : status.name());
        return offsetPage(v, ViewMode.NORMAL, " AND p.author_id = :authorId" + statusCond, p, ORDER_NEWEST, page);
    }

    public long countUserPosts(ViewerContext v, long authorId) {
        MapSqlParameterSource p = visibility.addParams(new MapSqlParameterSource("authorId", authorId), v);
        Long n = jdbc.queryForObject("SELECT count(*)" + PostVisibilityService.FROM + "WHERE "
                + visibility.predicate(v, ViewMode.NORMAL)
                + " AND p.author_id = :authorId AND p.status IN ('AVAILABLE','SOLD')", p, Long.class);
        return n == null ? 0 : n;
    }

    /** POST-07: bài của chính mình (không gồm bài đã xóa). */
    public PageResponse<PostDtos.PostSummary> myPosts(ViewerContext v, PostStatus status, PageQuery page) {
        MapSqlParameterSource p = new MapSqlParameterSource("me", v.viewerId())
                .addValue("status", status == null ? null : status.name())
                .addValue("limit", page.size()).addValue("offset", page.offset());
        String where = " WHERE p.author_id = :me AND p.deleted_at IS NULL"
                + (status == null ? "" : " AND p.status = :status");
        List<Long> ids = jdbc.queryForList("SELECT p.id FROM posts p" + where + ORDER_NEWEST
                + "LIMIT :limit OFFSET :offset", p, Long.class);
        Long total = jdbc.queryForObject("SELECT count(*) FROM posts p" + where, p, Long.class);
        return PageResponse.of(summaries(ids, v), page, total == null ? 0 : total);
    }

    /** SOC-07: bài đã lưu còn xem được, theo thời điểm lưu. */
    public PageResponse<PostDtos.PostSummary> savedPosts(ViewerContext v, PageQuery page) {
        MapSqlParameterSource p = visibility.addParams(new MapSqlParameterSource(), v)
                .addValue("limit", page.size()).addValue("offset", page.offset());
        String from = PostVisibilityService.FROM + "JOIN saved_posts s ON s.post_id = p.id AND s.user_id = :vId"
                + " WHERE " + visibility.predicate(v, ViewMode.NORMAL);
        List<Long> ids = jdbc.queryForList("SELECT p.id" + from
                + " ORDER BY s.created_at DESC, p.id DESC LIMIT :limit OFFSET :offset", p, Long.class);
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return PageResponse.of(summaries(ids, v), page, total == null ? 0 : total);
    }

    /** PostSummary của các bài trong ids mà viewer còn xem được (NORMAL) — dùng cho tin nhắn POST_LINK. */
    public List<PostDtos.PostSummary> visibleSummaries(List<Long> ids, ViewerContext v) {
        if (ids.isEmpty()) {
            return List.of();
        }
        MapSqlParameterSource p = visibility.params(v).addValue("ids", SqlArrays.bigint(ids), SqlArrays.arrayType());
        List<Long> visible = jdbc.queryForList("SELECT p.id" + PostVisibilityService.FROM + "WHERE p.id = ANY(:ids)"
                + " AND " + visibility.predicate(v, ViewMode.NORMAL), p, Long.class);
        return summaries(visible, v);
    }

    /** Bước (b): nạp PostSummary cho các id, giữ nguyên thứ tự. Một truy vấn. */
    public List<PostDtos.PostSummary> summaries(List<Long> ids, ViewerContext v) {
        return loadSummaries(ids, new MapSqlParameterSource("vId", v.viewerId()), "");
    }

    /** Kiểm tra quyền xem và nạp các bài AVAILABLE trong cùng một truy vấn. */
    public List<PostDtos.PostSummary> visibleAvailableSummaries(List<Long> ids, ViewerContext v) {
        return loadSummaries(ids, visibility.params(v),
                " AND p.status = 'AVAILABLE' AND " + visibility.predicate(v, ViewMode.NORMAL));
    }

    private List<PostDtos.PostSummary> loadSummaries(List<Long> ids, MapSqlParameterSource p, String extraWhere) {
        if (ids.isEmpty()) {
            return List.of();
        }
        p.addValue("ids", SqlArrays.bigint(ids), SqlArrays.arrayType());
        Map<Long, PostDtos.PostSummary> byId = new HashMap<>();
        jdbc.query("SELECT p.id, p.title, p.price, p.condition, p.location, p.status, p.visibility,"
                + " p.comment_count, p.reaction_count, p.created_at, g.id AS g_id, g.name AS g_name, g.cover_url AS g_cover, "
                + UserSummary.columns("u", "u_") + """
                , ARRAY(SELECT pi.url FROM post_images pi WHERE pi.post_id = p.id
                        ORDER BY pi.sort_order LIMIT 5) AS img_urls
                , ARRAY(SELECT pi.thumbnail_url FROM post_images pi WHERE pi.post_id = p.id
                        ORDER BY pi.sort_order LIMIT 5) AS img_thumbs
                , (SELECT count(*) FROM post_images pi WHERE pi.post_id = p.id) AS img_count
                , EXISTS (SELECT 1 FROM saved_posts s WHERE s.user_id = :vId AND s.post_id = p.id) AS saved
                , EXISTS (SELECT 1 FROM post_reactions pr WHERE pr.post_id = p.id AND pr.user_id = :vId) AS reacted
                """ + PostVisibilityService.FROM + "WHERE p.id = ANY(:ids)" + extraWhere, p, rs -> {
            long gid = rs.getLong("g_id");
            PostDtos.GroupRef group = rs.wasNull() ? null : new PostDtos.GroupRef(gid, rs.getString("g_name"),
                    rs.getString("g_cover"));
            String[] urls = (String[]) rs.getArray("img_urls").getArray();
            String[] thumbs = (String[]) rs.getArray("img_thumbs").getArray();
            List<PostDtos.ImageRef> images = new ArrayList<>();
            for (int i = 0; i < urls.length; i++) {
                images.add(new PostDtos.ImageRef(urls[i], thumbs[i]));
            }
            byId.put(rs.getLong("id"), new PostDtos.PostSummary(rs.getLong("id"), rs.getString("title"),
                    rs.getLong("price"), PostCondition.valueOf(rs.getString("condition")),
                    thumbs.length > 0 ? thumbs[0] : null, images, rs.getInt("img_count"),
                    rs.getString("location"), PostStatus.valueOf(rs.getString("status")),
                    PostVisibility.valueOf(rs.getString("visibility")), UserSummary.map(rs, "u_"), group,
                    rs.getInt("comment_count"), rs.getInt("reaction_count"), rs.getBoolean("reacted"),
                    rs.getBoolean("saved"), Jdbc.instant(rs, "created_at"), null, null));
        });
        return ids.stream().map(byId::get).filter(Objects::nonNull).toList();
    }

    private PageResponse<PostDtos.PostSummary> offsetPage(ViewerContext v, ViewMode mode, String extraWhere,
                                                          MapSqlParameterSource p, String orderBy, PageQuery page) {
        visibility.addParams(p, v).addValue("limit", page.size()).addValue("offset", page.offset());
        String where = " WHERE " + visibility.predicate(v, mode) + extraWhere;
        List<Long> ids = jdbc.queryForList("SELECT p.id" + PostVisibilityService.FROM + where + orderBy
                + "LIMIT :limit OFFSET :offset", p, Long.class);
        Long total = jdbc.queryForObject("SELECT count(*)" + PostVisibilityService.FROM + where, p, Long.class);
        return PageResponse.of(summaries(ids, v), page, total == null ? 0 : total);
    }

    private record FeedRow(long sortId, long postId, Long shareId, Instant createdAt) {
    }

    /**
     * Trang cursor trộn bài đăng và lượt chia sẻ, mới nhất trước. Mỗi nhánh tự lọc quyền xem, sắp xếp và LIMIT
     * (dùng index), rồi gộp. Lượt chia sẻ dùng sort id âm (-share.id) nên cặp (created_at, sort id) luôn duy nhất
     * và cursor "millis_sortId" dùng chung cho cả hai bảng.
     */
    private CursorResponse<PostDtos.PostSummary> mixedPage(ViewerContext v, ViewMode mode, String postWhere,
                                                           String shareWhere, MapSqlParameterSource p, String cursor,
                                                           Integer size) {
        int limit = PageQuery.clampSize(size, PageQuery.DEFAULT_SIZE);
        CursorCodec.Cursor c = CursorCodec.decode(cursor);
        visibility.addParams(p, v).addValue("limit", limit + 1);
        String postCursor = "";
        String shareCursor = "";
        if (c != null) {
            p.addValue("cTs", Jdbc.ts(c.createdAt())).addValue("cId", c.id());
            postCursor = " AND (p.created_at, p.id) < (:cTs, :cId)";
            shareCursor = " AND (s.created_at, -s.id) < (:cTs, :cId)";
        }
        String sql = "SELECT * FROM ("
                + "(SELECT p.id AS sort_id, p.id AS post_id, CAST(NULL AS bigint) AS share_id, p.created_at"
                + PostVisibilityService.FROM + " WHERE " + visibility.predicate(v, mode) + postWhere + postCursor
                + " ORDER BY p.created_at DESC, p.id DESC LIMIT :limit)"
                + " UNION ALL "
                + "(SELECT -s.id AS sort_id, p.id AS post_id, s.id AS share_id, s.created_at"
                + PostVisibilityService.SHARE_FROM + " WHERE " + visibility.sharePredicate(v, mode) + shareWhere
                + shareCursor + " ORDER BY s.created_at DESC, s.id ASC LIMIT :limit)"
                + ") x ORDER BY x.created_at DESC, x.sort_id DESC LIMIT :limit";
        List<FeedRow> rows = jdbc.query(sql, p, (rs, i) -> new FeedRow(rs.getLong("sort_id"), rs.getLong("post_id"),
                Jdbc.longOrNull(rs, "share_id"), Jdbc.instant(rs, "created_at")));

        String next = null;
        if (rows.size() > limit) {
            rows = rows.subList(0, limit);
            FeedRow last = rows.get(limit - 1);
            next = CursorCodec.encode(last.createdAt(), last.sortId());
        }
        Map<Long, PostDtos.PostSummary> posts = new HashMap<>();
        summaries(rows.stream().map(FeedRow::postId).distinct().toList(), v).forEach(x -> posts.put(x.id(), x));
        Map<Long, PostDtos.ShareInfo> shares = loadShares(rows.stream().map(FeedRow::shareId)
                .filter(Objects::nonNull).toList());
        List<PostDtos.PostSummary> items = new ArrayList<>();
        for (FeedRow r : rows) {
            PostDtos.PostSummary post = posts.get(r.postId());
            if (post != null) {
                items.add(r.shareId() == null ? post : post.withShare(shares.get(r.shareId())));
            }
        }
        return new CursorResponse<>(items, next);
    }

    private Map<Long, PostDtos.ShareInfo> loadShares(List<Long> ids) {
        Map<Long, PostDtos.ShareInfo> map = new HashMap<>();
        if (ids.isEmpty()) {
            return map;
        }
        jdbc.query("SELECT s.id, s.caption, s.visibility, s.created_at, sg.id AS sg_id, sg.name AS sg_name,"
                + " sg.cover_url AS sg_cover, " + UserSummary.columns("su", "su_")
                + " FROM post_shares s JOIN users su ON su.id = s.user_id LEFT JOIN groups sg ON sg.id = s.group_id"
                + " WHERE s.id = ANY(:ids)", new MapSqlParameterSource()
                .addValue("ids", SqlArrays.bigint(ids), SqlArrays.arrayType()), rs -> {
            long gid = rs.getLong("sg_id");
            PostDtos.GroupRef group = rs.wasNull() ? null
                    : new PostDtos.GroupRef(gid, rs.getString("sg_name"), rs.getString("sg_cover"));
            map.put(rs.getLong("id"), new PostDtos.ShareInfo(rs.getLong("id"), UserSummary.map(rs, "su_"),
                    rs.getString("caption"), group, PostVisibility.valueOf(rs.getString("visibility")),
                    Jdbc.instant(rs, "created_at")));
        });
        return map;
    }
}
