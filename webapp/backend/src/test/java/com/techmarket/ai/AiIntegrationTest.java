package com.techmarket.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.asyncDispatch;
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
    void chatReturnsUnavailableBeforeSendingSseWhenUpstreamRejectsTheRequest() throws Exception {
        chatResponse = null;
        TestUser viewer = createUser("ai-unavailable");
        mvc.perform(authed(postJson("/api/v1/ai/chat", Map.of("sessionId", "one", "message", "hi"))
                        .accept(MediaType.TEXT_EVENT_STREAM), viewer))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.error.code").value("AI_UNAVAILABLE"));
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
                case "/v1/search", "/v1/recommendations" -> respond(exchange, MediaType.APPLICATION_JSON_VALUE,
                        "{\"constraints\":[],\"results\":" + results + "}");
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
