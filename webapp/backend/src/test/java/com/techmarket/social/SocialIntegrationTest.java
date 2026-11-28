package com.techmarket.social;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class SocialIntegrationTest extends IntegrationTest {

    /** Tạo hội thoại + tin nhắn trực tiếp để thỏa điều kiện đánh giá (Q38). */
    private void exchangeMessages(TestUser a, TestUser b, boolean both) {
        long u1 = Math.min(a.id(), b.id());
        long u2 = Math.max(a.id(), b.id());
        Long conv = jdbc.queryForObject("""
                INSERT INTO conversations (user1_id, user2_id) VALUES (?, ?)
                ON CONFLICT (user1_id, user2_id) DO UPDATE SET user1_id = EXCLUDED.user1_id RETURNING id""",
                Long.class, u1, u2);
        jdbc.update("INSERT INTO messages (conversation_id, sender_id, type, content) VALUES (?, ?, 'TEXT', 'hi')",
                conv, a.id());
        if (both) {
            jdbc.update("INSERT INTO messages (conversation_id, sender_id, type, content) VALUES (?, ?, 'TEXT', 'ok')",
                    conv, b.id());
        }
    }

    // ===== SOC-01..04 =====

    @Test
    void SOC01_follow_errorsAndFriend() throws Exception {
        TestUser a = createUser("f1");
        TestUser b = createUser("f2");
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/follow"), a))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("CANNOT_FOLLOW_SELF"));
        mvc.perform(authed(post("/api/v1/users/999999/follow"), a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("USER_NOT_FOUND"));
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/follow"), a))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.isFollowing").value(true))
                .andExpect(jsonPath("$.data.isFriend").value(false));
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/follow"), a))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("ALREADY_FOLLOWING"));
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/follow"), b))
                .andExpect(jsonPath("$.data.isFriend").value(true));
        mvc.perform(getAs("/api/v1/users/me/friends", a))
                .andExpect(jsonPath("$.data.items[0].id").value(b.id()));
        mvc.perform(getAs("/api/v1/users/me/friends?q=khong-co-ai", a))
                .andExpect(jsonPath("$.data.totalItems").value(0));
        mvc.perform(get("/api/v1/users/" + b.id() + "/followers"))
                .andExpect(jsonPath("$.data.items[0].id").value(a.id()));
        mvc.perform(get("/api/v1/users/" + a.id() + "/following"))
                .andExpect(jsonPath("$.data.items[0].id").value(b.id()));

        mvc.perform(deleteAs("/api/v1/users/" + b.id() + "/follow", a)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/users/" + b.id() + "/follow", a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("NOT_FOLLOWING"));
    }

    @Test
    void BLK01_block_removesFollowsBothWays_andBlocksInteractions() throws Exception {
        TestUser a = createUser("b1");
        TestUser b = createUser("b2");
        TestUser c = createUser("b3");
        befriend(a, b);
        follow(c, b);
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/block"), a))
                .andExpect(jsonPath("$.error.code").value("CANNOT_BLOCK_SELF"));
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/block"), a)).andExpect(status().isNoContent());
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/block"), a))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("ALREADY_BLOCKED"));
        assertThat(jdbc.queryForObject("""
                SELECT count(*) FROM follows WHERE (follower_id = ? AND following_id = ?)
                   OR (follower_id = ? AND following_id = ?)""", Integer.class, a.id(), b.id(), b.id(), a.id()))
                .isZero();
        // người bị chặn không follow lại được
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/follow"), b))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("BLOCKED_RELATIONSHIP"));
        // người bị chặn không thấy trong danh sách follower của người khác
        mvc.perform(getAs("/api/v1/users/" + b.id() + "/followers", a)).andExpect(status().isNotFound());
        mvc.perform(getAs("/api/v1/users/me/blocks", a))
                .andExpect(jsonPath("$.data.items[0].user.id").value(b.id()))
                .andExpect(jsonPath("$.data.items[0].blockedAt").isString());

        mvc.perform(deleteAs("/api/v1/users/" + b.id() + "/block", a)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/users/" + b.id() + "/block", a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("NOT_BLOCKED"));
        // bỏ chặn không khôi phục follow
        assertThat(jdbc.queryForObject("SELECT count(*) FROM follows WHERE follower_id = ? AND following_id = ?",
                Integer.class, a.id(), b.id())).isZero();
    }

    // ===== FEED-01 =====

    @Test
    void FEED01_cursor_noDuplicatesNoGaps() throws Exception {
        TestUser a = createUser("feed");
        List<Long> created = new ArrayList<>();
        for (int i = 0; i < 5; i++) {
            created.add(createPost(a));
        }
        List<Long> seen = new ArrayList<>();
        String cursor = null;
        for (int guard = 0; guard < 500; guard++) {
            var b = getAs("/api/v1/feed", a).param("size", "2");
            if (cursor != null) {
                b.param("cursor", cursor);
            }
            JsonNode data = body(mvc.perform(b).andExpect(status().isOk()).andReturn()).get("data");
            data.get("items").forEach(n -> seen.add(n.get("id").asLong()));
            if (data.get("nextCursor").isNull() || seen.containsAll(created)) {
                break;
            }
            cursor = data.get("nextCursor").asText();
        }
        Set<Long> unique = new HashSet<>(seen);
        assertThat(unique).hasSameSizeAs(seen);
        assertThat(seen).containsAll(created);
        // mới nhất trước
        assertThat(seen.indexOf(created.get(4))).isLessThan(seen.indexOf(created.get(0)));

        mvc.perform(get("/api/v1/feed").param("cursor", "%%%rac"))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }

    @Test
    void FEED01_guestSeesPublicOnly_memberSeesFriends() throws Exception {
        TestUser a = createUser("fd-a");
        TestUser f = createUser("fd-f");
        befriend(a, f);
        long friendsOnly = createPost(a, Map.of("visibility", "FRIENDS"));
        long pub = createPost(a);
        List<Long> guest = feedIds(null);
        assertThat(guest).contains(pub).doesNotContain(friendsOnly);
        assertThat(feedIds(f)).contains(pub, friendsOnly);
    }

    private List<Long> feedIds(TestUser u) throws Exception {
        var b = u == null ? get("/api/v1/feed") : getAs("/api/v1/feed", u);
        JsonNode items = body(mvc.perform(b.param("size", "50")).andReturn()).at("/data/items");
        List<Long> ids = new ArrayList<>();
        items.forEach(n -> ids.add(n.get("id").asLong()));
        return ids;
    }

    // ===== CMT-01..04 =====

    @Test
    void CMT_createReplyEditDelete() throws Exception {
        TestUser owner = createUser("c-o");
        TestUser x = createUser("c-x");
        TestUser y = createUser("c-y");
        long postId = createPost(owner);

        JsonNode root = body(mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                Map.of("content", "  Còn hàng không?  ")), x)).andExpect(status().isCreated()).andReturn()).get("data");
        long rootId = root.get("id").asLong();
        assertThat(root.get("content").asText()).isEqualTo("Còn hàng không?");

        long replyId = body(mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                Map.of("content", "Còn bạn", "parentId", rootId)), owner)).andReturn()).at("/data/id").asLong();
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                        Map.of("content", "cấp 2", "parentId", replyId)), y))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("REPLY_DEPTH_EXCEEDED"));
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                        Map.of("content", "x", "parentId", 999999)), y))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("COMMENT_NOT_FOUND"));

        mvc.perform(get("/api/v1/posts/" + postId + "/comments"))
                .andExpect(jsonPath("$.data.items[0].id").value(rootId))
                .andExpect(jsonPath("$.data.items[0].replyCount").value(1))
                .andExpect(jsonPath("$.data.items[0].canDelete").value(false));
        mvc.perform(getAs("/api/v1/posts/" + postId + "/comments", owner))
                .andExpect(jsonPath("$.data.items[0].canDelete").value(true));
        mvc.perform(get("/api/v1/posts/" + postId + "/comments").param("parentId", String.valueOf(rootId)))
                .andExpect(jsonPath("$.data.items[0].id").value(replyId));
        assertThat(commentCount(postId)).isEqualTo(2);

        clock.advance(java.time.Duration.ofSeconds(5));
        mvc.perform(authed(putJson("/api/v1/comments/" + rootId, Map.of("content", "Sửa")), y))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_COMMENT_OWNER"));
        mvc.perform(authed(putJson("/api/v1/comments/" + rootId, Map.of("content", "Sửa")), x))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.isEdited").value(true));

        mvc.perform(deleteAs("/api/v1/comments/" + rootId, y))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("FORBIDDEN"));
        // chủ bài xóa bình luận gốc → xóa luôn trả lời (Q14)
        mvc.perform(deleteAs("/api/v1/comments/" + rootId, owner)).andExpect(status().isNoContent());
        assertThat(commentCount(postId)).isZero();
        mvc.perform(get("/api/v1/posts/" + postId + "/comments")).andExpect(jsonPath("$.data.totalItems").value(0));
        mvc.perform(deleteAs("/api/v1/comments/" + replyId, owner)).andExpect(status().isNotFound());
    }

    @Test
    void CMT_blockedAndAdminDelete() throws Exception {
        TestUser owner = createUser("cb-o");
        TestUser x = createUser("cb-x");
        TestUser z = createUser("cb-z");
        TestUser admin = loginAdmin();
        long postId = createPost(owner);
        long cid = body(mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                Map.of("content", "hello")), x)).andReturn()).at("/data/id").asLong();

        // z chặn x → bình luận của x bị lọc khỏi danh sách của z
        mvc.perform(authed(post("/api/v1/users/" + x.id() + "/block"), z));
        mvc.perform(getAs("/api/v1/posts/" + postId + "/comments", z)).andExpect(jsonPath("$.data.totalItems").value(0));
        mvc.perform(get("/api/v1/posts/" + postId + "/comments")).andExpect(jsonPath("$.data.totalItems").value(1));
        // z không trả lời được bình luận của x
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                        Map.of("content", "a", "parentId", cid)), z))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("BLOCKED_RELATIONSHIP"));
        // chủ bài chặn z → z không bình luận được bài (bài cũng bị ẩn → 404)
        mvc.perform(authed(post("/api/v1/users/" + z.id() + "/block"), owner));
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments", Map.of("content", "a")), z))
                .andExpect(status().isNotFound());

        mvc.perform(deleteAs("/api/v1/comments/" + cid, admin)).andExpect(status().isNoContent());
        assertThat(jdbc.queryForObject("SELECT count(*) FROM admin_audit_logs WHERE action = 'COMMENT_DELETED' AND target_id = ?",
                Integer.class, cid)).isEqualTo(1);
    }

    private int commentCount(long postId) {
        return jdbc.queryForObject("SELECT comment_count FROM posts WHERE id = ?", Integer.class, postId);
    }

    // ===== RATE-01..04 =====

    @Test
    void RATE_requiresMutualMessages_andRecalculatesAverage() throws Exception {
        TestUser seller = createUser("r-s");
        TestUser b1 = createUser("r-b1");
        TestUser b2 = createUser("r-b2");
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 5)), seller))
                .andExpect(jsonPath("$.error.code").value("CANNOT_RATE_SELF"));
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 6)), b1))
                .andExpect(jsonPath("$.error.code").value("INVALID_STARS"));
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 5)), b1))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("RATING_NOT_ALLOWED"));
        exchangeMessages(b1, seller, false);
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 5)), b1))
                .andExpect(jsonPath("$.error.code").value("RATING_NOT_ALLOWED"));
        exchangeMessages(seller, b1, false);
        mvc.perform(getAs("/api/v1/users/" + seller.id(), b1))
                .andExpect(jsonPath("$.data.relationship.canRate").value(true));
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating",
                        Map.of("stars", 5, "comment", "Uy tín")), b1))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.ratingAvg").value(5.0))
                .andExpect(jsonPath("$.data.ratingCount").value(1))
                .andExpect(jsonPath("$.data.rating.rater.id").value(b1.id()));

        exchangeMessages(b2, seller, true);
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 4)), b2))
                .andExpect(jsonPath("$.data.ratingAvg").value(4.5));
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 2)), b2))
                .andExpect(jsonPath("$.data.ratingAvg").value(3.5))
                .andExpect(jsonPath("$.data.ratingCount").value(2));
        mvc.perform(get("/api/v1/users/" + seller.id() + "/ratings"))
                .andExpect(jsonPath("$.data.summary.count").value(2))
                .andExpect(jsonPath("$.data.summary.distribution.5").value(1))
                .andExpect(jsonPath("$.data.summary.distribution.2").value(1))
                .andExpect(jsonPath("$.data.items.totalItems").value(2));
        mvc.perform(get("/api/v1/users/" + seller.id() + "/ratings?stars=5"))
                .andExpect(jsonPath("$.data.items.totalItems").value(1));
        mvc.perform(getAs("/api/v1/users/" + seller.id() + "/rating/me", b2))
                .andExpect(jsonPath("$.data.stars").value(2));

        mvc.perform(deleteAs("/api/v1/users/" + seller.id() + "/rating", b2)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/users/" + seller.id() + "/rating", b2))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("RATING_NOT_FOUND"));
        mvc.perform(getAs("/api/v1/users/" + seller.id() + "/rating/me", b2)).andExpect(status().isNotFound());
        assertThat(jdbc.queryForObject("SELECT rating_avg FROM users WHERE id = ?", java.math.BigDecimal.class,
                seller.id())).isEqualByComparingTo("5.0");

        // chặn → không đánh giá được, đánh giá cũ giữ nguyên
        mvc.perform(authed(post("/api/v1/users/" + b1.id() + "/block"), seller));
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 1)), b1))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("BLOCKED_RELATIONSHIP"));
        assertThat(jdbc.queryForObject("SELECT rating_count FROM users WHERE id = ?", Integer.class, seller.id()))
                .isEqualTo(1);
    }
}
