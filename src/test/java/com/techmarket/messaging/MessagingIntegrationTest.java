package com.techmarket.messaging;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class MessagingIntegrationTest extends IntegrationTest {

    @org.springframework.beans.factory.annotation.Autowired
    private com.techmarket.messaging.service.MessagingService messagingService;

    private long open(TestUser me, TestUser other) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", other.id())), me))
                .andExpect(status().isOk()).andReturn()).at("/data/id").asLong();
    }

    private JsonNode send(TestUser me, long conv, Map<String, Object> body, int expected) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/conversations/" + conv + "/messages", body), me))
                .andExpect(status().is(expected)).andReturn());
    }

    private JsonNode text(TestUser me, long conv, String content) throws Exception {
        return send(me, conv, Map.of("type", "TEXT", "content", content), 201).get("data");
    }

    @Test
    void MSG01_open_errorsAndUniquePair() throws Exception {
        TestUser a = createUser("m-a");
        TestUser b = createUser("m-b");
        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", a.id())), a))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("CANNOT_CHAT_SELF"));
        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", 999999)), a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("USER_NOT_FOUND"));
        long c1 = open(a, b);
        assertThat(open(b, a)).isEqualTo(c1);
        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", b.id())), a))
                .andExpect(jsonPath("$.data.otherUser.id").value(b.id()));

        // postId → tạo POST_LINK một lần (Q19)
        long postId = createPost(b);
        Map<String, Object> req = Map.of("userId", b.id(), "postId", postId);
        mvc.perform(authed(postJson("/api/v1/conversations", req), a)).andExpect(status().isOk());
        mvc.perform(authed(postJson("/api/v1/conversations", req), a)).andExpect(status().isOk());
        mvc.perform(getAs("/api/v1/conversations/" + c1 + "/messages", a))
                .andExpect(jsonPath("$.data.items.length()").value(1))
                .andExpect(jsonPath("$.data.items[0].type").value("POST_LINK"))
                .andExpect(jsonPath("$.data.items[0].post.id").value(postId));
        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", b.id(), "postId", 999999)), a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("POST_NOT_FOUND"));

        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/block"), b));
        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", b.id())), a))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("BLOCKED_RELATIONSHIP"));
    }

    @Test
    void MSG04_send_validationIdempotencyAndParticipants() throws Exception {
        TestUser a = createUser("s-a");
        TestUser b = createUser("s-b");
        TestUser x = createUser("s-x");
        long conv = open(a, b);
        assertThat(send(a, conv, Map.of("type", "TEXT"), 400).at("/error/code").asText()).isEqualTo("VALIDATION_ERROR");
        assertThat(send(a, conv, Map.of("type", "IMAGE"), 400).at("/error/code").asText()).isEqualTo("VALIDATION_ERROR");
        assertThat(send(a, conv, Map.of("type", "VIDEO", "content", "x"), 400).at("/error/code").asText())
                .isEqualTo("VALIDATION_ERROR");
        assertThat(send(a, conv, Map.of("type", "TEXT", "content", "x".repeat(2001)), 400).at("/error/code").asText())
                .isEqualTo("VALIDATION_ERROR");
        assertThat(send(a, conv, Map.of("type", "IMAGE", "imageUrl", "https://evil/x.jpg"), 400)
                .at("/error/code").asText()).isEqualTo("INVALID_IMAGE_URL");

        String img = upload(a, "MESSAGE");
        JsonNode imgMsg = send(a, conv, Map.of("type", "IMAGE", "imageUrl", img), 201).get("data");
        assertThat(imgMsg.get("imageUrl").asText()).isEqualTo(img);

        UUID cid = UUID.randomUUID();
        Map<String, Object> body = Map.of("type", "TEXT", "content", "Còn hàng?", "clientMsgId", cid.toString());
        long first = send(a, conv, body, 201).at("/data/id").asLong();
        long second = send(a, conv, body, 201).at("/data/id").asLong();
        assertThat(second).isEqualTo(first);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM messages WHERE client_msg_id = ?", Integer.class, cid))
                .isEqualTo(1);

        assertThat(send(x, conv, Map.of("type", "TEXT", "content", "hi"), 403).at("/error/code").asText())
                .isEqualTo("NOT_PARTICIPANT");
        assertThat(send(a, 999999, Map.of("type", "TEXT", "content", "hi"), 404).at("/error/code").asText())
                .isEqualTo("CONVERSATION_NOT_FOUND");
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages", x))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_PARTICIPANT"));

        // chặn: không gửi được nhưng vẫn đọc lịch sử (Q18)
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/block"), b));
        assertThat(send(a, conv, Map.of("type", "TEXT", "content", "hi"), 403).at("/error/code").asText())
                .isEqualTo("BLOCKED_RELATIONSHIP");
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages", a)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.items.length()").value(2));

        // người kia bị khóa → FORBIDDEN
        mvc.perform(deleteAs("/api/v1/users/" + a.id() + "/block", b));
        lockUser(b.id());
        assertThat(send(a, conv, Map.of("type", "TEXT", "content", "hi"), 403).at("/error/code").asText())
                .isEqualTo("FORBIDDEN");
        unlockUser(b.id());
    }

    @Test
    void selfDestructMessage_hiddenAfterExpiry_contentPurged_notReportable() throws Exception {
        TestUser a = createUser("sd-a");
        TestUser b = createUser("sd-b");
        long conv = open(a, b);
        assertThat(send(a, conv, Map.of("type", "TEXT", "content", "x", "ttlSeconds", 2), 400).at("/error/code").asText())
                .isEqualTo("VALIDATION_ERROR");
        JsonNode m = send(a, conv, Map.of("type", "TEXT", "content", "Mật khẩu wifi: 123", "ttlSeconds", 30), 201)
                .get("data");
        long id = m.get("id").asLong();
        assertThat(m.get("expiresAt").isTextual()).isTrue();
        assertThat(m.get("isExpired").asBoolean()).isFalse();
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages", b))
                .andExpect(jsonPath("$.data.items[0].content").value("Mật khẩu wifi: 123"));

        clock.advance(java.time.Duration.ofSeconds(31));
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages", b))
                .andExpect(jsonPath("$.data.items[0].isExpired").value(true))
                .andExpect(jsonPath("$.data.items[0].content").doesNotExist());
        mvc.perform(getAs("/api/v1/conversations", b))
                .andExpect(jsonPath("$.data.items[0].lastMessage.isExpired").value(true))
                .andExpect(jsonPath("$.data.items[0].lastMessage.content").doesNotExist());
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "MESSAGE", "targetId", id,
                "reason", "HARASSMENT")), b)).andExpect(status().isNotFound());

        // job xóa hẳn nội dung khỏi DB
        assertThat(messagingService.purgeExpiredContent()).isGreaterThanOrEqualTo(1);
        assertThat(jdbc.queryForObject("SELECT content FROM messages WHERE id = ?", String.class, id)).isNull();
        // tin thường không bị ảnh hưởng
        JsonNode normal = text(a, conv, "Tin thường");
        assertThat(normal.get("expiresAt").isNull()).isTrue();
        messagingService.purgeExpiredContent();
        assertThat(jdbc.queryForObject("SELECT content FROM messages WHERE id = ?", String.class,
                normal.get("id").asLong())).isEqualTo("Tin thường");
    }

    @Test
    void MSG02_03_05_06_listPaginationReadAndUnread() throws Exception {
        TestUser a = createUser("l-a");
        TestUser b = createUser("l-b");
        long conv = open(a, b);
        long last = 0;
        for (int i = 1; i <= 5; i++) {
            last = text(a, conv, "tin " + i).get("id").asLong();
        }
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages?size=2", b))
                .andExpect(jsonPath("$.data.items[0].content").value("tin 5"))
                .andExpect(jsonPath("$.data.items[1].content").value("tin 4"))
                .andExpect(jsonPath("$.data.hasMore").value(true));
        long fourth = last - 1;
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages?size=10&beforeId=" + fourth, b))
                .andExpect(jsonPath("$.data.items.length()").value(3))
                .andExpect(jsonPath("$.data.hasMore").value(false));

        mvc.perform(getAs("/api/v1/conversations", b))
                .andExpect(jsonPath("$.data.items[0].id").value(conv))
                .andExpect(jsonPath("$.data.items[0].otherUser.id").value(a.id()))
                .andExpect(jsonPath("$.data.items[0].lastMessage.content").value("tin 5"))
                .andExpect(jsonPath("$.data.items[0].unreadCount").value(5));
        mvc.perform(getAs("/api/v1/conversations/unread-count", b))
                .andExpect(jsonPath("$.data.totalUnread").value(5))
                .andExpect(jsonPath("$.data.conversationsWithUnread").value(1));
        mvc.perform(getAs("/api/v1/conversations/unread-count", a))
                .andExpect(jsonPath("$.data.totalUnread").value(0));

        mvc.perform(authed(patchJson("/api/v1/conversations/" + conv + "/read", Map.of("lastMessageId", fourth)), b))
                .andExpect(status().isNoContent());
        mvc.perform(getAs("/api/v1/conversations/unread-count", b))
                .andExpect(jsonPath("$.data.totalUnread").value(1));
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages?size=1", a))
                .andExpect(jsonPath("$.data.items[0].readAt").doesNotExist());
        Map<String, Object> read = new HashMap<>(Map.of("lastMessageId", last));
        mvc.perform(authed(patchJson("/api/v1/conversations/" + conv + "/read", read), b));
        mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages?size=1", a))
                .andExpect(jsonPath("$.data.items[0].readAt").isString());
        mvc.perform(getAs("/api/v1/conversations/unread-count", b))
                .andExpect(jsonPath("$.data.totalUnread").value(0));
    }
}
