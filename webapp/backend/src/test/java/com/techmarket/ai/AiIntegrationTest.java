package com.techmarket.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import com.techmarket.feed.service.FeedRecommendations;
import com.techmarket.support.IntegrationTest;
import com.techmarket.support.TestImages;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.util.ReflectionTestUtils;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.sql.Timestamp;
import java.time.Duration;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Base64;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Stream;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.asyncDispatch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.request;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AiIntegrationTest extends IntegrationTest {

    private static final String TOKEN = "integration-test-ai-token";
    private static final String PRIVATE_TITLE = "Confidential laptop from the private group";
    private static final String REINDEX = "/api/v1/admin/ai/reindex";
    private static final String HISTORY = "/api/v1/ai/conversations";
    private static final String FIRST_SESSION = HISTORY + "/one";
    private static final ObjectMapper STUB_JSON = new ObjectMapper();
    private static final List<Call> CALLS = new CopyOnWriteArrayList<>();
    private static final HttpServer AI = startStub();

    private static volatile String results = "[]";
    private static volatile String chatResponse;
    /** Answer to mode=graph; null: no graph mapping, so the content answer in content mode. */
    private static volatile String graphResults;
    private static final Answering CONTENT = new Answering();
    private static final Answering GRAPH = new Answering();

    @Autowired
    private FeedRecommendations feedRecommendations;

    @BeforeEach
    void resetRecommendations() {
        results = "[]";
        graphResults = null;
        CONTENT.reset();
        GRAPH.reset();
        forgetRecommendations();
    }

    @DynamicPropertySource
    static void aiProperties(DynamicPropertyRegistry registry) {
        registry.add("app.ai.enabled", () -> true);
        registry.add("app.ai.base-url", () -> "http://127.0.0.1:" + AI.getAddress().getPort());
        registry.add("app.ai.token", () -> TOKEN);
    }

    @AfterAll
    static void stopStub() {
        AI.stop(0);
    }

    @Test
    void searchRecommendationsAndChatHidePostsTheViewerCannotSee() throws Exception {
        TestUser author = createUser("ai-owner");
        TestUser viewer = createUser("ai-viewer");
        long visible = createPost(author);
        long privateGroup = insertPrivateGroup(author);
        long secret = createPost(author, Map.of("groupId", privateGroup, "title", PRIVATE_TITLE));
        long friendsOnly = createPost(author, Map.of("visibility", "FRIENDS"));
        long hidden = createPost(viewer);
        long sold = createPost(viewer);
        long deleted = createPost(viewer);
        TestUser blockedAuthor = createUser("ai-blocked");
        long blocked = createPost(blockedAuthor);
        jdbc.update("INSERT INTO user_blocks (blocker_id, blocked_id) VALUES (?, ?)", viewer.id(), blockedAuthor.id());
        jdbc.update("UPDATE posts SET status = 'HIDDEN' WHERE id = ?", hidden);
        jdbc.update("UPDATE posts SET status = 'SOLD' WHERE id = ?", sold);
        jdbc.update("UPDATE posts SET deleted_at = now() WHERE id = ?", deleted);

        results = STUB_JSON.writeValueAsString(List.of(
                Map.of("postId", secret, "reason", PRIVATE_TITLE), Map.of("postId", visible, "score", 0.5),
                Map.of("postId", friendsOnly), Map.of("postId", hidden), Map.of("postId", sold), Map.of("postId", deleted),
                Map.of("postId", blocked)));
        mvc.perform(authed(postJson("/api/v1/ai/search", Map.of("query", "laptop")), viewer))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.results.length()").value(1))
                .andExpect(jsonPath("$.data.results[0].post.id").value(visible))
                .andExpect(jsonPath("$.data.results[0].post.reactionCount").value(0))
                .andExpect(jsonPath("$.data.results[0].post.isReacted").value(false));
        mvc.perform(getAs("/api/v1/ai/recommendations?graph=true", viewer))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.results[0].post.id").value(visible));
        mvc.perform(getAs("/api/v1/ai/recommendations", viewer))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.mode").value("content"))
                .andExpect(jsonPath("$.data.results.length()").value(1))
                .andExpect(jsonPath("$.data.results[0].post.id").value(visible));

        String safeEvidence = evidence(visible, "Public title");
        String secretEvidence = evidence(secret, PRIVATE_TITLE);
        chatResponse = chatFrames(results, secretEvidence, PRIVATE_TITLE);
        assertThat(runChat(viewer)).containsSubsequence("event: constraints", "event: results", "event: evidence", "event: done")
                .contains("\"post\":{\"id\":" + visible + ",")
                .doesNotContain("event: token", PRIVATE_TITLE, "\"postId\":" + secret + ",");

        // The last evidence frame can expose a post that was absent from the results frame.
        String visibleResults = "[{\"postId\":" + visible + "}]";
        chatResponse = chatFrames(visibleResults, secretEvidence, PRIVATE_TITLE);
        assertThat(runChat(viewer)).doesNotContain("event: token", PRIVATE_TITLE, "\"postId\":" + secret + ",");

        chatResponse = chatFrames(visibleResults, safeEvidence, "Public title");
        assertThat(runChat(viewer)).containsSubsequence("event: constraints", "event: results", "event: token",
                "Public title", "event: evidence", "event: done");
    }

    @Test
    void forwardsMutationsAfterCommitAndReindexRequiresAdmin() throws Exception {
        TestUser author = createUser("ai-author");
        TestUser viewer = createUser("ai-member");
        long group = insertPrivateGroup(author);
        long privatePost = createPost(author, Map.of("groupId", group, "title", PRIVATE_TITLE));
        long listed = createPost(author);

        await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> {
            var matches = CALLS.stream().filter(call -> call.matches("PUT", postPath(privatePost))).toList();
            assertThat(matches).hasSize(1);
            Call indexed = matches.getFirst();
            assertThat(indexed.body().path("groupId").asLong()).isEqualTo(group);
            assertThat(indexed.body().path("groupPrivacy").asText()).isEqualTo("PRIVATE");
            assertThat(indexed.body().path("categorySlug").asText()).isEqualTo("dien-thoai");
            assertThat(indexed.body().path("imageUrls")).isNotEmpty();
        });

        String path = "/api/v1/posts/" + listed;
        mvc.perform(getAs(path, viewer)).andExpect(status().isOk());
        mvc.perform(authed(post(path + "/save"), viewer)).andExpect(status().isNoContent());
        mvc.perform(deleteAs(path + "/save", viewer)).andExpect(status().isNoContent());
        mvc.perform(authed(postJson(path + "/comments", Map.of("content", "Is this still available?")), viewer))
                .andExpect(status().isCreated());
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                assertThat(CALLS.stream().filter(call -> call.matches("POST", "/v1/events")
                                && call.body().path("postId").asLong() == listed
                                && call.body().path("userId").asLong() == viewer.id())
                        .map(call -> call.body().path("type").asText()).toList())
                        .containsExactly("VIEW", "SAVE", "UNSAVE", "COMMENT"));

        // asking the seller about a post is forwarded too; the seller writing about it is not
        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", author.id(), "postId", listed)), viewer))
                .andExpect(status().isOk());
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                assertThat(CALLS.stream().filter(call -> call.matches("POST", "/v1/events")
                                && call.body().path("postId").asLong() == listed
                                && call.body().path("type").asText().equals("MESSAGE"))
                        .map(call -> call.body().path("userId").asLong()).toList())
                        .containsExactly(viewer.id()));

        mvc.perform(authed(postJson("/api/v1/ai/searches", Map.of("query", "ram 16gb", "categorySlug", "laptop")),
                viewer)).andExpect(status().isNoContent());
        assertThat(CALLS.stream().filter(call -> call.matches("POST", "/v1/searches")
                        && call.body().path("userId").asLong() == viewer.id())
                .map(call -> call.body().path("query").asText() + "|" + call.body().path("categorySlug").asText())
                .toList()).containsExactly("ram 16gb|laptop");

        mvc.perform(authed(postJson("/api/v1/ai/price-estimate",
                        Map.of("categorySlug", "laptop", "title", "Dell i5 8GB", "specs", Map.of("ramGb", 8))), viewer))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.price").value(12500000));
        assertThat(CALLS.stream().filter(call -> call.matches("POST", "/v1/price-estimate"))
                .map(call -> call.body().path("title").asText() + "|" + call.body().path("specs").path("ramGb").asInt())
                .toList()).containsExactly("Dell i5 8GB|8");
        mvc.perform(authed(postJson("/api/v1/ai/price-estimate", Map.of("categorySlug", "laptop", "title", " ")), viewer))
                .andExpect(status().isBadRequest());

        mvc.perform(authed(post(REINDEX), viewer)).andExpect(status().isForbidden());
        long before = countCalls("PUT", postPath(listed));
        long privateBefore = countCalls("PUT", postPath(privatePost));
        mvc.perform(authed(post(REINDEX), loginAdmin())).andExpect(status().isOk());
        assertThat(countCalls("PUT", postPath(listed))).isEqualTo(before + 1);
        assertThat(countCalls("PUT", postPath(privatePost))).isEqualTo(privateBefore);

        mvc.perform(authed(patchJson("/api/v1/groups/" + group + "/settings",
                Map.of("privacy", "PUBLIC", "confirm", true)), author)).andExpect(status().isOk());
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> {
            var indexed = CALLS.stream().filter(call -> call.matches("PUT", postPath(privatePost))).toList();
            assertThat(indexed).hasSize(2);
            assertThat(indexed.getLast().body().path("groupPrivacy").asText()).isEqualTo("PUBLIC");
        });

        mvc.perform(deleteAs(path, author)).andExpect(status().isNoContent());
        await().atMost(Duration.ofSeconds(10)).until(() -> countCalls("DELETE", postPath(listed)) == 1);
    }

    @Test
    void heartsReachTheAiServiceOnlyWhenTheyChange() throws Exception {
        TestUser viewer = createUser("ai-heart");
        long listed = createPost(createUser("ai-heart-author"));
        String path = "/api/v1/posts/" + listed + "/reactions";
        for (int attempt = 0; attempt < 2; attempt++) {
            mvc.perform(authed(putJson(path, Map.of("type", "heart")), viewer)).andExpect(status().isOk());
        }
        for (int attempt = 0; attempt < 2; attempt++) {
            mvc.perform(deleteAs(path, viewer)).andExpect(status().isOk());
        }

        await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> assertThat(CALLS.stream()
                .filter(call -> call.matches("POST", "/v1/events")
                        && call.body().path("userId").asLong() == viewer.id())
                .map(call -> call.body().path("type").asText()).toList()).containsExactly("LIKE", "UNLIKE"));
    }

    @Test
    void adminDocumentsAreStoredIndexedAndRemoved() throws Exception {
        String base = "/api/v1/admin/knowledge";
        TestUser admin = loginAdmin();
        TestUser viewer = createUser("ai-knowledge");
        String title = "Hướng dẫn " + viewer.id();
        Map<String, String> body = Map.of("fileName", "guide.md", "content", "# " + title + "\n\nNội dung.");

        mvc.perform(authed(postJson(base, body), viewer)).andExpect(status().isForbidden());
        String created = mvc.perform(authed(postJson(base, body), admin)).andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.title").value(title))
                .andExpect(jsonPath("$.data.indexedAt").isNotEmpty())
                .andReturn().getResponse().getContentAsString(StandardCharsets.UTF_8);
        long id = STUB_JSON.readTree(created).path("data").path("id").asLong();
        assertThat(CALLS.stream().filter(call -> call.matches("PUT", "/v1/documents/" + id))
                .map(call -> call.body().path("title").asText()).toList()).containsExactly(title);
        mvc.perform(authed(postJson(base, body), admin)).andExpect(status().isConflict());
        mvc.perform(authed(postJson(base, Map.of("content", " ")), admin)).andExpect(status().isBadRequest());
        mvc.perform(getAs(base + "/" + id, admin)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.content").value("# " + title + "\n\nNội dung."));

        long before = countCalls("PUT", "/v1/documents/" + id);
        mvc.perform(authed(post(REINDEX), admin)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.documents").isNumber());
        assertThat(countCalls("PUT", "/v1/documents/" + id)).isEqualTo(before + 1);

        mvc.perform(deleteAs(base + "/" + id, admin)).andExpect(status().isNoContent());
        assertThat(countCalls("DELETE", "/v1/documents/" + id)).isEqualTo(1);
        mvc.perform(getAs(base + "/" + id, admin)).andExpect(status().isNotFound());
        assertThat(jdbc.queryForList("""
                SELECT action FROM admin_audit_logs WHERE target_type = 'KNOWLEDGE' AND target_id = ? ORDER BY id
                """, String.class, id)).containsExactly("KNOWLEDGE_ADDED", "KNOWLEDGE_DELETED");
    }

    @Test
    void chatReturnsUnavailableBeforeSendingSseWhenUpstreamRejectsTheRequest() throws Exception {
        chatResponse = null;
        TestUser viewer = createUser("ai-unavailable");
        mvc.perform(authed(postJson("/api/v1/ai/chat", Map.of("sessionId", "one", "message", "hi"))
                        .accept(MediaType.TEXT_EVENT_STREAM), viewer))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.error.code").value("AI_UNAVAILABLE"));
    }

    @Test
    void chatWithAPictureSendsOnlyAShrunkCopyAndRefusesFilesThatAreNotImages() throws Exception {
        TestUser viewer = createUser("ai-photo");
        chatResponse = chatFrames("[]", "[]", "Answer");
        CALLS.clear();

        var started = mvc.perform(authed(multipart("/api/v1/ai/chat")
                        .file(new MockMultipartFile("image", "photo.jpg", "image/jpeg", TestImages.jpeg(800, 600)))
                        .param("sessionId", "photo-session").accept(MediaType.TEXT_EVENT_STREAM), viewer))
                .andExpect(request().asyncStarted()).andReturn();
        String stream = mvc.perform(asyncDispatch(started)).andExpect(status().isOk()).andReturn()
                .getResponse().getContentAsString(StandardCharsets.UTF_8);
        assertThat(stream).contains("Answer");

        JsonNode sent = CALLS.stream().filter(call -> call.matches("POST", "/v1/chat")).findFirst().orElseThrow().body();
        assertThat(sent.path("message").asText()).isEmpty();
        byte[] copy = Base64.getDecoder().decode(sent.path("image").asText());
        // a JPEG, re-encoded at the thumbnail size
        assertThat(copy).startsWith((byte) 0xFF, (byte) 0xD8);
        var decoded = javax.imageio.ImageIO.read(new java.io.ByteArrayInputStream(copy));
        assertThat(Math.max(decoded.getWidth(), decoded.getHeight())).isLessThanOrEqualTo(400);
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                mvc.perform(getAs(HISTORY, viewer)).andExpect(status().isOk())
                        .andExpect(jsonPath("$.data.items[0].title").value("(Tìm bằng ảnh)")));

        CALLS.clear();
        mvc.perform(authed(multipart("/api/v1/ai/chat")
                        .file(new MockMultipartFile("image", "a.jpg", "image/jpeg", "not an image".getBytes(StandardCharsets.UTF_8)))
                        .param("sessionId", "photo-session")
                        .accept(MediaType.TEXT_EVENT_STREAM, MediaType.APPLICATION_JSON), viewer))
                .andExpect(status().isUnsupportedMediaType());
        mvc.perform(authed(multipart("/api/v1/ai/chat").param("sessionId", "photo-session")
                        .accept(MediaType.TEXT_EVENT_STREAM, MediaType.APPLICATION_JSON), viewer))
                .andExpect(status().isBadRequest());
        assertThat(CALLS.stream().filter(call -> call.matches("POST", "/v1/chat"))).isEmpty();
    }

    @Test
    void historyIsOwnerScopedAndRechecksVisibility() throws Exception {
        TestUser viewer = createUser("ai-history-owner");
        TestUser author = createUser("ai-history-author");
        long listed = createPost(author);
        String hits = STUB_JSON.writeValueAsString(List.of(Map.of("postId", listed, "channels", Map.of("bm25", 1))));
        String answer = "Public answer";
        chatResponse = chatFrames(hits, evidence(listed, answer), answer);
        assertThat(runChat(viewer)).contains(answer);

        await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                mvc.perform(getAs(FIRST_SESSION, viewer)).andExpect(status().isOk())
                        .andExpect(jsonPath("$.data.turns[0].answer").value(answer))
                        .andExpect(jsonPath("$.data.turns[0].results[0].post.id").value(listed))
                        .andExpect(jsonPath("$.data.turns[0].results[0].channels.bm25").value(1)));
        assertThat(jdbc.queryForObject("""
                SELECT count(*) FROM ai_turns WHERE owner_id = ? AND jsonb_exists(results -> 0, 'post')
                """, Long.class, viewer.id())).isZero();

        mvc.perform(getAs(HISTORY, viewer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.items[0].title").value("hi"));
        mvc.perform(getAs(HISTORY, author)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.items").isEmpty());
        mvc.perform(getAs(FIRST_SESSION, author)).andExpect(status().isNotFound());
        mvc.perform(deleteAs(FIRST_SESSION, author)).andExpect(status().isNotFound());

        jdbc.update("UPDATE posts SET status = 'SOLD' WHERE id = ?", listed);
        mvc.perform(getAs(FIRST_SESSION, viewer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.turns[0].answer").doesNotExist())
                .andExpect(jsonPath("$.data.turns[0].results").isEmpty())
                .andExpect(jsonPath("$.data.turns[0].evidence").isEmpty());
        assertThat(runChat(viewer)).doesNotContain("event: token");
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                assertThat(jdbc.queryForObject("SELECT count(*) FROM ai_turns WHERE owner_id = ? AND answer IS NULL",
                        Long.class, viewer.id())).isEqualTo(1));

        mvc.perform(deleteAs(FIRST_SESSION, viewer)).andExpect(status().isNoContent());
        mvc.perform(getAs(FIRST_SESSION, viewer)).andExpect(status().isNotFound());
        mvc.perform(getAs(HISTORY, viewer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.items").isEmpty());
    }

    @Test
    void savesOnlyCompletedChatTurns() throws Exception {
        TestUser viewer = createUser("ai-history-interrupted");
        chatResponse = "event: constraints\ndata: []\n\nevent: results\ndata: []\n\n";
        assertThat(runChat(viewer)).doesNotContain("event: done");
        chatResponse = chatFrames("[]", "[]", "Completed answer");
        assertThat(runChat(viewer)).contains("event: done");
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                mvc.perform(getAs(FIRST_SESSION, viewer)).andExpect(status().isOk())
                        .andExpect(jsonPath("$.data.turns.length()").value(1))
                        .andExpect(jsonPath("$.data.turns[0].answer").value("Completed answer")));
    }

    @Test
    void feedFlagsOnlyPostsTheViewerMaySeeAndHasNotActedOn() throws Exception {
        TestUser viewer = createUser("feed-rec-viewer");
        TestUser author = createUser("feed-rec-author");
        TestUser filler = createUser("feed-rec-filler");
        long visible = oldPost(createUser("feed-rec-visible"), Map.of());
        long privateGroup = insertPrivateGroup(author);
        long secret = oldPost(author, Map.of("groupId", privateGroup, "title", PRIVATE_TITLE));
        long friendsOnly = oldPost(author, Map.of("visibility", "FRIENDS"));
        long hidden = oldPost(author, Map.of());
        long sold = oldPost(author, Map.of());
        long deleted = oldPost(author, Map.of());
        TestUser blockedAuthor = createUser("feed-rec-blocked");
        long blocked = oldPost(blockedAuthor, Map.of());
        long own = oldPost(viewer, Map.of());
        long saved = oldPost(author, Map.of());
        long reacted = oldPost(author, Map.of());
        long stale = createPost(author);
        age(stale, 31);
        jdbc.update("INSERT INTO user_blocks (blocker_id, blocked_id) VALUES (?, ?)", viewer.id(), blockedAuthor.id());
        jdbc.update("UPDATE posts SET status = 'HIDDEN' WHERE id = ?", hidden);
        jdbc.update("UPDATE posts SET status = 'SOLD' WHERE id = ?", sold);
        jdbc.update("UPDATE posts SET deleted_at = now() WHERE id = ?", deleted);
        jdbc.update("INSERT INTO saved_posts (user_id, post_id) VALUES (?, ?)", viewer.id(), saved);
        jdbc.update("INSERT INTO post_reactions (post_id, user_id) VALUES (?, ?)", reacted, viewer.id());
        for (int i = 0; i < 4; i++) {
            createPost(filler);
        }
        results = hits("similar", secret, friendsOnly, hidden, sold, deleted, blocked, own, saved, reacted, stale,
                visible);

        JsonNode page = feedPage(viewer, null, 5);

        // N C G N C: the only usable recommendation takes the first content slot, regular posts fill the rest
        assertThat(page.path("items")).hasSize(5);
        assertThat(flagged(page)).containsExactly(Map.entry(visible, "SIMILAR"));
        assertThat(page.at("/items/1/id").asLong()).isEqualTo(visible);
        assertThat(page.at("/items/1/recommendation/reason").asText())
                .isEqualTo("Nội dung gần với bài bạn đã xem, lưu hoặc hỏi người bán");
        assertThat(page.at("/items/0/recommendation").isNull()).isTrue();
    }

    @Test
    void feedPageHasFourRegularThreeContentAndThreeGraphPosts() throws Exception {
        TestUser viewer = createUser("feed-mix-viewer");
        TestUser seller = createUser("feed-mix-seller");
        List<Long> content = new ArrayList<>();
        List<Long> graph = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            content.add(oldPost(seller, Map.of()));
            graph.add(oldPost(seller, Map.of()));
        }
        for (int i = 0; i < 4; i++) {
            createPost(seller);
        }
        results = hits("category", content.toArray(Long[]::new));
        graphResults = hits("graph", graph.toArray(Long[]::new));

        JsonNode page = feedPage(viewer, null, 10);

        List<String> bases = new ArrayList<>();
        page.path("items").forEach(item -> bases.add(item.path("recommendation").path("basis").asText("-")));
        assertThat(bases).containsExactly("-", "CATEGORY", "GRAPH", "-", "CATEGORY", "GRAPH", "-", "CATEGORY",
                "GRAPH", "-");
        assertThat(List.of(1, 4, 7).stream().map(i -> page.at("/items/" + i + "/id").asLong()).toList())
                .isEqualTo(content.subList(0, 3));
        assertThat(List.of(2, 5, 8).stream().map(i -> page.at("/items/" + i + "/id").asLong()).toList())
                .isEqualTo(graph.subList(0, 3));
    }

    @Test
    void pagingTheBlendedFeedShowsEveryPostExactlyOnce() throws Exception {
        TestUser viewer = createUser("feed-all-viewer");
        TestUser seller = createUser("feed-all-seller");
        TestUser sharer = createUser("feed-all-sharer");
        List<Long> content = new ArrayList<>();
        List<Long> graph = new ArrayList<>();
        for (int i = 0; i < 5; i++) {
            content.add(oldPost(seller, Map.of()));
            graph.add(oldPost(seller, Map.of()));
        }
        // recommendations that are also about to appear at their normal place, and one that is shared
        content.add(createPost(seller));
        graph.add(createPost(seller));
        mvc.perform(authed(postJson("/api/v1/posts/" + content.getFirst() + "/shares", Map.of()), sharer))
                .andExpect(status().isCreated());
        for (int i = 0; i < 8; i++) {
            createPost(seller);
        }

        for (int size : new int[]{5, 10}) {
            results = "[]";
            graphResults = null;
            forgetRecommendations();
            Walk plain = walk(viewer, size);
            assertThat(plain.flagged()).isEmpty();

            results = hits("search", content.toArray(Long[]::new));
            graphResults = hits("graph", graph.toArray(Long[]::new));
            forgetRecommendations();
            Walk blended = walk(viewer, size);

            assertThat(blended.posts()).doesNotHaveDuplicates().containsExactlyInAnyOrderElementsOf(plain.posts());
            assertThat(blended.shares()).containsExactlyInAnyOrderElementsOf(plain.shares()).isNotEmpty();
            assertThat(blended.flagged().keySet()).contains(content.getFirst(), graph.getFirst());
        }
    }

    @Test
    void feedIsUnchangedWithoutPersonalRecommendations() throws Exception {
        TestUser viewer = createUser("feed-plain-viewer");
        TestUser seller = createUser("feed-plain-seller");
        long old = oldPost(seller, Map.of());
        for (int i = 0; i < 3; i++) {
            createPost(seller);
        }
        JsonNode plain = feedPage(viewer, null, 3);

        // "newest" is no recommendation, and a "graph" request answered in content mode is ignored
        results = hits("newest", old);
        forgetRecommendations();
        assertThat(feedPage(viewer, null, 3)).isEqualTo(plain);
        // the same when the graph model has no history to go on
        graphResults = hits("newest", old);
        forgetRecommendations();
        assertThat(feedPage(viewer, null, 3)).isEqualTo(plain);
        assertThat(new String(Base64.getUrlDecoder().decode(plain.path("nextCursor").asText()),
                StandardCharsets.UTF_8)).matches("\\d+_-?\\d+");
    }

    @Test
    void feedAsksOnlyOnPageOneAndNeverForGuests() throws Exception {
        TestUser viewer = createUser("feed-calls-viewer");
        TestUser seller = createUser("feed-calls-seller");
        long first = oldPost(seller, Map.of());
        long second = oldPost(seller, Map.of());
        for (int i = 0; i < 6; i++) {
            createPost(seller);
        }
        results = hits("specs", first, second);

        mvc.perform(get("/api/v1/feed")).andExpect(status().isOk());
        assertThat(CONTENT.calls.get()).isZero();
        assertThat(GRAPH.calls.get()).isZero();

        JsonNode page = feedPage(viewer, null, 2);
        assertThat(flagged(page)).containsExactly(Map.entry(first, "SPECS"));
        assertThat(CONTENT.calls.get()).isEqualTo(1);
        assertThat(GRAPH.calls.get()).isEqualTo(1);
        // even with nothing cached, later pages take the queue from the cursor
        forgetRecommendations();
        JsonNode next = feedPage(viewer, page.path("nextCursor").asText(), 2);
        assertThat(flagged(next)).containsExactly(Map.entry(second, "SPECS"));
        assertThat(CONTENT.calls.get()).isEqualTo(1);
        assertThat(GRAPH.calls.get()).isEqualTo(1);
        // a guest holding a member's cursor gets the plain feed
        JsonNode guest = body(mvc.perform(get("/api/v1/feed").param("cursor", page.path("nextCursor").asText()))
                .andExpect(status().isOk()).andReturn()).path("data");
        assertThat(flagged(guest)).isEmpty();
    }

    @Test
    void feedDoesNotWaitForAFailingServiceAndLeavesItAloneForAWhile() throws Exception {
        TestUser seller = createUser("feed-down-seller");
        long old = oldPost(seller, Map.of());
        for (int i = 0; i < 3; i++) {
            createPost(seller);
        }
        results = hits("similar", old);
        feedPage(createUser("feed-down-warmup"), null, 3);

        for (boolean slow : new boolean[]{true, false}) {
            forgetRecommendations();
            CONTENT.reset();
            GRAPH.reset();
            CONTENT.delay = slow ? Duration.ofSeconds(2) : Duration.ZERO;
            CONTENT.status = slow ? 200 : 503;
            TestUser first = createUser("feed-down-first");
            TestUser second = createUser("feed-down-second");

            long started = System.nanoTime();
            assertThat(flagged(feedPage(first, null, 3))).isEmpty();
            assertThat(Duration.ofNanos(System.nanoTime() - started)).isLessThan(Duration.ofMillis(1800));
            assertThat(flagged(feedPage(second, null, 3))).isEmpty();
            assertThat(CONTENT.calls.get()).isEqualTo(1);
            assertThat(GRAPH.calls.get()).isZero();

            CONTENT.reset();
            clock.advance(Duration.ofSeconds(31));
            // the access token stays valid for 15 minutes, so the same users can ask again
            assertThat(flagged(feedPage(second, null, 3))).containsKey(old);
        }
    }

    @Test
    void feedKeepsContentRecommendationsWhenTheGraphCallFails() throws Exception {
        TestUser seller = createUser("feed-graph-seller");
        long old = oldPost(seller, Map.of());
        for (int i = 0; i < 3; i++) {
            createPost(seller);
        }
        results = hits("similar", old);
        graphResults = "[]";
        feedPage(createUser("feed-graph-warmup"), null, 3);

        for (boolean slow : new boolean[]{true, false}) {
            forgetRecommendations();
            CONTENT.reset();
            GRAPH.reset();
            GRAPH.delay = slow ? Duration.ofSeconds(2) : Duration.ZERO;
            GRAPH.status = slow ? 200 : 503;

            long started = System.nanoTime();
            assertThat(flagged(feedPage(createUser("feed-graph-first"), null, 3))).containsKey(old);
            assertThat(Duration.ofNanos(System.nanoTime() - started)).isLessThan(Duration.ofMillis(1800));
            assertThat(flagged(feedPage(createUser("feed-graph-second"), null, 3))).containsKey(old);
            assertThat(CONTENT.calls.get()).isEqualTo(2);
            assertThat(GRAPH.calls.get()).isEqualTo(1);
        }
    }

    /** A post from ten days ago: recent enough to recommend, old enough not to be on the first page. */
    private long oldPost(TestUser author, Map<String, Object> overrides) throws Exception {
        long id = createPost(author, overrides);
        age(id, 10);
        return id;
    }

    private void age(long postId, int days) {
        jdbc.update("UPDATE posts SET created_at = ? WHERE id = ?",
                Timestamp.from(clock.instant().truncatedTo(ChronoUnit.MILLIS).minus(Duration.ofDays(days))), postId);
    }

    private void forgetRecommendations() {
        ReflectionTestUtils.invokeMethod(feedRecommendations, "reset");
    }

    private JsonNode feedPage(TestUser viewer, String cursor, int size) throws Exception {
        var request = getAs("/api/v1/feed", viewer).param("size", String.valueOf(size));
        if (cursor != null) {
            request.param("cursor", cursor);
        }
        return body(mvc.perform(request).andExpect(status().isOk()).andReturn()).path("data");
    }

    private Walk walk(TestUser viewer, int size) throws Exception {
        Walk walk = new Walk(new ArrayList<>(), new ArrayList<>(), new HashMap<>());
        String cursor = null;
        for (int page = 0; page < 1000; page++) {
            JsonNode data = feedPage(viewer, cursor, size);
            assertThat(data.path("items").size()).isLessThanOrEqualTo(size);
            for (JsonNode item : data.path("items")) {
                if (item.path("share").isNull()) {
                    walk.posts().add(item.path("id").asLong());
                } else {
                    walk.shares().add(item.at("/share/id").asLong());
                }
            }
            walk.flagged().putAll(flagged(data));
            if (data.path("nextCursor").isNull()) {
                return walk;
            }
            cursor = data.path("nextCursor").asText();
        }
        throw new AssertionError("The feed never ends");
    }

    private static Map<Long, String> flagged(JsonNode page) {
        Map<Long, String> flagged = new HashMap<>();
        page.path("items").forEach(item -> {
            if (!item.path("recommendation").isNull()) {
                flagged.put(item.path("id").asLong(), item.at("/recommendation/basis").asText());
            }
        });
        return flagged;
    }

    private static String hits(String basis, Long... ids) throws IOException {
        return STUB_JSON.writeValueAsString(Stream.of(ids)
                .map(id -> Map.of("postId", id, "basis", basis)).toList());
    }

    private record Walk(List<Long> posts, List<Long> shares, Map<Long, String> flagged) {
    }

    /** How the stub answers one recommendation mode, and how often it was asked by the feed. */
    private static final class Answering {
        private final AtomicInteger calls = new AtomicInteger();
        private volatile Duration delay;
        private volatile int status;

        private Answering() {
            reset();
        }

        private void reset() {
            calls.set(0);
            delay = Duration.ZERO;
            status = 200;
        }
    }

    private long insertPrivateGroup(TestUser owner) {
        Long group = jdbc.queryForObject("""
                INSERT INTO groups (name, privacy, auto_approve, owner_id, status)
                VALUES (?, 'PRIVATE', true, ?, 'ACTIVE') RETURNING id
                """, Long.class, "AI group " + token(), owner.id());
        jdbc.update("INSERT INTO group_members (group_id, user_id, role) VALUES (?, ?, 'OWNER')", group, owner.id());
        return group;
    }

    private String runChat(TestUser viewer) throws Exception {
        var started = mvc.perform(authed(postJson("/api/v1/ai/chat", Map.of("sessionId", "one", "message", "hi"))
                        .accept(MediaType.TEXT_EVENT_STREAM), viewer))
                .andExpect(request().asyncStarted()).andReturn();
        return mvc.perform(asyncDispatch(started)).andExpect(status().isOk()).andReturn()
                .getResponse().getContentAsString(StandardCharsets.UTF_8);
    }

    private static String evidence(long postId, String title) throws IOException {
        return STUB_JSON.writeValueAsString(List.of(Map.of("postId", postId, "field", "title", "value", title)));
    }

    private static String chatFrames(String hits, String evidence, String text) throws IOException {
        return "event: constraints\ndata: []\n\nevent: results\ndata: " + hits
                + "\n\nevent: token\ndata: " + STUB_JSON.writeValueAsString(Map.of("text", text))
                + "\n\nevent: evidence\ndata: " + evidence + "\n\nevent: done\ndata: {\"mode\":\"template\",\"warnings\":[]}\n\n";
    }

    private static long countCalls(String method, String path) {
        return CALLS.stream().filter(call -> call.matches(method, path)).count();
    }

    private static String postPath(long id) {
        return "/v1/posts/" + id;
    }

    private static HttpServer startStub() {
        try {
            HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
            server.createContext("/v1/", AiIntegrationTest::handle);
            // a delayed answer must not hold back the other requests
            server.setExecutor(Executors.newCachedThreadPool());
            server.start();
            return server;
        } catch (IOException ex) {
            throw new IllegalStateException(ex);
        }
    }

    private static void handle(HttpExchange exchange) throws IOException {
        try (exchange) {
            if (!TOKEN.equals(exchange.getRequestHeaders().getFirst("X-AI-Token"))) {
                exchange.sendResponseHeaders(401, -1);
                return;
            }
            String path = exchange.getRequestURI().getPath();
            CALLS.add(new Call(exchange.getRequestMethod(), path, STUB_JSON.readTree(exchange.getRequestBody())));
            switch (path) {
                case "/v1/search" -> respond(exchange, MediaType.APPLICATION_JSON_VALUE,
                        "{\"constraints\":[],\"results\":" + results + "}");
                case "/v1/recommendations" -> recommend(exchange);
                case "/v1/price-estimate" -> respond(exchange, MediaType.APPLICATION_JSON_VALUE,
                        "{\"available\":true,\"price\":12500000}");
                case "/v1/chat" -> {
                    String response = chatResponse;
                    if (response == null) {
                        exchange.sendResponseHeaders(503, -1);
                    } else {
                        respond(exchange, MediaType.TEXT_EVENT_STREAM_VALUE, response);
                    }
                }
                default -> exchange.sendResponseHeaders(204, -1);
            }
        }
    }

    private static void recommend(HttpExchange exchange) throws IOException {
        boolean graph = exchange.getRequestURI().getQuery().contains("mode=graph");
        Answering answering = graph ? GRAPH : CONTENT;
        answering.calls.incrementAndGet();
        Duration delay = answering.delay;
        int status = answering.status;
        try {
            Thread.sleep(delay);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
        }
        if (status != 200) {
            exchange.sendResponseHeaders(status, -1);
            return;
        }
        String ownResults = graph ? graphResults : null;
        respond(exchange, MediaType.APPLICATION_JSON_VALUE, ownResults == null
                ? "{\"mode\":\"content\",\"results\":" + results + "}"
                : "{\"mode\":\"graph\",\"results\":" + ownResults + "}");
    }

    private static void respond(HttpExchange exchange, String contentType, String body) throws IOException {
        exchange.getResponseHeaders().set("Content-Type", contentType);
        exchange.sendResponseHeaders(200, 0);
        exchange.getResponseBody().write(body.getBytes(StandardCharsets.UTF_8));
    }

    private record Call(String method, String path, JsonNode body) {
        boolean matches(String expectedMethod, String expectedPath) {
            return method.equals(expectedMethod) && path.equals(expectedPath);
        }
    }
}
