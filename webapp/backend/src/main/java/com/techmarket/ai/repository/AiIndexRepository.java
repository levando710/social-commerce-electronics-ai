package com.techmarket.ai.repository;

import com.techmarket.common.db.Jdbc;
import com.techmarket.common.util.JsonUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Map;
import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class AiIndexRepository {

    // Posts of locked or deleted accounts are hidden by the visibility rules, so they must not take index slots.
    private static final String ACTIVE_AUTHOR = " AND u.deleted_at IS NULL AND u.status <> 'LOCKED' ";
    private static final String ACTIVE_GROUP = """
            AND (p.group_id IS NULL OR (g.deleted_at IS NULL AND g.status = 'ACTIVE'))
            """;

    private final NamedParameterJdbcTemplate jdbc;
    private final JsonUtil json;

    public List<Long> eligibleIdsAfter(long afterId, int pageSize) {
        return jdbc.queryForList("""
                SELECT p.id FROM posts p JOIN users u ON u.id = p.author_id LEFT JOIN groups g ON g.id = p.group_id
                WHERE p.id > :afterId AND p.deleted_at IS NULL
                  AND p.status = 'AVAILABLE' AND p.visibility = 'PUBLIC'
                  AND (p.group_id IS NULL OR g.privacy = 'PUBLIC')
                """ + ACTIVE_GROUP + ACTIVE_AUTHOR + """
                ORDER BY p.id LIMIT :limit
                """, new MapSqlParameterSource("afterId", afterId).addValue("limit", pageSize), Long.class);
    }

    public List<Long> groupPostIdsAfter(long groupId, long afterId, int pageSize) {
        return jdbc.queryForList("""
                SELECT id FROM posts WHERE group_id = :groupId AND id > :afterId AND deleted_at IS NULL
                ORDER BY id LIMIT :limit
                """, new MapSqlParameterSource("groupId", groupId).addValue("afterId", afterId)
                .addValue("limit", pageSize), Long.class);
    }

    public List<Long> authorPostIdsAfter(long authorId, long afterId, int pageSize) {
        return jdbc.queryForList("""
                SELECT id FROM posts WHERE author_id = :authorId AND id > :afterId AND deleted_at IS NULL
                ORDER BY id LIMIT :limit
                """, new MapSqlParameterSource("authorId", authorId).addValue("afterId", afterId)
                .addValue("limit", pageSize), Long.class);
    }

    public Optional<PostPayload> load(long postId) {
        return jdbc.query("""
                SELECT p.title, p.description, c.slug AS category_slug, b.name AS brand, m.name AS model,
                       p.price, p.condition, p.condition_percent, p.specs, p.location, p.status, p.visibility,
                       p.author_id, p.updated_at, p.group_id, g.privacy AS group_privacy,
                       ARRAY(SELECT pi.url FROM post_images pi WHERE pi.post_id = p.id ORDER BY pi.sort_order) AS images
                FROM posts p
                JOIN users u ON u.id = p.author_id
                JOIN categories c ON c.id = p.category_id
                JOIN brands b ON b.id = p.brand_id
                LEFT JOIN product_models m ON m.id = p.model_id
                LEFT JOIN groups g ON g.id = p.group_id
                WHERE p.id = :postId AND p.deleted_at IS NULL
                """ + ACTIVE_GROUP + ACTIVE_AUTHOR, new MapSqlParameterSource("postId", postId), (rs, row) -> new PostPayload(
                rs.getString("title"), rs.getString("description"), rs.getString("category_slug"),
                rs.getString("brand"), rs.getString("model"), rs.getLong("price"), rs.getString("condition"),
                Jdbc.intOrNull(rs, "condition_percent"), json.readMap(rs.getString("specs")),
                rs.getString("location"), List.of((String[]) rs.getArray("images").getArray()), rs.getString("status"),
                rs.getString("visibility"), rs.getLong("author_id"), Jdbc.instant(rs, "updated_at").toString(),
                Jdbc.longOrNull(rs, "group_id"), rs.getString("group_privacy"))).stream().findFirst();
    }

    public record PostPayload(String title, String description, String categorySlug, String brand, String model,
                              long price, String condition, Integer conditionPercent, Map<String, Object> specs,
                              String location, List<String> imageUrls, String status, String visibility,
                              long authorId, String updatedAt, Long groupId, String groupPrivacy) {
    }
}
