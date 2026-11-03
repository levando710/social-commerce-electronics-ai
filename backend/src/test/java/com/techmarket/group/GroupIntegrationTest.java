package com.techmarket.group;

import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class GroupIntegrationTest extends IntegrationTest {

    private long createGroup(TestUser owner, String privacy) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/groups",
                        Map.of("name", "Nhóm " + token(), "privacy", privacy)), owner))
                .andExpect(status().isCreated()).andReturn()).at("/data/id").asLong();
    }

    private void join(TestUser u, long g) throws Exception {
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), u))
                .andExpect(jsonPath("$.data.status").value("JOINED"));
    }

    private int memberCount(long g) {
        return jdbc.queryForObject("SELECT member_count FROM groups WHERE id = ?", Integer.class, g);
    }

    @Test
    void GRP01_create_defaultsAndDetail() throws Exception {
        TestUser owner = createUser("g-o");
        mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Hội iPhone cũ")), owner))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.privacy").value("PUBLIC"))
                .andExpect(jsonPath("$.data.autoApprove").value(true))
                .andExpect(jsonPath("$.data.memberCount").value(1))
                .andExpect(jsonPath("$.data.myRole").value("OWNER"))
                .andExpect(jsonPath("$.data.owner.id").value(owner.id()));
        mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Kín", "privacy", "PRIVATE")), owner))
                .andExpect(jsonPath("$.data.autoApprove").value(false));
        mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "X", "coverUrl", "https://evil/x.jpg")), owner))
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
    }

    @Test
    void GRP06_09_joinFlow_publicAutoApprove_privatePending() throws Exception {
        TestUser owner = createUser("j-o");
        TestUser u = createUser("j-u");
        long pub = createGroup(owner, "PUBLIC");
        join(u, pub);
        assertThat(memberCount(pub)).isEqualTo(2);
        mvc.perform(authed(postJson("/api/v1/groups/" + pub + "/join", Map.of()), u))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("ALREADY_MEMBER"));

        long priv = createGroup(owner, "PRIVATE");
        long reqId = body(mvc.perform(authed(postJson("/api/v1/groups/" + priv + "/join",
                Map.of("message", "Cho em vào")), u)).andExpect(jsonPath("$.data.status").value("PENDING"))
                .andReturn()).at("/data/requestId").asLong();
        mvc.perform(authed(postJson("/api/v1/groups/" + priv + "/join", Map.of()), u))
                .andExpect(jsonPath("$.error.code").value("REQUEST_ALREADY_PENDING"));
        mvc.perform(getAs("/api/v1/groups/" + priv, u)).andExpect(jsonPath("$.data.myRequestStatus").value("PENDING"));
        mvc.perform(getAs("/api/v1/groups/" + priv + "/join-requests", u))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_ADMIN"));
        mvc.perform(getAs("/api/v1/groups/" + priv + "/join-requests", owner))
                .andExpect(jsonPath("$.data.items[0].id").value(reqId))
                .andExpect(jsonPath("$.data.items[0].message").value("Cho em vào"));

        // GRP-03: bật autoApprove không tự duyệt yêu cầu đang chờ (Q15)
        mvc.perform(authed(patchJson("/api/v1/groups/" + priv + "/settings", Map.of("autoApprove", true)), owner))
                .andExpect(jsonPath("$.data.autoApprove").value(true));
        assertThat(memberCount(priv)).isEqualTo(1);

        mvc.perform(authed(post("/api/v1/groups/" + priv + "/join-requests/" + reqId + "/approve"), owner))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.status").value("APPROVED"));
        mvc.perform(authed(post("/api/v1/groups/" + priv + "/join-requests/" + reqId + "/reject"), owner))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("REQUEST_ALREADY_HANDLED"));
        mvc.perform(authed(post("/api/v1/groups/" + pub + "/join-requests/" + reqId + "/approve"), owner))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("REQUEST_NOT_FOUND"));
        assertThat(memberCount(priv)).isEqualTo(2);
    }

    @Test
    void GRP07_cancelRequest() throws Exception {
        TestUser owner = createUser("cr-o");
        TestUser u = createUser("cr-u");
        long priv = createGroup(owner, "PRIVATE");
        mvc.perform(authed(postJson("/api/v1/groups/" + priv + "/join", Map.of()), u));
        mvc.perform(deleteAs("/api/v1/groups/" + priv + "/join-requests/me", u)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/groups/" + priv + "/join-requests/me", u))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("REQUEST_NOT_FOUND"));
    }

    @Test
    void GRP10_16_privateGroup_contentOnlyForMembersAndAdmin() throws Exception {
        TestUser owner = createUser("pv-o");
        TestUser outsider = createUser("pv-x");
        TestUser admin = loginAdmin();
        long priv = createGroup(owner, "PRIVATE");
        long postId = createPost(owner, Map.of("groupId", priv));
        mvc.perform(getAs("/api/v1/groups/" + priv + "/members", outsider))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("PRIVATE_GROUP"));
        mvc.perform(get("/api/v1/groups/" + priv + "/posts"))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("PRIVATE_GROUP"));
        mvc.perform(get("/api/v1/groups/" + priv)).andExpect(status().isOk()); // tên/mô tả vẫn công khai
        mvc.perform(getAs("/api/v1/groups/" + priv + "/members", admin))
                .andExpect(jsonPath("$.data.items[0].role").value("OWNER"));
        mvc.perform(getAs("/api/v1/groups/" + priv + "/posts", admin))
                .andExpect(jsonPath("$.data.items[0].id").value(postId));
        mvc.perform(getAs("/api/v1/groups/" + priv + "/posts", owner))
                .andExpect(jsonPath("$.data.items[0].group.id").value(priv));
    }

    @Test
    void GRP11_14_hierarchy() throws Exception {
        TestUser owner = createUser("h-o");
        TestUser admin1 = createUser("h-a1");
        TestUser admin2 = createUser("h-a2");
        TestUser member = createUser("h-m");
        TestUser outsider = createUser("h-x");
        long g = createGroup(owner, "PUBLIC");
        join(admin1, g);
        join(admin2, g);
        join(member, g);
        String base = "/api/v1/groups/" + g + "/members/";

        mvc.perform(authed(patchJson(base + admin1.id() + "/role", Map.of("role", "ADMIN")), member))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_ADMIN"));
        mvc.perform(authed(patchJson(base + admin1.id() + "/role", Map.of("role", "ADMIN")), owner))
                .andExpect(jsonPath("$.data.role").value("ADMIN"));
        // ADMIN được nâng MEMBER lên ADMIN
        mvc.perform(authed(patchJson(base + admin2.id() + "/role", Map.of("role", "ADMIN")), admin1))
                .andExpect(status().isOk());
        // idempotent
        mvc.perform(authed(patchJson(base + admin2.id() + "/role", Map.of("role", "ADMIN")), admin1))
                .andExpect(status().isOk());
        // chỉ OWNER được gỡ ADMIN
        mvc.perform(authed(patchJson(base + admin2.id() + "/role", Map.of("role", "MEMBER")), admin1))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("ONLY_OWNER_CAN_DEMOTE"));
        mvc.perform(authed(patchJson(base + owner.id() + "/role", Map.of("role", "MEMBER")), admin1))
                .andExpect(jsonPath("$.error.code").value("CANNOT_CHANGE_OWNER"));
        mvc.perform(authed(patchJson(base + member.id() + "/role", Map.of("role", "OWNER")), owner))
                .andExpect(jsonPath("$.error.code").value("CANNOT_CHANGE_OWNER"));
        mvc.perform(authed(patchJson(base + outsider.id() + "/role", Map.of("role", "ADMIN")), owner))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_MEMBER"));

        // GRP-13
        mvc.perform(deleteAs(base + admin2.id(), admin1))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("CANNOT_REMOVE_ADMIN"));
        mvc.perform(deleteAs(base + owner.id(), admin1))
                .andExpect(jsonPath("$.error.code").value("CANNOT_REMOVE_ADMIN"));
        mvc.perform(deleteAs(base + admin1.id(), admin1))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        int before = memberCount(g);
        mvc.perform(deleteAs(base + member.id(), admin1)).andExpect(status().isNoContent());
        assertThat(memberCount(g)).isEqualTo(before - 1);
        mvc.perform(deleteAs(base + member.id(), admin1)).andExpect(status().isNotFound());

        // GRP-14: cấm người ngoài, cấm rồi không join lại được
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/bans", Map.of("userId", outsider.id())), admin1))
                .andExpect(status().isNoContent());
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/bans", Map.of("userId", outsider.id())), admin1))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("ALREADY_BANNED"));
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), outsider))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("BANNED_FROM_GROUP"));
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/bans", Map.of("userId", admin2.id())), admin1))
                .andExpect(jsonPath("$.error.code").value("CANNOT_REMOVE_ADMIN"));
        before = memberCount(g);
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/bans", Map.of("userId", admin2.id())), owner))
                .andExpect(status().isNoContent());
        assertThat(memberCount(g)).isEqualTo(before - 1);
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/bans/" + outsider.id(), owner)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/bans/" + outsider.id(), owner))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("NOT_BANNED"));
        // bỏ cấm không tự thêm lại
        mvc.perform(getAs("/api/v1/groups/" + g, outsider)).andExpect(jsonPath("$.data.myRole").doesNotExist());
    }

    @Test
    void GRP12_18_transferAndLeave() throws Exception {
        TestUser owner = createUser("t-o");
        TestUser a = createUser("t-a");
        TestUser m = createUser("t-m");
        long g = createGroup(owner, "PUBLIC");
        join(a, g);
        join(m, g);
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/members/me", owner))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("OWNER_MUST_TRANSFER_FIRST"));
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/transfer-ownership", Map.of("newOwnerId", m.id())), owner))
                .andExpect(jsonPath("$.error.code").value("NEW_OWNER_MUST_BE_ADMIN"));
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/transfer-ownership", Map.of("newOwnerId", a.id())), m))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_OWNER"));
        mvc.perform(authed(patchJson("/api/v1/groups/" + g + "/members/" + a.id() + "/role", Map.of("role", "ADMIN")),
                owner));
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/transfer-ownership", Map.of("newOwnerId", a.id())), owner))
                .andExpect(jsonPath("$.data.ownerId").value(a.id()));
        mvc.perform(getAs("/api/v1/groups/" + g, owner))
                .andExpect(jsonPath("$.data.myRole").value("ADMIN"))
                .andExpect(jsonPath("$.data.owner.id").value(a.id()));
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/members/me", owner)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/members/me", owner))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_MEMBER"));
    }

    @Test
    void GRP02_03_04_15_settingsDissolveAndRemovePost() throws Exception {
        TestUser owner = createUser("s-o");
        TestUser m = createUser("s-m");
        long g = createGroup(owner, "PRIVATE");
        mvc.perform(authed(patchJson("/api/v1/groups/" + g + "/settings", Map.of("privacy", "PUBLIC")), owner))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("CONFIRMATION_REQUIRED"));
        mvc.perform(authed(patchJson("/api/v1/groups/" + g + "/settings", Map.of("privacy", "PUBLIC",
                        "confirm", true)), owner))
                .andExpect(jsonPath("$.data.privacy").value("PUBLIC"))
                .andExpect(jsonPath("$.data.autoApprove").value(false));
        mvc.perform(authed(putJson("/api/v1/groups/" + g, Map.of("name", "Tên mới", "description", "Mô tả")), owner))
                .andExpect(jsonPath("$.data.name").value("Tên mới"));
        // m xin vào (autoApprove=false) rồi được duyệt
        long req = body(mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), m)).andReturn())
                .at("/data/requestId").asLong();
        mvc.perform(authed(post("/api/v1/groups/" + g + "/join-requests/" + req + "/approve"), owner));
        mvc.perform(authed(putJson("/api/v1/groups/" + g, Map.of("name", "Hack")), m))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_ADMIN"));

        long postId = createPost(m, Map.of("groupId", g));
        long other = createPost(m);
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/posts/" + other, owner))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("POST_NOT_FOUND"));
        mvc.perform(deleteAs("/api/v1/groups/" + g + "/posts/" + postId, owner)).andExpect(status().isNoContent());
        mvc.perform(get("/api/v1/posts/" + postId)).andExpect(status().isNotFound());

        mvc.perform(deleteAs("/api/v1/groups/" + g, m))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("NOT_GROUP_OWNER"));
        mvc.perform(deleteAs("/api/v1/groups/" + g, owner)).andExpect(status().isNoContent());
        mvc.perform(get("/api/v1/groups/" + g)).andExpect(status().isNotFound())
                .andExpect(jsonPath("$.error.code").value("GROUP_NOT_FOUND"));
    }

    @Test
    void lockedGroup_writesRejected_leaveAllowed_hiddenFromOutsiders() throws Exception {
        TestUser owner = createUser("lk-o");
        TestUser m = createUser("lk-m");
        TestUser outsider = createUser("lk-x");
        TestUser admin = loginAdmin();
        long g = createGroup(owner, "PUBLIC");
        join(m, g);
        String name = jdbc.queryForObject("SELECT name FROM groups WHERE id = ?", String.class, g);
        jdbc.update("UPDATE groups SET status = 'LOCKED' WHERE id = ?", g);

        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), outsider))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("GROUP_LOCKED"));
        mvc.perform(authed(putJson("/api/v1/groups/" + g, Map.of("name", "x")), owner))
                .andExpect(jsonPath("$.error.code").value("GROUP_LOCKED"));
        mvc.perform(get("/api/v1/groups/" + g)).andExpect(status().isNotFound());
        mvc.perform(getAs("/api/v1/groups/" + g, m)).andExpect(jsonPath("$.data.status").value("LOCKED"));
        mvc.perform(getAs("/api/v1/groups/" + g, admin)).andExpect(status().isOk());
        mvc.perform(getAs("/api/v1/groups/" + g + "/members", m)).andExpect(status().isOk());

        // GRP-05: ẩn với người ngoài, hiện khi joined=true và với Admin
        Map<String, String> q = new HashMap<>(Map.of("q", name));
        mvc.perform(get("/api/v1/groups").param("q", q.get("q"))).andExpect(jsonPath("$.data.totalItems").value(0));
        mvc.perform(getAs("/api/v1/groups", m).param("q", name).param("joined", "true"))
                .andExpect(jsonPath("$.data.totalItems").value(1))
                .andExpect(jsonPath("$.data.items[0].myRole").value("MEMBER"));
        mvc.perform(getAs("/api/v1/groups", admin).param("q", name)).andExpect(jsonPath("$.data.totalItems").value(1));
        mvc.perform(get("/api/v1/groups").param("joined", "true"))
                .andExpect(status().isUnauthorized());

        mvc.perform(deleteAs("/api/v1/groups/" + g + "/members/me", m)).andExpect(status().isNoContent());
    }

    @Test
    void groupsFeed_onlyPostsFromJoinedGroups_newestFirst_withGroupCover() throws Exception {
        TestUser owner = createUser("gf-o");
        TestUser me = createUser("gf-me");
        String cover = upload(owner, "GROUP");
        long g1 = body(mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Nhóm " + token(),
                "coverUrl", cover)), owner)).andReturn()).at("/data/id").asLong();
        long g2 = createGroup(owner, "PUBLIC");
        long other = createGroup(owner, "PUBLIC");
        join(me, g1);
        join(me, g2);
        long p1 = createPost(owner, Map.of("groupId", g1));
        long p2 = createPost(owner, Map.of("groupId", g2));
        long notJoined = createPost(owner, Map.of("groupId", other));
        long personal = createPost(owner);
        long sold = createPost(owner, Map.of("groupId", g2));
        mvc.perform(authed(patchJson("/api/v1/posts/" + sold + "/status", Map.of("status", "SOLD")), owner));

        var data = body(mvc.perform(getAs("/api/v1/groups/feed?size=50", me)).andExpect(status().isOk()).andReturn())
                .get("data");
        java.util.List<Long> ids = new java.util.ArrayList<>();
        data.get("items").forEach(n -> ids.add(n.get("id").asLong()));
        assertThat(ids).containsExactly(sold, p2, p1).doesNotContain(notJoined, personal);
        assertThat(data.at("/items/2/group/id").asLong()).isEqualTo(g1);
        assertThat(data.at("/items/2/group/coverUrl").asText()).isEqualTo(cover);

        mvc.perform(get("/api/v1/groups/feed")).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.items.length()").value(0))
                .andExpect(jsonPath("$.data.nextCursor").doesNotExist());
        mvc.perform(getAs("/api/v1/groups/feed?cursor=%%%rac", me))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }
}
