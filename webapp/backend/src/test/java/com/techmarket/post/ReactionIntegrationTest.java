package com.techmarket.post;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ReactionIntegrationTest extends IntegrationTest {

    private static String url(long postId) {
        return "/api/v1/posts/" + postId + "/reactions";
    }

    private void react(TestUser u, long postId, boolean reacted, int count) throws Exception {
        var request = reacted ? put(url(postId)) : delete(url(postId));
        mvc.perform(authed(request, u))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.postId").value(postId))
                .andExpect(jsonPath("$.data.isReacted").value(reacted))
                .andExpect(jsonPath("$.data.reactionCount").value(count));
    }

    private int storedCount(long postId) {
        return jdbc.queryForObject("SELECT reaction_count FROM posts WHERE id = ?", Integer.class, postId);
    }

    private int rows(long postId) {
        return jdbc.queryForObject("SELECT count(*) FROM post_reactions WHERE post_id = ?", Integer.class, postId);
    }

    private JsonNode data(TestUser viewer, String path) throws Exception {
        var request = viewer == null ? get(path) : getAs(path, viewer);
        return body(mvc.perform(request).andExpect(status().isOk()).andReturn()).get("data");
    }

    /** Mọi mục của bài trong một danh sách phải có đúng reactionCount / isReacted. */
    private void assertListed(TestUser viewer, String path, long postId, int count, boolean reacted) throws Exception {
        List<JsonNode> found = new ArrayList<>();
        data(viewer, path).get("items").forEach(item -> {
            if (item.get("id").asLong() == postId) {
                found.add(item);
            }
        });
        assertThat(found).as(path).isNotEmpty().allSatisfy(item -> {
            assertThat(item.get("reactionCount").asInt()).isEqualTo(count);
            assertThat(item.get("isReacted").asBoolean()).isEqualTo(reacted);
        });
    }

    private long group(TestUser owner, String privacy) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Nhóm " + token(),
                "privacy", privacy)), owner)).andExpect(status().isCreated()).andReturn()).at("/data/id").asLong();
    }

    @Test
    void react_andUnreact_areIdempotent() throws Exception {
        TestUser author = createUser("rx-a");
        TestUser fan = createUser("rx-f");
        TestUser other = createUser("rx-o");
        long postId = createPost(author);

        react(fan, postId, false, 0); // bỏ tim khi chưa thả
        react(fan, postId, true, 1);
        react(fan, postId, true, 1);
        mvc.perform(authed(putJson(url(postId), Map.of("type", "heart")), fan))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.reactionCount").value(1));
        mvc.perform(authed(putJson(url(postId), Map.of()), other))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.reactionCount").value(2));
        react(author, postId, true, 3); // chủ bài cũng được thả tim
        react(fan, postId, false, 2);
        react(fan, postId, false, 2);
        assertThat(storedCount(postId)).isEqualTo(rows(postId)).isEqualTo(2);
    }

    @Test
    void invalidType_returns400_andUnauthenticated_returns401() throws Exception {
        TestUser author = createUser("rx-v");
        long postId = createPost(author);
        mvc.perform(authed(putJson(url(postId), Map.of("type", "like")), author))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"))
                .andExpect(jsonPath("$.error.details[0].field").value("type"));
        mvc.perform(put(url(postId))).andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
        mvc.perform(delete(url(postId))).andExpect(status().isUnauthorized());
        mvc.perform(get(url(postId))).andExpect(status().isOk());
        mvc.perform(getAs(url(postId) + "?cursor=%21%21", author)).andExpect(status().isBadRequest());
        mvc.perform(getAs(url(postId) + "?limit=0", author)).andExpect(status().isBadRequest());
        assertThat(rows(postId)).isZero();
    }

    private void assertNotFound(TestUser viewer, long postId) throws Exception {
        for (var request : List.of(put(url(postId)), delete(url(postId)), get(url(postId)))) {
            mvc.perform(authed(request, viewer))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.error.code").value("POST_NOT_FOUND"));
        }
    }

    @Test
    void nonexistentOrInvisiblePost_returns404() throws Exception {
        TestUser author = createUser("rx-h");
        TestUser viewer = createUser("rx-w");
        assertNotFound(viewer, 999_999_999L);

        long friendsOnly = createPost(author, Map.of("visibility", "FRIENDS"));
        assertNotFound(viewer, friendsOnly);
        mvc.perform(get(url(friendsOnly))).andExpect(status().isNotFound());
        befriend(author, viewer);
        react(viewer, friendsOnly, true, 1);

        long inPrivateGroup = createPost(author, Map.of("groupId", group(author, "PRIVATE")));
        assertNotFound(viewer, inPrivateGroup);

        long hidden = createPost(author);
        jdbc.update("UPDATE posts SET status = 'HIDDEN' WHERE id = ?", hidden);
        assertNotFound(viewer, hidden);

        long deleted = createPost(author);
        react(viewer, deleted, true, 1);
        mvc.perform(deleteAs("/api/v1/posts/" + deleted, author)).andExpect(status().isNoContent());
        assertNotFound(viewer, deleted);

        long lockedAuthorPost = createPost(author);
        lockUser(author.id());
        assertNotFound(viewer, lockedAuthorPost);
        unlockUser(author.id());

        long blocked = createPost(author);
        react(viewer, blocked, true, 1);
        mvc.perform(authed(post("/api/v1/users/" + viewer.id() + "/block"), author))
                .andExpect(status().is2xxSuccessful());
        assertNotFound(viewer, blocked);
        assertThat(storedCount(blocked)).isEqualTo(1); // chặn không xóa tim, bộ đếm vẫn khớp số dòng
        assertThat(rows(blocked)).isEqualTo(1);
    }

    @Test
    void concurrentRequests_countEachUserOnce() throws Exception {
        TestUser author = createUser("rx-c");
        long postId = createPost(author);
        List<TestUser> fans = new ArrayList<>();
        for (int i = 0; i < 6; i++) {
            fans.add(createUser("rx-c" + i));
        }
        // mỗi người gửi 4 request cùng lúc
        assertThat(concurrently(fans, 4, () -> put(url(postId)))).containsOnly(200);
        assertThat(storedCount(postId)).isEqualTo(rows(postId)).isEqualTo(fans.size());

        assertThat(concurrently(fans, 4, () -> delete(url(postId)))).containsOnly(200);
        assertThat(storedCount(postId)).isEqualTo(rows(postId)).isZero();
    }

    private List<Integer> concurrently(List<TestUser> users, int times,
                                       Supplier<MockHttpServletRequestBuilder> request) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(users.size() * times);
        CountDownLatch start = new CountDownLatch(1);
        try {
            List<Future<Integer>> futures = new ArrayList<>();
            for (TestUser user : users) {
                for (int i = 0; i < times; i++) {
                    Callable<Integer> call = () -> {
                        start.await();
                        return statusOf(authed(request.get(), user));
                    };
                    futures.add(pool.submit(call));
                }
            }
            start.countDown();
            List<Integer> statuses = new ArrayList<>();
            for (Future<Integer> future : futures) {
                statuses.add(future.get(30, TimeUnit.SECONDS));
            }
            return statuses;
        } finally {
            pool.shutdownNow();
        }
    }

    @Test
    void reacting_doesNotTouchUpdatedAt_orFeedOrder_andPostEditsKeepTheCount() throws Exception {
        TestUser author = createUser("rx-u");
        TestUser fan = createUser("rx-uf");
        long older = createPost(author);
        clock.advance(Duration.ofSeconds(5));
        long newer = createPost(author);
        Object updatedAt = jdbc.queryForObject("SELECT updated_at FROM posts WHERE id = ?", Object.class, older);
        String timeline = "/api/v1/users/" + author.id() + "/timeline";

        clock.advance(Duration.ofSeconds(5));
        react(fan, older, true, 1);
        assertThat(jdbc.queryForObject("SELECT updated_at FROM posts WHERE id = ?", Object.class, older))
                .isEqualTo(updatedAt);
        assertThat(data(fan, timeline).at("/items/0/id").asLong()).isEqualTo(newer);
        assertThat(data(fan, timeline).at("/items/1/id").asLong()).isEqualTo(older);

        mvc.perform(authed(putJson("/api/v1/posts/" + older, postBody(author, Map.of("title", "Giá mới"))), author))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.reactionCount").value(1))
                .andExpect(jsonPath("$.data.isReacted").value(false));
        mvc.perform(authed(patchJson("/api/v1/posts/" + older + "/status", Map.of("status", "SOLD")), author))
                .andExpect(status().isOk());
        assertThat(storedCount(older)).isEqualTo(1);
    }

    @Test
    void postResponses_includeReactionCountAndIsReacted() throws Exception {
        TestUser author = createUser("rx-p");
        TestUser fan = createUser("rx-pf");
        long groupId = group(author, "PUBLIC");
        String keyword = token();
        long postId = createPost(author, Map.of("title", "Máy " + keyword));
        long groupPost = createPost(author, Map.of("groupId", groupId));
        mvc.perform(authed(post("/api/v1/groups/" + groupId + "/join"), fan)).andExpect(status().is2xxSuccessful());

        JsonNode created = data(author, "/api/v1/posts/" + postId);
        assertThat(created.get("reactionCount").asInt()).isZero();
        assertThat(created.get("isReacted").asBoolean()).isFalse();

        react(fan, postId, true, 1);
        react(fan, groupPost, true, 1);
        mvc.perform(authed(post("/api/v1/posts/" + postId + "/save"), fan)).andExpect(status().isNoContent());
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/shares", Map.of()), fan))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.reactionCount").value(1))
                .andExpect(jsonPath("$.data.isReacted").value(true));

        for (TestUser viewer : new TestUser[] {fan, author, null}) {
            boolean reacted = viewer == fan;
            JsonNode detail = data(viewer, "/api/v1/posts/" + postId);
            assertThat(detail.get("reactionCount").asInt()).isEqualTo(1);
            assertThat(detail.get("isReacted").asBoolean()).isEqualTo(reacted);
            assertListed(viewer, "/api/v1/feed?size=50", postId, 1, reacted);
            assertListed(viewer, "/api/v1/posts/search?q=" + keyword, postId, 1, reacted);
            assertListed(viewer, "/api/v1/users/" + author.id() + "/posts", postId, 1, reacted);
            assertListed(viewer, "/api/v1/users/" + author.id() + "/timeline", postId, 1, reacted);
            assertListed(viewer, "/api/v1/users/" + fan.id() + "/timeline", postId, 1, reacted);
            assertListed(viewer, "/api/v1/groups/" + groupId + "/posts", groupPost, 1, reacted);
        }
        assertListed(fan, "/api/v1/groups/feed", groupPost, 1, true);
        assertListed(fan, "/api/v1/users/me/saved-posts", postId, 1, true);
        assertListed(author, "/api/v1/users/me/posts", postId, 1, false);
    }

    @Test
    void list_isNewestFirst_cursorPaged_andHidesLockedAndBlockedUsers() throws Exception {
        TestUser author = createUser("rx-l");
        TestUser viewer = createUser("rx-lv");
        long postId = createPost(author);
        List<Long> newestFirst = new ArrayList<>();
        List<TestUser> fans = new ArrayList<>();
        for (int i = 0; i < 5; i++) {
            TestUser fan = createUser("rx-l" + i);
            fans.add(fan);
            // hai người cuối cùng thời điểm → thứ tự phụ theo userId
            if (i < 4) {
                clock.advance(Duration.ofSeconds(1));
            }
            react(fan, postId, true, i + 1);
            newestFirst.add(0, fan.id());
        }

        List<Long> seen = new ArrayList<>();
        String cursor = "";
        int pages = 0;
        do {
            JsonNode page = data(null, url(postId) + "?limit=2" + cursor);
            page.get("items").forEach(item -> {
                assertThat(item.at("/user/fullName").asText()).isNotBlank();
                assertThat(item.get("reactedAt").asText()).isNotBlank();
                seen.add(item.at("/user/id").asLong());
            });
            cursor = page.get("nextCursor").isNull() ? null : "&cursor=" + page.get("nextCursor").asText();
            pages++;
        } while (cursor != null && pages < 10);
        assertThat(pages).isEqualTo(3);
        assertThat(seen).containsExactlyElementsOf(newestFirst);

        lockUser(fans.get(0).id());
        mvc.perform(authed(post("/api/v1/users/" + fans.get(1).id() + "/block"), viewer))
                .andExpect(status().is2xxSuccessful());
        List<Long> visible = new ArrayList<>();
        data(viewer, url(postId)).get("items").forEach(item -> visible.add(item.at("/user/id").asLong()));
        assertThat(visible).containsExactly(fans.get(4).id(), fans.get(3).id(), fans.get(2).id());
        assertThat(data(viewer, "/api/v1/posts/" + postId).get("reactionCount").asInt()).isEqualTo(5);
    }

    @Test
    void cascadeDeletes_keepCounterCorrect_andNoNotificationIsCreated() throws Exception {
        TestUser author = createUser("rx-d");
        TestUser fan = createUser("rx-df");
        long postId = createPost(author);
        String outbox = "SELECT count(*) FROM notification_outbox";
        int events = jdbc.queryForObject(outbox, Integer.class);
        react(fan, postId, true, 1);
        assertThat(jdbc.queryForObject(outbox, Integer.class)).isEqualTo(events);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM notifications WHERE recipient_id = ?",
                Integer.class, author.id())).isZero();

        // xóa cứng người dùng (chỉ còn dòng reaction tham chiếu theo CASCADE)
        long ghost = registerPending(uniqueEmail("rx-ghost"), PASSWORD, "Tạm");
        jdbc.update("INSERT INTO post_reactions (post_id, user_id) VALUES (?, ?)", postId, ghost);
        assertThat(storedCount(postId)).isEqualTo(2);
        jdbc.update("DELETE FROM otp_codes WHERE user_id = ?", ghost);
        jdbc.update("DELETE FROM users WHERE id = ?", ghost);
        assertThat(storedCount(postId)).isEqualTo(rows(postId)).isEqualTo(1);
    }
}
