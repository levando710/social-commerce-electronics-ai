package com.techmarket.post.service;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.post.dto.PostDtos;
import com.techmarket.post.entity.PostStatus;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;

/** Ghi nhận ai đã mua một bài. Chỉ chọn được người đã nhắn tin về chính bài đó. */
@Service
@RequiredArgsConstructor
public class PostSaleService {

    // A buyer is someone who sent something about this post: opening the chat from the post sends its link.
    private static final String CANDIDATES = """
            SELECT DISTINCT u.id, u.full_name FROM messages m
            JOIN posts p ON p.id = m.post_id
            JOIN users u ON u.id = m.sender_id
            WHERE m.post_id = :post AND m.sender_id <> p.author_id AND m.removed_at IS NULL
            ORDER BY u.full_name, u.id""";

    private final NamedParameterJdbcTemplate jdbc;

    /** The caller checks that the person asking owns the post. */
    public List<PostDtos.BuyerCandidate> candidates(long postId) {
        return jdbc.query(CANDIDATES, new MapSqlParameterSource("post", postId),
                (rs, i) -> new PostDtos.BuyerCandidate(rs.getLong("id"), rs.getString("full_name")));
    }

    /** Keep the sale row in step with the status: no longer sold means no buyer. */
    void apply(long postId, PostStatus status, Long buyerId) {
        MapSqlParameterSource p = new MapSqlParameterSource("post", postId).addValue("buyer", buyerId);
        if (status != PostStatus.SOLD) {
            jdbc.update("DELETE FROM post_sales WHERE post_id = :post", p);
            if (buyerId != null) {
                throw BusinessException.validation("buyerId", "Chỉ chọn người mua khi đánh dấu đã bán");
            }
            return;
        }
        if (buyerId == null) {
            return;
        }
        if (candidates(postId).stream().noneMatch(candidate -> candidate.id() == buyerId)) {
            throw BusinessException.validation("buyerId", "Người mua phải là người đã nhắn tin về bài này");
        }
        jdbc.update("""
                INSERT INTO post_sales (post_id, buyer_id) VALUES (:post, :buyer)
                ON CONFLICT (post_id) DO UPDATE SET buyer_id = excluded.buyer_id, created_at = now()""", p);
    }
}
