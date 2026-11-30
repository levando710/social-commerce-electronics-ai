package com.techmarket.admin;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AdminIntegrationTest extends IntegrationTest {

    private long report(TestUser u, String type, long targetId, String reason) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", type, "targetId", targetId,
                "reason", reason)), u)).andExpect(status().isCreated()).andReturn()).at("/data/id").asLong();
    }

    private int audits(String action, long targetId) {
        return jdbc.queryForObject("SELECT count(*) FROM admin_audit_logs WHERE action = ? AND target_id = ?",
                Integer.class, action, targetId);
    }

    // ===== RPT-01, RPT-02 =====

    @Test
    void RPT01_create_errorsAndMine() throws Exception {
        TestUser a = createUser("rp-a");
        TestUser b = createUser("rp-b");
        TestUser admin = loginAdmin();
        long postId = createPost(b);
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", postId,
                        "reason", "SCAM")), admin))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("FORBIDDEN"));
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", postId,
                        "reason", "SCAM")), b))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("CANNOT_REPORT_SELF"));
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", 999999,
                        "reason", "SCAM")), a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("TARGET_NOT_FOUND"));
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", postId,
                        "reason", "KHAC")), a))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        String i1 = upload(a, "REPORT");
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", postId,
                        "reason", "SCAM", "imageUrls", List.of(i1, i1, i1))), a))
                .andExpect(jsonPath("$.error.code").value("TOO_MANY_IMAGES"));
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", postId,
                        "reason", "SCAM", "description", "Lừa cọc", "imageUrls", List.of(i1))), a))
                .andExpect(status().isCreated()).andExpect(jsonPath("$.data.status").value("PENDING"));
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "POST", "targetId", postId,
                        "reason", "SPAM")), a))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("REPORT_ALREADY_PENDING"));
        mvc.perform(getAs("/api/v1/reports/me", a))
                .andExpect(jsonPath("$.data.items[0].imageUrls[0]").value(i1))
                .andExpect(jsonPath("$.data.items[0].handledNote").doesNotExist());
    }

    // ===== ADM-04..06 =====

    @Test
    void ADM06_hidePost_closesDuplicateReports_withOneAudit() throws Exception {
        TestUser author = createUser("hp-a");
        TestUser r1 = createUser("hp-r1");
        TestUser r2 = createUser("hp-r2");
        TestUser admin = loginAdmin();
        long postId = createPost(author);
        long rep1 = report(r1, "POST", postId, "SCAM");
        long rep2 = report(r2, "POST", postId, "FAKE_INFO");

        mvc.perform(getAs("/api/v1/admin/reports?targetType=POST", admin)).andExpect(status().isOk());
        mvc.perform(getAs("/api/v1/admin/reports/" + rep1, admin))
                .andExpect(jsonPath("$.data.target.title").isString())
                .andExpect(jsonPath("$.data.target.deleted").value(false))
                .andExpect(jsonPath("$.data.otherReportsOnTarget").value(1));
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep1 + "/resolve", Map.of("action", "DELETE_COMMENT")),
                        admin))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("ACTION_NOT_VALID_FOR_TARGET"));
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep1 + "/resolve",
                        Map.of("action", "HIDE_POST", "note", "ghi chú nội bộ")), admin))
                .andExpect(jsonPath("$.data.status").value("RESOLVED"))
                .andExpect(jsonPath("$.data.actionTaken").value("HIDE_POST"));
        assertThat(jdbc.queryForObject("SELECT status FROM posts WHERE id = ?", String.class, postId))
                .isEqualTo("REMOVED");
        assertThat(jdbc.queryForObject("SELECT status FROM reports WHERE id = ?", String.class, rep2))
                .isEqualTo("RESOLVED");
        assertThat(audits("REPORT_RESOLVED", rep1)).isEqualTo(1);
        assertThat(audits("POST_HIDDEN", postId)).isEqualTo(1);
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep2 + "/reject", Map.of()), admin))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("REPORT_ALREADY_HANDLED"));
        mvc.perform(getAs("/api/v1/reports/me", r2)).andExpect(jsonPath("$.data.items[0].status").value("RESOLVED"));
        mvc.perform(getAs("/api/v1/posts/" + postId, r1)).andExpect(status().isNotFound());
    }

    @Test
    void ADM06_lockUser_revokesTokensHidesPosts_andCannotLockAdminRollsBack() throws Exception {
        TestUser bad = createUser("lu-b");
        TestUser r = createUser("lu-r");
        TestUser admin = loginAdmin();
        long postId = createPost(bad);
        long rep = report(r, "USER", bad.id(), "HARASSMENT");
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep + "/resolve", Map.of("action", "LOCK_USER",
                        "note", "Quấy rối")), admin))
                .andExpect(jsonPath("$.data.actionTaken").value("LOCK_USER"));
        mvc.perform(getAs("/api/v1/auth/me", bad))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("ACCOUNT_LOCKED"));
        mvc.perform(postJson("/api/v1/auth/refresh", Map.of("refreshToken", bad.refreshToken())))
                .andExpect(status().isUnauthorized());
        mvc.perform(get("/api/v1/posts/" + postId)).andExpect(status().isNotFound());
        assertThat(jdbc.queryForObject("SELECT source FROM user_lock_history WHERE user_id = ? AND report_id = ?",
                String.class, bad.id(), rep)).isEqualTo("REPORT");
        assertThat(audits("USER_LOCKED", bad.id())).isEqualTo(1);

        // báo cáo Admin → LOCK_USER bị từ chối, rollback toàn bộ (không có audit)
        long repAdmin = report(r, "USER", admin.id(), "SPAM");
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + repAdmin + "/resolve",
                        Map.of("action", "LOCK_USER")), admin))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("CANNOT_LOCK_ADMIN"));
        assertThat(jdbc.queryForObject("SELECT status FROM reports WHERE id = ?", String.class, repAdmin))
                .isEqualTo("PENDING");
        assertThat(audits("REPORT_RESOLVED", repAdmin)).isZero();
    }

    @Test
    void ADM05_06_messageReport_contextAndDelete() throws Exception {
        TestUser a = createUser("mr-a");
        TestUser b = createUser("mr-b");
        TestUser admin = loginAdmin();
        long conv = body(mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", b.id())), a))
                .andReturn()).at("/data/id").asLong();
        long target = 0;
        for (int i = 1; i <= 15; i++) {
            TestUser sender = i % 2 == 0 ? b : a;
            long id = body(mvc.perform(authed(postJson("/api/v1/conversations/" + conv + "/messages",
                    Map.of("type", "TEXT", "content", "tin " + i)), sender)).andReturn()).at("/data/id").asLong();
            if (i == 7) {
                target = id;
            }
        }
        // b chặn a nhưng vẫn báo cáo được tin nhắn (Q39)
        mvc.perform(authed(post("/api/v1/users/" + a.id() + "/block"), b));
        long rep = report(b, "MESSAGE", target, "HARASSMENT");
        JsonNode t = body(mvc.perform(getAs("/api/v1/admin/reports/" + rep, admin)).andReturn()).at("/data/target");
        assertThat(t.get("content").asText()).isEqualTo("tin 7");
        assertThat(t.get("context").size()).isEqualTo(10);
        assertThat(t.get("context").get(0).get("content").asText()).isEqualTo("tin 2");
        assertThat(t.get("context").get(9).get("content").asText()).isEqualTo("tin 12");
        assertThat(audits("REPORTED_MESSAGES_VIEWED", target)).isEqualTo(1);

        // b chưa đọc 8 tin của a (tin lẻ 1..15)
        mvc.perform(getAs("/api/v1/conversations", b)).andExpect(jsonPath("$.data.items[0].unreadCount").value(8));
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep + "/resolve", Map.of("action", "DELETE_MESSAGE")),
                admin)).andExpect(status().isOk());
        // tin đã gỡ không còn tính là chưa đọc — MSG-02 khớp MSG-06
        mvc.perform(getAs("/api/v1/conversations", b)).andExpect(jsonPath("$.data.items[0].unreadCount").value(7));
        mvc.perform(getAs("/api/v1/conversations/unread-count", b))
                .andExpect(jsonPath("$.data.totalUnread").value(7));
        JsonNode items = body(mvc.perform(getAs("/api/v1/conversations/" + conv + "/messages?size=50", a))
                .andReturn()).at("/data/items");
        JsonNode removed = null;
        for (JsonNode n : items) {
            if (n.get("id").asLong() == target) {
                removed = n;
            }
        }
        assertThat(removed).isNotNull();
        assertThat(removed.get("isRemoved").asBoolean()).isTrue();
        assertThat(removed.get("content").isNull()).isTrue();
        assertThat(audits("MESSAGE_REMOVED", target)).isEqualTo(1);
        // tin đã gỡ không báo cáo lại được
        mvc.perform(authed(postJson("/api/v1/reports", Map.of("targetType", "MESSAGE", "targetId", target,
                "reason", "SPAM")), a)).andExpect(status().isNotFound());
    }

    @Test
    void ADM06_commentAndGroup_andManualGroupLock() throws Exception {
        TestUser owner = createUser("cg-o");
        TestUser c = createUser("cg-c");
        TestUser r = createUser("cg-r");
        TestUser admin = loginAdmin();
        long postId = createPost(owner);
        long cid = body(mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/comments",
                Map.of("content", "spam spam")), c)).andReturn()).at("/data/id").asLong();
        long rep = report(r, "COMMENT", cid, "SPAM");
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep + "/resolve", Map.of("action", "DELETE_COMMENT")),
                admin)).andExpect(status().isOk());
        assertThat(jdbc.queryForObject("SELECT comment_count FROM posts WHERE id = ?", Integer.class, postId)).isZero();
        assertThat(audits("COMMENT_DELETED", cid)).isEqualTo(1);

        long g = body(mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Nhóm " + token())), owner))
                .andReturn()).at("/data/id").asLong();
        long repG = report(r, "GROUP", g, "PROHIBITED_ITEM");
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + repG + "/resolve", Map.of("action", "LOCK_GROUP")),
                admin)).andExpect(status().isOk());
        assertThat(jdbc.queryForObject("SELECT status FROM groups WHERE id = ?", String.class, g)).isEqualTo("LOCKED");
        // the lock screen reads the state from the list, where only administrators see locked groups
        String name = jdbc.queryForObject("SELECT name FROM groups WHERE id = ?", String.class, g);
        mvc.perform(get("/api/v1/groups").param("q", name).header("Authorization", "Bearer " + admin.accessToken()))
                .andExpect(jsonPath("$.data.items[?(@.id == " + g + ")].status").value("LOCKED"));
        mvc.perform(authed(patchJson("/api/v1/admin/groups/" + g + "/lock", Map.of("locked", false)), admin))
                .andExpect(jsonPath("$.data.status").value("ACTIVE"));
        assertThat(audits("GROUP_LOCKED", g)).isEqualTo(1);
        assertThat(audits("GROUP_UNLOCKED", g)).isEqualTo(1);
        mvc.perform(authed(patchJson("/api/v1/admin/groups/999999/lock", Map.of("locked", true)), admin))
                .andExpect(status().isNotFound());

        // reject
        long rep2 = report(r, "POST", postId, "OTHER");
        mvc.perform(authed(postJson("/api/v1/admin/reports/" + rep2 + "/reject", Map.of("note", "ok")), admin))
                .andExpect(jsonPath("$.data.status").value("REJECTED"))
                .andExpect(jsonPath("$.data.actionTaken").value("NONE"));
        assertThat(audits("REPORT_REJECTED", rep2)).isEqualTo(1);
    }

    // ===== ADM-01..03 =====

    @Test
    void ADM01_03_usersAndManualLock() throws Exception {
        TestUser u = createUser("au");
        TestUser member = createUser("au-m");
        TestUser admin = loginAdmin();
        mvc.perform(getAs("/api/v1/admin/users", member)).andExpect(status().isForbidden());
        mvc.perform(getAs("/api/v1/admin/users?q=" + u.email(), admin))
                .andExpect(jsonPath("$.data.items[0].id").value(u.id()))
                .andExpect(jsonPath("$.data.items[0].reportCount").value(0));

        mvc.perform(authed(patchJson("/api/v1/admin/users/" + admin.id() + "/lock",
                        Map.of("locked", true, "reason", "x")), admin))
                .andExpect(jsonPath("$.error.code").value("CANNOT_LOCK_ADMIN"));
        mvc.perform(authed(patchJson("/api/v1/admin/users/" + u.id() + "/lock", Map.of("locked", true)), admin))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(authed(patchJson("/api/v1/admin/users/" + u.id() + "/lock", Map.of("locked", true,
                        "reason", "Spam", "lockedUntil", "2020-01-01T00:00:00+07:00")), admin))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        String until = clock.instant().plus(Duration.ofDays(3)).toString();
        mvc.perform(authed(patchJson("/api/v1/admin/users/" + u.id() + "/lock", Map.of("locked", true,
                        "reason", "Spam", "lockedUntil", until)), admin))
                .andExpect(jsonPath("$.data.status").value("LOCKED"))
                .andExpect(jsonPath("$.data.lockedUntil").isString());
        mvc.perform(authed(patchJson("/api/v1/admin/users/" + u.id() + "/lock", Map.of("locked", false)), admin))
                .andExpect(jsonPath("$.data.status").value("ACTIVE"));
        mvc.perform(getAs("/api/v1/admin/users/" + u.id(), admin))
                .andExpect(jsonPath("$.data.lockHistory.length()").value(2))
                .andExpect(jsonPath("$.data.lockHistory[0].action").value("UNLOCK"))
                .andExpect(jsonPath("$.data.lockHistory[1].performedBy.id").value(admin.id()))
                .andExpect(jsonPath("$.data.stats.postCount").value(0));
        assertThat(audits("USER_LOCKED", u.id())).isEqualTo(1);
        assertThat(audits("USER_UNLOCKED", u.id())).isEqualTo(1);
        mvc.perform(getAs("/api/v1/admin/audit-logs?targetType=USER&targetId=" + u.id(), admin))
                .andExpect(jsonPath("$.data.totalItems").value(2))
                .andExpect(jsonPath("$.data.items[0].admin.id").value(admin.id()));
    }

    // ===== ADM-07 =====

    @Test
    void ADM07_catalogCrud() throws Exception {
        TestUser admin = loginAdmin();
        TestUser u = createUser("cat");
        String name = "Máy ảnh " + token();
        long cat = body(mvc.perform(authed(postJson("/api/v1/admin/categories", Map.of("name", name)), admin))
                .andExpect(status().isCreated()).andExpect(jsonPath("$.data.slug").value(
                        org.hamcrest.Matchers.startsWith("may-anh-tk"))).andReturn()).at("/data/id").asLong();
        mvc.perform(authed(postJson("/api/v1/admin/categories", Map.of("name", name)), admin))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("DUPLICATE_NAME"));
        long child = body(mvc.perform(authed(postJson("/api/v1/admin/categories",
                Map.of("name", "Con " + token(), "parentId", cat)), admin)).andReturn()).at("/data/id").asLong();
        mvc.perform(authed(postJson("/api/v1/admin/categories", Map.of("name", "Cháu " + token(), "parentId", child)),
                admin)).andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(deleteAs("/api/v1/admin/categories/" + cat, admin))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("HAS_DEPENDENCIES"));

        // logo phải do Admin upload với purpose BRAND (Member không được upload BRAND)
        assertThat(uploadRaw(u, "BRAND", com.techmarket.support.TestImages.jpeg(32, 32)).getResponse().getStatus())
                .isEqualTo(403);
        mvc.perform(authed(postJson("/api/v1/admin/brands", Map.of("name", "Brand " + token(),
                        "logoUrl", "https://evil.example/logo.png")), admin))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
        mvc.perform(authed(postJson("/api/v1/admin/brands", Map.of("name", "Brand " + token(),
                        "logoUrl", upload(u, "POST"))), admin))
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
        String logo = upload(admin, "BRAND");
        long brand = body(mvc.perform(authed(postJson("/api/v1/admin/brands", Map.of("name", "Brand " + token(),
                        "logoUrl", logo)), admin)).andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.logoUrl").value(logo)).andReturn()).at("/data/id").asLong();
        // sửa tên, giữ logo cũ → không kiểm tra lại
        mvc.perform(authed(putJson("/api/v1/admin/brands/" + brand, Map.of("name", "Brand đổi " + token(),
                "logoUrl", logo)), admin)).andExpect(status().isOk());
        long model = body(mvc.perform(authed(postJson("/api/v1/admin/models", Map.of("brandId", brand,
                "categoryId", child, "name", "Model X", "releaseYear", 2024)), admin))
                .andExpect(status().isCreated()).andReturn()).at("/data/id").asLong();
        mvc.perform(get("/api/v1/brands").param("categoryId", String.valueOf(child)))
                .andExpect(jsonPath("$.data[0].id").value(brand));
        long postId = createPost(u, Map.of("categoryId", child, "brandId", brand, "modelId", model));
        mvc.perform(deleteAs("/api/v1/admin/models/" + model, admin))
                .andExpect(jsonPath("$.error.code").value("IN_USE_BY_POSTS"));
        mvc.perform(deleteAs("/api/v1/admin/brands/" + brand, admin))
                .andExpect(jsonPath("$.error.code").value("IN_USE_BY_POSTS"));

        // ẩn: biến mất khỏi danh mục công khai, không dùng được cho bài mới, bài cũ vẫn hiển thị
        mvc.perform(authed(patchJson("/api/v1/admin/categories/" + child, Map.of("isActive", false)), admin))
                .andExpect(jsonPath("$.data.isActive").value(false));
        mvc.perform(get("/api/v1/categories")).andExpect(jsonPath("$..[?(@.id == " + child + ")]").isEmpty());
        mvc.perform(authed(postJson("/api/v1/posts", postBody(u, Map.of("categoryId", child, "brandId", brand,
                "modelId", model))), u)).andExpect(jsonPath("$.error.code").value("CATEGORY_NOT_FOUND"));
        mvc.perform(get("/api/v1/posts/" + postId)).andExpect(status().isOk());
        mvc.perform(getAs("/api/v1/admin/categories?isActive=false", admin))
                .andExpect(jsonPath("$.data[?(@.id == " + child + ")]").exists());

        long unused = body(mvc.perform(authed(postJson("/api/v1/admin/brands", Map.of("name", "Xoa " + token())),
                admin)).andReturn()).at("/data/id").asLong();
        mvc.perform(deleteAs("/api/v1/admin/brands/" + unused, admin)).andExpect(status().isNoContent());
        assertThat(audits("BRAND_DELETED", unused)).isEqualTo(1);
        assertThat(audits("CATEGORY_CREATED", cat)).isEqualTo(1);
        assertThat(audits("CATEGORY_VISIBILITY_CHANGED", child)).isEqualTo(1);
    }

    // ===== ADM-12 =====

    @Test
    void ADM12_stats_seriesFilledWithZeros() throws Exception {
        TestUser admin = loginAdmin();
        mvc.perform(getAs("/api/v1/admin/stats?from=2026-01-01&to=2026-01-10", admin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.series.length()").value(10))
                .andExpect(jsonPath("$.data.series[0].date").value("2026-01-01"))
                .andExpect(jsonPath("$.data.series[0].chatbotQueries").value(0))
                .andExpect(jsonPath("$.data.totals.users").isNumber());
        mvc.perform(getAs("/api/v1/admin/stats?from=2026-01-01&to=2026-03-31&groupBy=month", admin))
                .andExpect(jsonPath("$.data.series.length()").value(3));
        mvc.perform(getAs("/api/v1/admin/stats", admin))
                .andExpect(jsonPath("$.data.series.length()").value(30))
                .andExpect(jsonPath("$.data.series[29].newUsers").value(org.hamcrest.Matchers.greaterThan(0)));
        mvc.perform(getAs("/api/v1/admin/stats?from=2026-02-01&to=2026-01-01", admin))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(getAs("/api/v1/admin/stats?from=2024-01-01&to=2026-01-01", admin))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }
}
