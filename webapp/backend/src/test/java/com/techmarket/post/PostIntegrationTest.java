package com.techmarket.post;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PostIntegrationTest extends IntegrationTest {

    private long insertGroup(TestUser owner, String privacy, String status) {
        Long id = jdbc.queryForObject("""
                INSERT INTO groups (name, privacy, auto_approve, owner_id, status) VALUES (?, ?, true, ?, ?)
                RETURNING id""", Long.class, "Nhóm " + token(), privacy, owner.id(), status);
        jdbc.update("INSERT INTO group_members (group_id, user_id, role) VALUES (?, ?, 'OWNER')", id, owner.id());
        return id;
    }

    private void addMember(long groupId, TestUser u) {
        jdbc.update("INSERT INTO group_members (group_id, user_id, role) VALUES (?, ?, 'MEMBER')", groupId, u.id());
    }

    private int detail(long postId, TestUser viewer) throws Exception {
        return statusOf(viewer == null ? get("/api/v1/posts/" + postId) : getAs("/api/v1/posts/" + postId, viewer));
    }

    private List<Long> searchIds(String q, TestUser viewer) throws Exception {
        var b = get("/api/v1/posts/search").param("q", q);
        JsonNode items = body(mvc.perform(viewer == null ? b : authed(b, viewer)).andReturn()).at("/data/items");
        List<Long> ids = new java.util.ArrayList<>();
        items.forEach(n -> ids.add(n.get("id").asLong()));
        return ids;
    }

    // ===== POST-01 =====

    @Test
    void POST01_create_success_returnsDetail() throws Exception {
        TestUser a = createUser("pc");
        String img1 = upload(a, "POST");
        String img2 = upload(a, "POST");
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("imageUrls", List.of(img1, img2),
                        "priceSuggestionId", 999))), a))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.status").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.visibility").value("PUBLIC"))
                .andExpect(jsonPath("$.data.images.length()").value(2))
                .andExpect(jsonPath("$.data.images[0].url").value(img1))
                .andExpect(jsonPath("$.data.images[0].sortOrder").value(0))
                .andExpect(jsonPath("$.data.specs.ramGb").value(6))
                .andExpect(jsonPath("$.data.category.slug").value("dien-thoai"))
                .andExpect(jsonPath("$.data.model.name").value("iPhone 13 Pro"))
                .andExpect(jsonPath("$.data.author.id").value(a.id()))
                .andExpect(jsonPath("$.data.isOwner").value(true))
                .andExpect(jsonPath("$.data.isSaved").value(false));
    }

    @Test
    void POST01_create_validationErrors() throws Exception {
        TestUser a = createUser("pv");
        TestUser b = createUser("pv2");
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("imageUrls", List.of()))), a))
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_COUNT"));
        String img = upload(a, "POST");
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("imageUrls", List.of(img, img)))), a))
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_COUNT"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("imageUrls",
                        List.of(upload(b, "POST"))))), a))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("modelId", modelId("Galaxy S23")))), a))
                .andExpect(jsonPath("$.error.code").value("MODEL_MISMATCH"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("categoryId", 999999))), a))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.error.code").value("CATEGORY_NOT_FOUND"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("price", 0))), a))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("specs", Map.of("ramGb", -1)))), a))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("specs",
                        Map.of("cpu", Map.of("nested", 1))))), a))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(authed(postJson("/api/v1/posts", postBody(a, Map.of("groupId", 999999))), a))
                .andExpect(jsonPath("$.error.code").value("GROUP_NOT_FOUND"));
    }

    @Test
    void POST01_create_inGroup_requiresMembership_forcesPublic_andLockedGroupRejected() throws Exception {
        TestUser owner = createUser("go");
        TestUser outsider = createUser("gout");
        long g = insertGroup(owner, "PUBLIC", "ACTIVE");
        mvc.perform(authed(postJson("/api/v1/posts", postBody(outsider, Map.of("groupId", g))), outsider))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error.code").value("NOT_GROUP_MEMBER"));
        long id = createPost(owner, Map.of("groupId", g, "visibility", "FRIENDS"));
        assertThat(jdbc.queryForObject("SELECT visibility FROM posts WHERE id = ?", String.class, id))
                .isEqualTo("PUBLIC");
        mvc.perform(authed(patchJson("/api/v1/posts/" + id + "/visibility", Map.of("visibility", "FRIENDS")), owner))
                .andExpect(jsonPath("$.error.code").value("NOT_ALLOWED_IN_GROUP"));
        long locked = insertGroup(owner, "PUBLIC", "LOCKED");
        mvc.perform(authed(postJson("/api/v1/posts", postBody(owner, Map.of("groupId", locked))), owner))
                .andExpect(jsonPath("$.error.code").value("GROUP_LOCKED"));
    }

    // ===== Ma trận quyền xem 5.4 =====

    @Test
    void visibilityMatrix_friendsPost() throws Exception {
        TestUser author = createUser("vm-a");
        TestUser friend = createUser("vm-f");
        TestUser stranger = createUser("vm-s");
        TestUser admin = loginAdmin();
        befriend(author, friend);
        String tk = token();
        long id = createPost(author, Map.of("visibility", "FRIENDS", "title", "Bán laptop " + tk));

        assertThat(detail(id, null)).isEqualTo(404);
        assertThat(detail(id, stranger)).isEqualTo(404);
        assertThat(detail(id, friend)).isEqualTo(200);
        assertThat(detail(id, author)).isEqualTo(200);
        assertThat(detail(id, admin)).isEqualTo(200); // POST-04: Admin xem được để kiểm duyệt

        assertThat(searchIds(tk, friend)).containsExactly(id);
        assertThat(searchIds(tk, stranger)).isEmpty();
        assertThat(searchIds(tk, null)).isEmpty();
        assertThat(searchIds(tk, admin)).isEmpty(); // Q13: Admin tìm kiếm như Member

        // follow một chiều không đủ
        mvc.perform(deleteAs("/api/v1/users/" + author.id() + "/follow", friend));
        assertThat(detail(id, friend)).isEqualTo(404);
    }

    @Test
    void visibilityMatrix_hiddenRemovedLockedBlocked() throws Exception {
        TestUser author = createUser("vm2-a");
        TestUser other = createUser("vm2-o");
        TestUser admin = loginAdmin();
        long id = createPost(author);
        assertThat(detail(id, null)).isEqualTo(200);

        mvc.perform(authed(patchJson("/api/v1/posts/" + id + "/status", Map.of("status", "HIDDEN")), author))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.status").value("HIDDEN"));
        assertThat(detail(id, other)).isEqualTo(404);
        assertThat(detail(id, author)).isEqualTo(200);
        assertThat(detail(id, admin)).isEqualTo(200);

        mvc.perform(authed(patchJson("/api/v1/posts/" + id + "/status", Map.of("status", "SOLD")), author));
        assertThat(detail(id, other)).isEqualTo(200);

        lockUser(author.id());
        assertThat(detail(id, other)).isEqualTo(404); // Q5: tác giả bị khóa → ẩn
        unlockUser(author.id());
        assertThat(detail(id, other)).isEqualTo(200); // mở khóa → hiện lại

        mvc.perform(authed(post("/api/v1/users/" + author.id() + "/block"), other)).andExpect(status().isNoContent());
        assertThat(detail(id, other)).isEqualTo(404);
        mvc.perform(deleteAs("/api/v1/users/" + author.id() + "/block", other)).andExpect(status().isNoContent());
        assertThat(detail(id, other)).isEqualTo(200);

        jdbc.update("UPDATE posts SET status = 'REMOVED' WHERE id = ?", id);
        assertThat(detail(id, other)).isEqualTo(404);
        assertThat(detail(id, author)).isEqualTo(200);
        mvc.perform(authed(putJson("/api/v1/posts/" + id, postBody(author, Map.of())), author))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.error.code").value("POST_REMOVED_BY_ADMIN"));
        mvc.perform(authed(patchJson("/api/v1/posts/" + id + "/status", Map.of("status", "AVAILABLE")), author))
                .andExpect(jsonPath("$.error.code").value("POST_REMOVED_BY_ADMIN"));
    }

    @Test
    void buyerIsOptionalAndOnlySomeoneWhoAskedAboutThePost() throws Exception {
        TestUser seller = createUser("sale-s");
        TestUser buyer = createUser("sale-b");
        TestUser stranger = createUser("sale-x");
        long id = createPost(seller);
        String candidates = "/api/v1/posts/" + id + "/buyer-candidates";
        String status = "/api/v1/posts/" + id + "/status";

        mvc.perform(authed(postJson("/api/v1/conversations", Map.of("userId", seller.id(), "postId", id)), buyer))
                .andExpect(status().isOk());
        mvc.perform(getAs(candidates, seller)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(1))
                .andExpect(jsonPath("$.data[0].id").value(buyer.id()));
        mvc.perform(getAs(candidates, buyer)).andExpect(status().isForbidden());

        mvc.perform(authed(patchJson(status, Map.of("status", "SOLD", "buyerId", stranger.id())), seller))
                .andExpect(status().isBadRequest());
        assertThat(sales(id)).isZero();
        assertThat(jdbc.queryForObject("SELECT status FROM posts WHERE id = ?", String.class, id))
                .isEqualTo("AVAILABLE");
        mvc.perform(authed(patchJson(status, Map.of("status", "HIDDEN", "buyerId", buyer.id())), seller))
                .andExpect(status().isBadRequest());

        mvc.perform(authed(patchJson(status, Map.of("status", "SOLD", "buyerId", buyer.id())), seller))
                .andExpect(status().isOk());
        assertThat(jdbc.queryForObject("SELECT buyer_id FROM post_sales WHERE post_id = ?", Long.class, id))
                .isEqualTo(buyer.id());
        mvc.perform(authed(patchJson(status, Map.of("status", "AVAILABLE")), seller)).andExpect(status().isOk());
        assertThat(sales(id)).isZero();
        mvc.perform(authed(patchJson(status, Map.of("status", "SOLD")), seller)).andExpect(status().isOk());
        assertThat(sales(id)).isZero();
    }

    private int sales(long postId) {
        return jdbc.queryForObject("SELECT count(*) FROM post_sales WHERE post_id = ?", Integer.class, postId);
    }

    @Test
    void visibilityMatrix_privateGroup() throws Exception {
        TestUser owner = createUser("pg-o");
        TestUser member = createUser("pg-m");
        TestUser outsider = createUser("pg-x");
        TestUser admin = loginAdmin();
        long g = insertGroup(owner, "PRIVATE", "ACTIVE");
        addMember(g, member);
        String tk = token();
        long id = createPost(owner, Map.of("groupId", g, "title", "Tai nghe " + tk));

        assertThat(detail(id, member)).isEqualTo(200);
        assertThat(detail(id, outsider)).isEqualTo(404);
        assertThat(detail(id, null)).isEqualTo(404);
        assertThat(detail(id, admin)).isEqualTo(200);
        assertThat(searchIds(tk, member)).containsExactly(id);
        assertThat(searchIds(tk, admin)).isEmpty();

        jdbc.update("UPDATE groups SET status = 'LOCKED' WHERE id = ?", g);
        assertThat(detail(id, member)).isEqualTo(404);
        assertThat(detail(id, owner)).isEqualTo(200); // chủ bài vẫn thấy
        jdbc.update("UPDATE groups SET status = 'ACTIVE', deleted_at = now() WHERE id = ?", g);
        assertThat(detail(id, member)).isEqualTo(404);
    }

    // ===== POST-02..07 =====

    @Test
    void POST02_update_replacesImages_keepsOldUrls_andChecksOwner() throws Exception {
        TestUser a = createUser("pu");
        TestUser b = createUser("pu2");
        String img1 = upload(a, "POST");
        long id = createPost(a, Map.of("imageUrls", List.of(img1)));
        String img2 = upload(a, "POST");
        mvc.perform(authed(putJson("/api/v1/posts/" + id, postBody(a, Map.of("imageUrls", List.of(img2, img1),
                        "title", "Tiêu đề mới"))), a))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.title").value("Tiêu đề mới"))
                .andExpect(jsonPath("$.data.images[0].url").value(img2))
                .andExpect(jsonPath("$.data.images[1].url").value(img1));
        mvc.perform(authed(putJson("/api/v1/posts/" + id, postBody(b, Map.of())), b))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error.code").value("NOT_POST_OWNER"));
        mvc.perform(authed(putJson("/api/v1/posts/999999", postBody(a, Map.of())), a))
                .andExpect(status().isNotFound());
    }

    @Test
    void POST04_viewCount_incrementsForNonOwnerOnly() throws Exception {
        TestUser a = createUser("vc");
        TestUser b = createUser("vc2");
        long id = createPost(a);
        detail(id, a);
        detail(id, b);
        detail(id, null);
        assertThat(jdbc.queryForObject("SELECT view_count FROM posts WHERE id = ?", Integer.class, id)).isEqualTo(2);
        mvc.perform(get("/api/v1/posts/" + id))
                .andExpect(jsonPath("$.data.isOwner").value(false))
                .andExpect(jsonPath("$.data.createdAt").value(org.hamcrest.Matchers.endsWith("+07:00")));
    }

    @Test
    void POST05_status_removedRejected() throws Exception {
        TestUser a = createUser("ps");
        long id = createPost(a);
        mvc.perform(authed(patchJson("/api/v1/posts/" + id + "/status", Map.of("status", "REMOVED")), a))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }

    @Test
    void POST06_delete_ownerOrAdmin_adminAudited() throws Exception {
        TestUser a = createUser("pd");
        TestUser b = createUser("pd2");
        TestUser admin = loginAdmin();
        long id = createPost(a);
        mvc.perform(deleteAs("/api/v1/posts/" + id, b))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_POST_OWNER"));
        mvc.perform(deleteAs("/api/v1/posts/" + id, admin)).andExpect(status().isNoContent());
        assertThat(detail(id, a)).isEqualTo(404);
        assertThat(detail(id, admin)).isEqualTo(404);
        assertThat(jdbc.queryForObject("""
                SELECT count(*) FROM admin_audit_logs WHERE action = 'POST_DELETED' AND target_id = ?""",
                Integer.class, id)).isEqualTo(1);

        long own = createPost(a);
        mvc.perform(deleteAs("/api/v1/posts/" + own, a)).andExpect(status().isNoContent());
        assertThat(jdbc.queryForObject("SELECT count(*) FROM admin_audit_logs WHERE target_id = ? AND target_type = 'POST'",
                Integer.class, own)).isZero();
    }

    @Test
    void POST07_myPosts_includesHidden_USER04_excludesHidden() throws Exception {
        TestUser a = createUser("mp");
        long visible = createPost(a);
        long hidden = createPost(a);
        mvc.perform(authed(patchJson("/api/v1/posts/" + hidden + "/status", Map.of("status", "HIDDEN")), a));
        mvc.perform(getAs("/api/v1/users/me/posts", a))
                .andExpect(jsonPath("$.data.totalItems").value(2));
        mvc.perform(getAs("/api/v1/users/me/posts?status=HIDDEN", a))
                .andExpect(jsonPath("$.data.items[0].id").value(hidden));
        mvc.perform(getAs("/api/v1/users/" + a.id() + "/posts", a))
                .andExpect(jsonPath("$.data.totalItems").value(1))
                .andExpect(jsonPath("$.data.items[0].id").value(visible))
                .andExpect(jsonPath("$.data.items[0].thumbnailUrl").value(org.hamcrest.Matchers.containsString("_thumb")));
        mvc.perform(get("/api/v1/users/" + a.id() + "/posts?status=HIDDEN"))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }

    // ===== POST-08 =====

    @Test
    void POST08_search_unaccentFiltersAndSort() throws Exception {
        TestUser a = createUser("srch");
        String tk = token();
        long cheap = createPost(a, Map.of("title", "Điện thoại " + tk, "price", 5_000_000, "condition", "GOOD"));
        long pricey = createPost(a, Map.of("title", "Điện thoại xịn " + tk, "price", 20_000_000));
        mvc.perform(get("/api/v1/posts/search").param("q", "dien thoai " + tk).param("sort", "price_asc"))
                .andExpect(jsonPath("$.data.totalItems").value(2))
                .andExpect(jsonPath("$.data.items[0].id").value(cheap))
                .andExpect(jsonPath("$.data.items[1].id").value(pricey));
        mvc.perform(get("/api/v1/posts/search").param("q", tk).param("sort", "price_desc"))
                .andExpect(jsonPath("$.data.items[0].id").value(pricey));
        mvc.perform(get("/api/v1/posts/search").param("q", tk).param("maxPrice", "10000000"))
                .andExpect(jsonPath("$.data.totalItems").value(1));
        mvc.perform(get("/api/v1/posts/search").param("q", tk).param("condition", "GOOD,FAIR"))
                .andExpect(jsonPath("$.data.items[0].id").value(cheap));
        mvc.perform(get("/api/v1/posts/search").param("q", tk).param("location", "ha noi"))
                .andExpect(jsonPath("$.data.totalItems").value(2));
        mvc.perform(get("/api/v1/posts/search").param("q", tk).param("categoryId",
                        String.valueOf(categoryId("laptop"))))
                .andExpect(jsonPath("$.data.totalItems").value(0));
        mvc.perform(get("/api/v1/posts/search").param("minPrice", "10").param("maxPrice", "5"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("INVALID_PRICE_RANGE"));
        mvc.perform(get("/api/v1/posts/search").param("minPrice", "-1"))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(get("/api/v1/posts/search").param("q", "x".repeat(101)))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(get("/api/v1/posts/search").param("page", "1000").param("size", "50"))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        // SOLD không xuất hiện trong tìm kiếm
        mvc.perform(authed(patchJson("/api/v1/posts/" + cheap + "/status", Map.of("status", "SOLD")), a));
        mvc.perform(get("/api/v1/posts/search").param("q", tk))
                .andExpect(jsonPath("$.data.totalItems").value(1));
    }

    // ===== SOC-05..07 =====

    @Test
    void SOC05_07_saveAndList() throws Exception {
        TestUser a = createUser("sv");
        TestUser b = createUser("sv2");
        long id = createPost(a);
        mvc.perform(authed(post("/api/v1/posts/" + id + "/save"), b)).andExpect(status().isNoContent());
        mvc.perform(authed(post("/api/v1/posts/" + id + "/save"), b))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("ALREADY_SAVED"));
        assertThat(jdbc.queryForObject("SELECT save_count FROM posts WHERE id = ?", Integer.class, id)).isEqualTo(1);
        mvc.perform(getAs("/api/v1/users/me/saved-posts", b))
                .andExpect(jsonPath("$.data.items[0].id").value(id))
                .andExpect(jsonPath("$.data.items[0].isSaved").value(true));
        mvc.perform(getAs("/api/v1/posts/" + id, b)).andExpect(jsonPath("$.data.isSaved").value(true));

        // bài bị ẩn → tự ẩn khỏi danh sách nhưng không xóa bản ghi lưu
        mvc.perform(authed(patchJson("/api/v1/posts/" + id + "/status", Map.of("status", "HIDDEN")), a));
        mvc.perform(getAs("/api/v1/users/me/saved-posts", b)).andExpect(jsonPath("$.data.totalItems").value(0));

        mvc.perform(deleteAs("/api/v1/posts/" + id + "/save", b)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/posts/" + id + "/save", b)).andExpect(status().isNoContent());
        assertThat(jdbc.queryForObject("SELECT save_count FROM posts WHERE id = ?", Integer.class, id)).isZero();
        mvc.perform(authed(post("/api/v1/posts/" + id + "/save"), b)).andExpect(status().isNotFound());
    }

    @Test
    void postSummary_returnsFirstFiveImagesAndTotalCount() throws Exception {
        TestUser a = createUser("imgs");
        List<String> urls = new java.util.ArrayList<>();
        for (int k = 0; k < 6; k++) {
            urls.add(upload(a, "POST"));
        }
        long id = createPost(a, Map.of("imageUrls", urls));
        mvc.perform(get("/api/v1/users/" + a.id() + "/posts"))
                .andExpect(jsonPath("$.data.items[0].id").value(id))
                .andExpect(jsonPath("$.data.items[0].imageCount").value(6))
                .andExpect(jsonPath("$.data.items[0].images.length()").value(5))
                .andExpect(jsonPath("$.data.items[0].images[0].url").value(urls.get(0)))
                .andExpect(jsonPath("$.data.items[0].images[4].url").value(urls.get(4)))
                .andExpect(jsonPath("$.data.items[0].images[0].thumbnailUrl").value(org.hamcrest.Matchers.containsString("_thumb")))
                .andExpect(jsonPath("$.data.items[0].thumbnailUrl").value(org.hamcrest.Matchers.containsString("_thumb")));
    }
}
