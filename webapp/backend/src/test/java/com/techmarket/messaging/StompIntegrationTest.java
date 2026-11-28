package com.techmarket.messaging;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.common.ratelimit.RateLimitService;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.messaging.converter.MappingJackson2MessageConverter;
import org.springframework.messaging.simp.stomp.StompFrameHandler;
import org.springframework.messaging.simp.stomp.StompHeaders;
import org.springframework.messaging.simp.stomp.StompSession;
import org.springframework.messaging.simp.stomp.StompSessionHandlerAdapter;
import org.springframework.test.context.TestPropertySource;
import org.springframework.web.socket.WebSocketHttpHeaders;
import org.springframework.web.socket.client.standard.StandardWebSocketClient;
import org.springframework.web.socket.messaging.WebSocketStompClient;

import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** WS-01 với server thật (cổng ngẫu nhiên) và rate limit bật. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@TestPropertySource(properties = "app.rate-limit.enabled=true")
class StompIntegrationTest extends IntegrationTest {

    @LocalServerPort
    private int port;
    @Autowired
    private RateLimitService rateLimitService;

    private final List<StompSession> sessions = new ArrayList<>();

    /** Các queue một client đã đăng ký. */
    private record Client(StompSession session, BlockingQueue<JsonNode> messages, BlockingQueue<JsonNode> errors,
                          BlockingQueue<JsonNode> receipts, BlockingQueue<JsonNode> unread) {
    }

    @BeforeEach
    void resetLimits() {
        rateLimitService.reset();
    }

    @AfterEach
    void disconnect() {
        sessions.forEach(s -> {
            if (s.isConnected()) {
                s.disconnect();
            }
        });
    }

    private StompSession connect(String bearer) throws Exception {
        WebSocketStompClient client = new WebSocketStompClient(new StandardWebSocketClient());
        MappingJackson2MessageConverter conv = new MappingJackson2MessageConverter();
        conv.setObjectMapper(mapper);
        client.setMessageConverter(conv);
        StompHeaders headers = new StompHeaders();
        headers.add("Authorization", bearer);
        StompSession s = client.connectAsync("ws://localhost:" + port + "/ws", new WebSocketHttpHeaders(), headers,
                new StompSessionHandlerAdapter() {
                }).get(5, TimeUnit.SECONDS);
        sessions.add(s);
        return s;
    }

    private Client client(TestUser u) throws Exception {
        StompSession s = connect(u.bearer());
        Client c = new Client(s, subscribe(s, "/user/queue/messages"), subscribe(s, "/user/queue/errors"),
                subscribe(s, "/user/queue/read-receipts"), subscribe(s, "/user/queue/unread-count"));
        Thread.sleep(300); // chờ SUBSCRIBE được broker ghi nhận
        return c;
    }

    private BlockingQueue<JsonNode> subscribe(StompSession s, String dest) {
        BlockingQueue<JsonNode> q = new LinkedBlockingQueue<>();
        s.subscribe(dest, new StompFrameHandler() {
            @Override
            public Type getPayloadType(StompHeaders headers) {
                return JsonNode.class;
            }

            @Override
            public void handleFrame(StompHeaders headers, Object payload) {
                q.add((JsonNode) payload);
            }
        });
        return q;
    }

    private long open(TestUser me, TestUser other) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", other.id())), me))
                .andReturn()).at("/data/id").asLong();
    }

    private static JsonNode poll(BlockingQueue<JsonNode> q) throws InterruptedException {
        JsonNode n = q.poll(5, TimeUnit.SECONDS);
        assertThat(n).as("không nhận được frame").isNotNull();
        return n;
    }

    @Test
    void WS01_sendAndRead_deliveredToBoth() throws Exception {
        TestUser a = createUser("ws-a");
        TestUser b = createUser("ws-b");
        long conv = open(a, b);
        Client ca = client(a);
        Client cb = client(b);

        String cid = UUID.randomUUID().toString();
        ca.session().send("/app/chat.send", Map.of("conversationId", conv, "type", "TEXT", "content", "Xin chào",
                "clientMsgId", cid));
        JsonNode toA = poll(ca.messages());
        JsonNode toB = poll(cb.messages());
        assertThat(toA.get("content").asText()).isEqualTo("Xin chào");
        assertThat(toA.get("clientMsgId").asText()).isEqualTo(cid);
        assertThat(toB.get("id").asLong()).isEqualTo(toA.get("id").asLong());
        assertThat(poll(cb.unread()).get("totalUnread").asLong()).isEqualTo(1);

        cb.session().send("/app/chat.read", Map.of("conversationId", conv, "lastMessageId", toB.get("id").asLong()));
        JsonNode receipt = poll(ca.receipts());
        assertThat(receipt.get("lastMessageId").asLong()).isEqualTo(toB.get("id").asLong());
        assertThat(receipt.get("readAt").asText()).endsWith("+07:00");
        assertThat(poll(cb.unread()).get("totalUnread").asLong()).isZero();

        // MSG-04 qua REST cũng đẩy realtime
        mvc.perform(authed(postJson("/api/v1/conversations/" + conv + "/messages",
                Map.of("type", "TEXT", "content", "qua REST")), b));
        assertThat(poll(ca.messages()).get("content").asText()).isEqualTo("qua REST");
    }

    @Test
    void WS01_errors_blockedAndNotParticipant_sentToErrorQueueWithClientMsgId() throws Exception {
        TestUser a = createUser("we-a");
        TestUser b = createUser("we-b");
        TestUser x = createUser("we-x");
        long conv = open(a, b);
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/block"), b));
        Client ca = client(a);
        ca.session().send("/app/chat.send", Map.of("conversationId", conv, "type", "TEXT", "content", "hi",
                "clientMsgId", "00000000-0000-0000-0000-0000000000c1"));
        JsonNode err = poll(ca.errors());
        assertThat(err.get("code").asText()).isEqualTo("BLOCKED_RELATIONSHIP");
        assertThat(err.get("clientMsgId").asText()).isEqualTo("00000000-0000-0000-0000-0000000000c1");

        Client cx = client(x);
        cx.session().send("/app/chat.send", Map.of("conversationId", conv, "type", "TEXT", "content", "hi"));
        assertThat(poll(cx.errors()).get("code").asText()).isEqualTo("NOT_PARTICIPANT");
        cx.session().send("/app/chat.send", Map.of("conversationId", conv, "type", "BAD"));
        assertThat(poll(cx.errors()).get("code").asText()).isIn("NOT_PARTICIPANT", "VALIDATION_ERROR");
    }

    @Test
    void WS01_rateLimit_messageSend_60PerMinute() throws Exception {
        TestUser a = createUser("wr-a");
        TestUser b = createUser("wr-b");
        long conv = open(a, b);
        Client ca = client(a);
        for (int i = 0; i < 60; i++) {
            ca.session().send("/app/chat.send", Map.of("conversationId", conv, "type", "TEXT", "content", "m" + i));
        }
        ca.session().send("/app/chat.send", Map.of("conversationId", conv, "type", "TEXT", "content", "over",
                "clientMsgId", "00000000-0000-0000-0000-0000000000f1"));
        JsonNode err = poll(ca.errors());
        assertThat(err.get("code").asText()).isEqualTo("TOO_MANY_REQUESTS");
        assertThat(err.get("clientMsgId").asText()).isEqualTo("00000000-0000-0000-0000-0000000000f1");
        assertThat(err.get("retryAfter").asLong()).isPositive();
    }

    @Test
    void typingIndicator_deliveredToOtherParticipantOnly() throws Exception {
        TestUser a = createUser("ty-a");
        TestUser b = createUser("ty-b");
        long conv = open(a, b);
        StompSession sa = connect(a.bearer());
        StompSession sb = connect(b.bearer());
        BlockingQueue<JsonNode> typingA = subscribe(sa, "/user/queue/typing");
        BlockingQueue<JsonNode> typingB = subscribe(sb, "/user/queue/typing");
        Thread.sleep(300);

        sa.send("/app/chat.typing", Map.of("conversationId", conv, "typing", true));
        JsonNode t = poll(typingB);
        assertThat(t.get("conversationId").asLong()).isEqualTo(conv);
        assertThat(t.get("userId").asLong()).isEqualTo(a.id());
        assertThat(t.get("typing").asBoolean()).isTrue();
        sa.send("/app/chat.typing", Map.of("conversationId", conv, "typing", false));
        assertThat(poll(typingB).get("typing").asBoolean()).isFalse();
        assertThat(typingA.poll(300, TimeUnit.MILLISECONDS)).isNull(); // không tự gửi cho chính mình
    }

    @Test
    void presence_onlineWhileConnected_lastSeenAfterLeaving_pushedToFollowers() throws Exception {
        TestUser a = createUser("pr-a");
        TestUser b = createUser("pr-b");
        follow(b, a);
        StompSession sb = connect(b.bearer());
        BlockingQueue<JsonNode> presenceB = subscribe(sb, "/user/queue/presence");
        Thread.sleep(300);

        mvc.perform(getAs("/api/v1/users/presence?ids=" + a.id(), b))
                .andExpect(jsonPath("$.data[0].online").value(false));

        StompSession sa = connect(a.bearer());
        JsonNode on = poll(presenceB);
        assertThat(on.get("userId").asLong()).isEqualTo(a.id());
        assertThat(on.get("online").asBoolean()).isTrue();
        mvc.perform(getAs("/api/v1/users/presence?ids=" + a.id() + "," + b.id(), b))
                .andExpect(jsonPath("$.data[0].online").value(true))
                .andExpect(jsonPath("$.data[1].online").value(true));

        sa.disconnect();
        JsonNode off = poll(presenceB);
        assertThat(off.get("online").asBoolean()).isFalse();
        assertThat(off.get("lastSeenAt").asText()).endsWith("+07:00");
        mvc.perform(getAs("/api/v1/users/presence?ids=" + a.id(), b))
                .andExpect(jsonPath("$.data[0].online").value(false))
                .andExpect(jsonPath("$.data[0].lastSeenAt").isString());

        // khách không xem được; người có quan hệ chặn luôn thấy offline
        mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                .get("/api/v1/users/presence?ids=" + a.id())).andExpect(status().isUnauthorized());
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/block"), a));
        connect(a.bearer());
        Thread.sleep(300);
        mvc.perform(getAs("/api/v1/users/presence?ids=" + a.id(), b))
                .andExpect(jsonPath("$.data[0].online").value(false))
                .andExpect(jsonPath("$.data[0].lastSeenAt").doesNotExist());
    }

    @Test
    void WS01_connect_withBadToken_rejected() {
        assertThatThrownBy(() -> {
            StompSession s = connect("Bearer abc");
            Thread.sleep(500);
            if (s.isConnected()) {
                throw new AssertionError("vẫn kết nối được");
            }
        }).isNotInstanceOf(AssertionError.class);
    }
}
