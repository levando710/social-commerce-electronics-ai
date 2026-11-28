package com.techmarket.admin.service;

import com.techmarket.common.db.Jdbc;
import com.techmarket.report.model.ReportTargetType;
import com.techmarket.user.dto.UserSummary;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Tóm tắt đối tượng bị báo cáo cho màn hình chi tiết báo cáo của Admin (ADM-05). */
@Component
@RequiredArgsConstructor
public class ReportTargetSummaries {

    private final NamedParameterJdbcTemplate jdbc;

    /** Tóm tắt đối tượng bị báo cáo, đọc cả khi đã xóa mềm. */
    public Map<String, Object> summary(ReportTargetType type, long id) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", id);
        Map<String, Object> t = new LinkedHashMap<>();
        t.put("id", id);
        switch (type) {
            case POST -> jdbc.query("SELECT p.title, p.price, p.status, p.deleted_at, " + UserSummary.columns("u", "u_")
                    + ", (SELECT thumbnail_url FROM post_images i WHERE i.post_id = p.id ORDER BY sort_order LIMIT 1)"
                    + " AS thumb FROM posts p JOIN users u ON u.id = p.author_id WHERE p.id = :id", p, rs -> {
                t.put("title", rs.getString("title"));
                t.put("price", rs.getLong("price"));
                t.put("status", rs.getString("status"));
                t.put("thumbnailUrl", rs.getString("thumb"));
                t.put("author", UserSummary.map(rs, "u_"));
                t.put("deleted", rs.getTimestamp("deleted_at") != null);
            });
            case COMMENT -> jdbc.query("SELECT c.content, c.post_id, c.deleted_at, " + UserSummary.columns("u", "u_")
                    + " FROM comments c JOIN users u ON u.id = c.user_id WHERE c.id = :id", p, rs -> {
                t.put("content", rs.getString("content"));
                t.put("postId", rs.getLong("post_id"));
                t.put("author", UserSummary.map(rs, "u_"));
                t.put("deleted", rs.getTimestamp("deleted_at") != null);
            });
            case USER -> jdbc.query("SELECT full_name, email, status FROM users WHERE id = :id", p, rs -> {
                t.put("fullName", rs.getString("full_name"));
                t.put("email", rs.getString("email"));
                t.put("status", rs.getString("status"));
            });
            case GROUP -> jdbc.query("SELECT g.name, g.privacy, g.status, g.deleted_at, "
                    + UserSummary.columns("u", "u_") + " FROM groups g JOIN users u ON u.id = g.owner_id"
                    + " WHERE g.id = :id", p, rs -> {
                t.put("name", rs.getString("name"));
                t.put("privacy", rs.getString("privacy"));
                t.put("status", rs.getString("status"));
                t.put("owner", UserSummary.map(rs, "u_"));
                t.put("deleted", rs.getTimestamp("deleted_at") != null);
            });
            case MESSAGE -> {
                jdbc.query("SELECT m.*, " + UserSummary.columns("u", "u_")
                        + " FROM messages m JOIN users u ON u.id = m.sender_id WHERE m.id = :id", p, rs -> {
                    t.put("conversationId", rs.getLong("conversation_id"));
                    t.put("sender", UserSummary.map(rs, "u_"));
                    t.put("type", rs.getString("type"));
                    t.put("content", rs.getString("content"));
                    t.put("imageUrl", rs.getString("image_url"));
                    t.put("createdAt", Jdbc.instant(rs, "created_at"));
                    t.put("removed", rs.getTimestamp("removed_at") != null);
                });
                if (t.containsKey("conversationId")) {
                    p.addValue("conv", t.get("conversationId"));
                    List<Map<String, Object>> context = new ArrayList<>(jdbc.query("""
                            SELECT * FROM (SELECT * FROM messages WHERE conversation_id = :conv AND id < :id
                                           ORDER BY id DESC LIMIT 5) b ORDER BY id""", p, (rs, i) -> contextItem(rs)));
                    context.addAll(jdbc.query("""
                            SELECT * FROM messages WHERE conversation_id = :conv AND id > :id ORDER BY id LIMIT 5""",
                            p, (rs, i) -> contextItem(rs)));
                    t.put("context", context);
                }
            }
        }
        return t;
    }

    private static Map<String, Object> contextItem(java.sql.ResultSet rs) throws java.sql.SQLException {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", rs.getLong("id"));
        m.put("senderId", rs.getLong("sender_id"));
        m.put("type", rs.getString("type"));
        m.put("content", rs.getString("content"));
        m.put("imageUrl", rs.getString("image_url"));
        m.put("createdAt", Jdbc.instant(rs, "created_at"));
        return m;
    }
}
