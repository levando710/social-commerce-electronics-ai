package com.techmarket.post.service;

import com.techmarket.common.db.SqlArrays;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Nơi DUY NHẤT cài quy tắc quyền xem bài (mục 5.4). Cung cấp predicate SQL dùng chung cho mọi danh sách
 * (lọc ở DB) và {@link #canView} cho API chi tiết — canView cũng chạy chính predicate này.
 * <p>
 * Truy vấn dùng predicate phải có {@link #FROM} (alias p = posts, u = tác giả, g = nhóm) và các tham số
 * từ {@link #params}. Điều kiện trạng thái riêng của từng danh sách (vd chỉ AVAILABLE) do nơi gọi thêm.
 */
@Service
public class PostVisibilityService {

    public static final String FROM = " FROM posts p JOIN users u ON u.id = p.author_id"
            + " LEFT JOIN groups g ON g.id = p.group_id ";

    private final NamedParameterJdbcTemplate jdbc;

    public PostVisibilityService(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public String predicate(ViewerContext v, ViewMode mode) {
        if (v.admin() && mode == ViewMode.ADMIN_DETAIL) {
            return " p.deleted_at IS NULL ";
        }
        String groupCond = v.admin() && mode == ViewMode.ADMIN_GROUP
                ? "(p.group_id IS NULL OR g.deleted_at IS NULL)"
                : "(p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE'"
                + " AND (g.privacy = 'PUBLIC' OR p.group_id = ANY(:vGroupIds))))";
        return """
                 p.deleted_at IS NULL AND (p.author_id = :vId OR (
                   p.status IN ('AVAILABLE','SOLD')
                   AND u.deleted_at IS NULL AND u.status <> 'LOCKED'
                   AND p.author_id <> ALL(:vBlockedIds)
                   AND %s
                   AND (p.group_id IS NOT NULL OR p.visibility = 'PUBLIC'
                        OR (EXISTS (SELECT 1 FROM follows f1 WHERE f1.follower_id = :vId AND f1.following_id = p.author_id)
                            AND EXISTS (SELECT 1 FROM follows f2 WHERE f2.follower_id = p.author_id AND f2.following_id = :vId)))
                 )) """.formatted(groupCond);
    }

    /** FROM cho truy vấn lượt chia sẻ: s = post_shares, su = người chia sẻ, sg = nhóm chia sẻ, p/u/g = bài gốc. */
    public static final String SHARE_FROM = " FROM post_shares s JOIN users su ON su.id = s.user_id"
            + " LEFT JOIN groups sg ON sg.id = s.group_id"
            + " JOIN posts p ON p.id = s.post_id JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id ";

    /**
     * Viewer thấy được lượt chia sẻ khi: thấy được bài gốc (predicate 5.4 trên p) VÀ lượt chia sẻ chưa xóa,
     * người chia sẻ không bị khóa/xóa, không có quan hệ chặn, nhóm chia sẻ (nếu có) xem được, và nếu là
     * FRIENDS thì viewer là bạn bè của người chia sẻ. Dùng kèm {@link #SHARE_FROM}.
     */
    public String sharePredicate(ViewerContext v, ViewMode mode) {
        String groupCond = v.admin() && mode == ViewMode.ADMIN_GROUP
                ? "(s.group_id IS NULL OR sg.deleted_at IS NULL)"
                : "(s.group_id IS NULL OR (sg.deleted_at IS NULL AND sg.status = 'ACTIVE'"
                + " AND (sg.privacy = 'PUBLIC' OR s.group_id = ANY(:vGroupIds))))";
        return predicate(v, mode) + """
                 AND s.deleted_at IS NULL AND su.deleted_at IS NULL AND (s.user_id = :vId OR (
                   su.status <> 'LOCKED' AND s.user_id <> ALL(:vBlockedIds)
                   AND %s
                   AND (s.group_id IS NOT NULL OR s.visibility = 'PUBLIC'
                        OR (EXISTS (SELECT 1 FROM follows f3 WHERE f3.follower_id = :vId AND f3.following_id = s.user_id)
                            AND EXISTS (SELECT 1 FROM follows f4 WHERE f4.follower_id = s.user_id AND f4.following_id = :vId)))
                 )) """.formatted(groupCond);
    }

    public MapSqlParameterSource params(ViewerContext v) {
        return addParams(new MapSqlParameterSource(), v);
    }

    public MapSqlParameterSource addParams(MapSqlParameterSource p, ViewerContext v) {
        return p.addValue("vId", v.viewerId())
                .addValue("vBlockedIds", SqlArrays.bigint(v.blockedIds()), SqlArrays.arrayType())
                .addValue("vGroupIds", SqlArrays.bigint(v.memberGroupIds()), SqlArrays.arrayType());
    }

    /** Bài xem được bởi viewer; không xem được → nơi gọi trả 404 POST_NOT_FOUND. */
    @Transactional(readOnly = true)
    public boolean canView(long postId, ViewerContext v, ViewMode mode) {
        Boolean r = jdbc.queryForObject("SELECT EXISTS (SELECT 1" + FROM + "WHERE p.id = :postId AND "
                + predicate(v, mode) + ")", params(v).addValue("postId", postId), Boolean.class);
        return Boolean.TRUE.equals(r);
    }
}
