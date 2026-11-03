package com.techmarket.notification;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.notification.event.NotificationType;
import com.techmarket.notification.service.NotificationOutboxProcessor;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Duration;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class NotificationIntegrationTest extends IntegrationTest {

    @Autowired
    private ApplicationEventPublisher events;
    @Autowired
    private TransactionTemplate tx;
    @Autowired
    private NotificationOutboxProcessor outboxProcessor;

    /** Thông báo tạo bất đồng bộ sau commit → chờ tối đa 5 giây. */
    private int awaitCount(TestUser u, String type, int expected) throws InterruptedException {
        int n = 0;
        for (int i = 0; i < 100; i++) {
            n = count(u, type);
            if (n >= expected) {
                return n;
            }
            Thread.sleep(50);
        }
        return n;
    }

    private int count(TestUser u, String type) {
        return jdbc.queryForObject("SELECT count(*) FROM notifications WHERE recipient_id = ? AND type = ?",
                Integer.class, u.id(), type);
    }

    /** Chờ hết các tác vụ bất đồng bộ đang chạy (dùng khi kiểm tra "không tạo"). */
    private static void settle() throws InterruptedException {
        Thread.sleep(400);
    }

    @Test
    void comments_followRating_notifications_andNoSelfNotification() throws Exception {
        TestUser owner = createUser("n-o");
        TestUser x = createUser("n-x");
        TestUser y = createUser("n-y");
        long postId = createPost(owner);

        long root = body(mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                Map.of("content", "Còn không bạn?")), x)).andReturn()).at("/data/id").asLong();
        assertThat(awaitCount(owner, "POST_COMMENTED", 1)).isEqualTo(1);
        // y trả lời x → x nhận COMMENT_REPLIED, chủ bài nhận POST_COMMENTED
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                Map.of("content", "Mình cũng hỏi", "parentId", root)), y));
        assertThat(awaitCount(x, "COMMENT_REPLIED", 1)).isEqualTo(1);
        assertThat(awaitCount(owner, "POST_COMMENTED", 2)).isEqualTo(2);
        // chủ bài tự bình luận → không tự nhận
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments", Map.of("content", "Còn")), owner));

        mvc.perform(authed(post("/api/v1/users/" + owner.id() + "/follow"), x));
        assertThat(awaitCount(owner, "NEW_FOLLOWER", 1)).isEqualTo(1);
        // follow → unfollow → follow trong 1 giờ: chống trùng
        mvc.perform(deleteAs("/api/v1/users/" + owner.id() + "/follow", x));
        mvc.perform(authed(post("/api/v1/users/" + owner.id() + "/follow"), x));
        settle();
        assertThat(count(owner, "NEW_FOLLOWER")).isEqualTo(1);
        settle();
        assertThat(count(owner, "POST_COMMENTED")).isEqualTo(2);

        JsonNode list = body(mvc.perform(getAs("/api/v1/notifications", owner)).andReturn()).at("/data/items");
        assertThat(list.get(0).get("type").asText()).isEqualTo("NEW_FOLLOWER");
        assertThat(list.get(0).get("actor").get("id").asLong()).isEqualTo(x.id());
        assertThat(list.get(0).get("data").get("becameFriends").asBoolean()).isFalse();
        JsonNode commented = null;
        for (JsonNode n : list) {
            if ("POST_COMMENTED".equals(n.get("type").asText())) {
                commented = n;
            }
        }
        assertThat(commented).isNotNull();
        assertThat(commented.get("targetType").asText()).isEqualTo("POST");
        assertThat(commented.get("data").get("commentExcerpt").asText()).isEqualTo("Còn không bạn?");
    }

    @Test
    void blockedActor_noNotification_andHiddenFromList() throws Exception {
        TestUser owner = createUser("nb-o");
        TestUser x = createUser("nb-x");
        long postId = createPost(owner);
        mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments", Map.of("content", "hi")), x));
        assertThat(awaitCount(owner, "POST_COMMENTED", 1)).isEqualTo(1);
        mvc.perform(getAs("/api/v1/notifications/unread-count", owner)).andExpect(jsonPath("$.data.count").value(1));

        mvc.perform(authed(post("/api/v1/users/" + x.id() + "/block"), owner));
        // thông báo cũ của actor bị chặn bị lọc khỏi danh sách và số đếm
        mvc.perform(getAs("/api/v1/notifications", owner)).andExpect(jsonPath("$.data.items.length()").value(0));
        mvc.perform(getAs("/api/v1/notifications/unread-count", owner)).andExpect(jsonPath("$.data.count").value(0));
        // sự kiện mới từ actor bị chặn không tạo thông báo
        tx.executeWithoutResult(s -> events.publishEvent(new NotificationEvent(owner.id(),
                NotificationType.NEW_FOLLOWER, x.id(), "USER", x.id(), Map.of())));
        settle();
        assertThat(count(owner, "NEW_FOLLOWER")).isZero();
    }

    @Test
    void groupNotifications() throws Exception {
        TestUser owner = createUser("ng-o");
        TestUser u = createUser("ng-u");
        long g = body(mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Nhóm " + token(),
                "privacy", "PRIVATE")), owner)).andReturn()).at("/data/id").asLong();
        long req = body(mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), u)).andReturn())
                .at("/data/requestId").asLong();
        assertThat(awaitCount(owner, "GROUP_JOIN_REQUESTED", 1)).isEqualTo(1);
        mvc.perform(authed(post("/api/v1/groups/" + g + "/join-requests/" + req + "/approve"), owner));
        assertThat(awaitCount(u, "GROUP_JOIN_APPROVED", 1)).isEqualTo(1);
        mvc.perform(authed(patchJson("/api/v1/groups/" + g + "/members/" + u.id() + "/role", Map.of("role", "ADMIN")),
                owner));
        assertThat(awaitCount(u, "GROUP_ROLE_CHANGED", 1)).isEqualTo(1);
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/transfer-ownership", Map.of("newOwnerId", u.id())),
                owner));
        assertThat(awaitCount(u, "GROUP_OWNERSHIP_TRANSFERRED", 1)).isEqualTo(1);
        long postId = createPost(owner, Map.of("groupId", g));
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/posts/" + postId, u)).andExpect(status().isNoContent());
        assertThat(awaitCount(owner, "GROUP_POST_REMOVED", 1)).isEqualTo(1);
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/members/" + owner.id(), u)).andExpect(status().isNoContent());
        assertThat(awaitCount(owner, "GROUP_MEMBER_REMOVED", 1)).isEqualTo(1);

        TestUser v = createUser("ng-v");
        long req2 = body(mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), v)).andReturn())
                .at("/data/requestId").asLong();
        mvc.perform(authed(post("/api/v1/groups/" + g + "/join-requests/" + req2 + "/reject"), u));
        assertThat(awaitCount(v, "GROUP_JOIN_REJECTED", 1)).isEqualTo(1);
    }

    @Test
    void adminNotifications_withoutActor_andReportHandled() throws Exception {
        TestUser author = createUser("na-a");
        TestUser r = createUser("na-r");
        TestUser admin = loginAdmin();
        long postId = createPost(author);
        long rep = body(mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST",
                "targetId", postId, "reason", "SCAM")), r)).andReturn()).at("/data/id").asLong();
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep + "/resolve", Map.of("action", "HIDE_POST",
                "note", "bí mật")), admin));
        assertThat(awaitCount(author, "POST_REMOVED_BY_ADMIN", 1)).isEqualTo(1);
        assertThat(awaitCount(r, "REPORT_HANDLED", 1)).isEqualTo(1);
        JsonNode n = body(mvc.perform(getAs("/api/v1/notifications", author)).andReturn()).at("/data/items/0");
        assertThat(n.get("actor").isNull()).isTrue();
        assertThat(n.get("data").get("reason").asText()).isEqualTo("SCAM");
        JsonNode handled = body(mvc.perform(getAs("/api/v1/notifications", r)).andReturn()).at("/data/items/0");
        assertThat(handled.get("data").has("handledNote")).isFalse();

        long cid = body(mvc.perform(authed(postJson("/api/v1/posts/" + createPost(r) + "/comments",
                Map.of("content", "spam")), author)).andReturn()).at("/data/id").asLong();
        long rep2 = body(mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "COMMENT",
                "targetId", cid, "reason", "SPAM")), r)).andReturn()).at("/data/id").asLong();
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep2 + "/resolve", Map.of("action", "DELETE_COMMENT")),
                admin));
        assertThat(awaitCount(author, "COMMENT_REMOVED_BY_ADMIN", 1)).isEqualTo(1);

        long g = body(mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Nhóm " + token())), author))
                .andReturn()).at("/data/id").asLong();
        mvc.perform(authed(patchJson("/api/v1/admin/groups/" + g + "/lock", Map.of("locked", true)), admin));
        mvc.perform(authed(patchJson("/api/v1/admin/groups/" + g + "/lock", Map.of("locked", false)), admin));
        assertThat(awaitCount(author, "GROUP_LOCKED", 1)).isEqualTo(1);
        assertThat(awaitCount(author, "GROUP_UNLOCKED", 1)).isEqualTo(1);
    }

    @Test
    void ratingNotification() throws Exception {
        TestUser seller = createUser("nr-s");
        TestUser buyer = createUser("nr-b");
        long conv = body(mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", seller.id())), buyer))
                .andReturn()).at("/data/id").asLong();
        mvc.perform(authed(postJson("/api/v1/conversations/" + conv + "/messages", Map.of("type", "TEXT",
                "content", "hi")), buyer));
        mvc.perform(authed(postJson("/api/v1/conversations/" + conv + "/messages", Map.of("type", "TEXT",
                "content", "chào")), seller));
        mvc.perform(authed(putJson("/api/v1/users/" + seller.id() + "/rating", Map.of("stars", 5)), buyer))
                .andExpect(status().isOk());
        assertThat(awaitCount(seller, "RATING_RECEIVED", 1)).isEqualTo(1);
        // tin nhắn không tạo thông báo
        assertThat(jdbc.queryForObject("SELECT count(*) FROM notifications WHERE recipient_id = ?", Integer.class,
                seller.id())).isEqualTo(1);
    }

    @Test
    void NTF_readAndCursor() throws Exception {
        TestUser owner = createUser("nt-o");
        long postId = createPost(owner);
        for (int i = 0; i < 3; i++) {
            TestUser c = createUser("nt-c" + i);
            mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments", Map.of("content", "c" + i)), c));
        }
        assertThat(awaitCount(owner, "POST_COMMENTED", 3)).isEqualTo(3);
        JsonNode page1 = body(mvc.perform(getAs("/api/v1/notifications?size=2", owner)).andReturn()).get("data");
        assertThat(page1.get("items").size()).isEqualTo(2);
        String cursor = page1.get("nextCursor").asText();
        JsonNode page2 = body(mvc.perform(getAs("/api/v1/notifications?size=2&cursor=" + cursor, owner)).andReturn())
                .get("data");
        assertThat(page2.get("items").size()).isEqualTo(1);
        assertThat(page2.get("nextCursor").isNull()).isTrue();

        long id = page1.at("/items/0/id").asLong();
        TestUser other = createUser("nt-x");
        mvc.perform(authed(patchJson("/api/v1/notifications/" + id + "/read", Map.of()), other))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("NOTIFICATION_NOT_FOUND"));
        mvc.perform(authed(patchJson("/api/v1/notifications/" + id + "/read", Map.of()), owner))
                .andExpect(status().isNoContent());
        mvc.perform(authed(patchJson("/api/v1/notifications/" + id + "/read", Map.of()), owner))
                .andExpect(status().isNoContent());
        mvc.perform(getAs("/api/v1/notifications/unread-count", owner)).andExpect(jsonPath("$.data.count").value(2));
        mvc.perform(getAs("/api/v1/notifications?unreadOnly=true", owner))
                .andExpect(jsonPath("$.data.items.length()").value(2));
        mvc.perform(authed(patchJson("/api/v1/notifications/read-all", Map.of()), owner))
                .andExpect(status().isNoContent());
        mvc.perform(getAs("/api/v1/notifications/unread-count", owner)).andExpect(jsonPath("$.data.count").value(0));
        mvc.perform(getAs("/api/v1/notifications", owner)).andExpect(jsonPath("$.data.items[0].isRead").value(true));
    }

    @Test
    void notificationFailure_doesNotBreakOriginalOperation() throws Exception {
        TestUser a = createUser("nf-a");
        TestUser b = createUser("nf-b");
        // target_type không hợp lệ → INSERT thông báo vi phạm CHECK; nghiệp vụ gốc vẫn commit
        tx.executeWithoutResult(s -> {
            jdbc.update("UPDATE users SET bio = 'đã commit' WHERE id = ?", a.id());
            events.publishEvent(new NotificationEvent(b.id(), NotificationType.NEW_FOLLOWER, a.id(), "INVALID",
                    a.id(), Map.of()));
        });
        settle();
        assertThat(jdbc.queryForObject("SELECT bio FROM users WHERE id = ?", String.class, a.id()))
                .isEqualTo("đã commit");
        assertThat(count(b, "NEW_FOLLOWER")).isZero();

        // và lần sau vẫn tạo bình thường
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/follow"), a)).andExpect(status().isOk());
        assertThat(awaitCount(b, "NEW_FOLLOWER", 1)).isEqualTo(1);
    }

    private Map<String, Object> outboxRow(TestUser recipient) {
        return jdbc.queryForMap("""
                SELECT attempts, last_error, processed_at, id FROM notification_outbox
                WHERE (payload->>'recipientId')::bigint = ? ORDER BY id DESC LIMIT 1""", recipient.id());
    }

    @Test
    void outbox_markedProcessed_afterDelivery() throws Exception {
        TestUser a = createUser("ob-a");
        TestUser b = createUser("ob-b");
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/follow"), a)).andExpect(status().isOk());
        assertThat(awaitCount(b, "NEW_FOLLOWER", 1)).isEqualTo(1);
        Map<String, Object> row = outboxRow(b);
        assertThat(row.get("processed_at")).isNotNull();
        assertThat(row.get("attempts")).isEqualTo(0);
    }

    @Test
    void outbox_rolledBackBusinessTransaction_leavesNoEvent() throws Exception {
        TestUser a = createUser("ob-rb-a");
        TestUser b = createUser("ob-rb-b");
        tx.executeWithoutResult(s -> {
            events.publishEvent(new NotificationEvent(b.id(), NotificationType.NEW_FOLLOWER, a.id(), "USER", a.id(),
                    Map.of()));
            s.setRollbackOnly();
        });
        settle();
        assertThat(jdbc.queryForObject("""
                SELECT count(*) FROM notification_outbox WHERE (payload->>'recipientId')::bigint = ?""",
                Integer.class, b.id())).isZero();
        assertThat(count(b, "NEW_FOLLOWER")).isZero();
    }

    @Test
    void outbox_failedDelivery_isRecorded_andRetriedByPoller() throws Exception {
        TestUser a = createUser("ob-f-a");
        TestUser b = createUser("ob-f-b");
        tx.executeWithoutResult(s -> events.publishEvent(new NotificationEvent(b.id(), NotificationType.NEW_FOLLOWER,
                a.id(), "INVALID", a.id(), Map.of())));
        settle();
        Map<String, Object> failed = outboxRow(b);
        assertThat(failed.get("processed_at")).isNull();
        assertThat(failed.get("attempts")).isEqualTo(1);
        assertThat((String) failed.get("last_error")).contains("notifications_target_type_check");

        // chưa đến hạn thử lại → poller bỏ qua
        long id = ((Number) failed.get("id")).longValue();
        jdbc.update("UPDATE notification_outbox SET payload = jsonb_set(payload, '{targetType}', '\"USER\"') WHERE id = ?",
                id);
        outboxProcessor.processDue(100);
        assertThat(count(b, "NEW_FOLLOWER")).isZero();

        // sau backoff (30 giây) → poller xử lý thành công
        clock.advance(Duration.ofSeconds(31));
        outboxProcessor.processDue(100);
        assertThat(count(b, "NEW_FOLLOWER")).isEqualTo(1);
        assertThat(outboxRow(b).get("processed_at")).isNotNull();
    }
}
