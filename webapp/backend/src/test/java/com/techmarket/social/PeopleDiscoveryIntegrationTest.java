package com.techmarket.social;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/** Tìm người theo tên và gợi ý theo dõi. Database dùng chung giữa các test nên mỗi test tự cô lập dữ liệu. */
class PeopleDiscoveryIntegrationTest extends IntegrationTest {

    private static final String SEARCH = "/api/v1/users/search";
    private static final String SUGGESTIONS = "/api/v1/users/suggestions";

    private TestUser named(String fullName) throws Exception {
        TestUser u = createUser("ppl");
        jdbc.update("UPDATE users SET full_name = ? WHERE id = ?", fullName, u.id());
        return u;
    }

    private void area(TestUser u, String location) {
        jdbc.update("UPDATE users SET location = ? WHERE id = ?", location, u.id());
    }

    private void block(TestUser a, TestUser b) throws Exception {
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/block"), a)).andExpect(status().isNoContent());
    }

    private long group(TestUser owner, String privacy, TestUser... members) {
        Long id = jdbc.queryForObject("""
                INSERT INTO groups (name, privacy, auto_approve, owner_id) VALUES (?, ?, TRUE, ?) RETURNING id""",
                Long.class, "Nhóm " + token(), privacy, owner.id());
        join(id, owner);
        for (TestUser m : members) {
            join(id, m);
        }
        return id;
    }

    private void join(long groupId, TestUser u) {
        jdbc.update("INSERT INTO group_members (group_id, user_id) VALUES (?, ?)", groupId, u.id());
    }

    private JsonNode search(TestUser viewer, String q) throws Exception {
        return body(mvc.perform(getAs(SEARCH, viewer).param("q", q).param("size", "50"))
                .andExpect(status().isOk()).andReturn()).get("data");
    }

    private List<Long> searchIds(TestUser viewer, String q) throws Exception {
        return ids(search(viewer, q).get("items"));
    }

    private JsonNode suggestions(TestUser viewer) throws Exception {
        return body(mvc.perform(getAs(SUGGESTIONS + "?size=50", viewer)).andExpect(status().isOk()).andReturn())
                .get("data");
    }

    private static List<Long> ids(JsonNode items) {
        List<Long> ids = new ArrayList<>();
        items.forEach(n -> ids.add(n.get("id").asLong()));
        return ids;
    }

    private static JsonNode item(JsonNode items, TestUser u) {
        for (JsonNode n : items) {
            if (n.get("id").asLong() == u.id()) {
                return n;
            }
        }
        throw new AssertionError("Không thấy người dùng " + u.id() + " trong " + items);
    }

    @Test
    void requiresAuthentication() throws Exception {
        mvc.perform(get(SEARCH).param("q", "an")).andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
        mvc.perform(get(SUGGESTIONS)).andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
        mvc.perform(get(SUGGESTIONS).header(HttpHeaders.AUTHORIZATION, "Bearer sai"))
                .andExpect(status().isUnauthorized());
        // trang cá nhân công khai /users/{id} vẫn mở cho khách
        mvc.perform(get("/api/v1/users/" + createUser("public").id())).andExpect(status().isOk());
    }

    @Test
    void search_ignoresAccentsAndCase() throws Exception {
        TestUser viewer = createUser("seeker");
        String mark = token();
        TestUser prefix = named("Nguyễn Văn Đức " + mark);
        TestUser middle = named("Trần " + mark + " Nguyễn Văn");

        assertThat(searchIds(viewer, "duc " + mark)).containsExactly(prefix.id());
        assertThat(searchIds(viewer, "NGUYỄN VĂN ĐỨC " + mark.toUpperCase())).containsExactly(prefix.id());
        assertThat(searchIds(viewer, "  nguyen    van   duc " + mark)).containsExactly(prefix.id());
        assertThat(searchIds(viewer, mark)).containsExactlyInAnyOrder(prefix.id(), middle.id());
        assertThat(searchIds(viewer, "nguyen van")).contains(prefix.id(), middle.id());

        // tên bắt đầu bằng chuỗi tìm đứng trước tên chỉ chứa chuỗi tìm
        String head = token();
        TestUser contains = named("An " + head);
        TestUser starts = named(head + " Bình");
        assertThat(searchIds(viewer, head)).containsExactly(starts.id(), contains.id());
    }

    @Test
    void search_validatesLengthAndEscapesWildcards() throws Exception {
        TestUser viewer = createUser("seeker");
        for (String q : new String[]{"", " ", "a", " a ", "x".repeat(101)}) {
            mvc.perform(getAs(SEARCH, viewer).param("q", q)).andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        }
        mvc.perform(getAs(SEARCH, viewer)).andExpect(status().isBadRequest());

        String mark = token();
        TestUser percent = named(mark + " 100% pin");
        TestUser underscore = named(mark + " a_b");
        named(mark + " 1000 axb");
        assertThat(searchIds(viewer, "100%")).contains(percent.id());
        assertThat(searchIds(viewer, mark + " 100%")).containsExactly(percent.id());
        assertThat(searchIds(viewer, mark + " a_b")).containsExactly(underscore.id());
        assertThat(searchIds(viewer, "%%")).doesNotContain(percent.id(), underscore.id());
        assertThat(searchIds(viewer, "__")).doesNotContain(percent.id(), underscore.id());
        assertThat(searchIds(viewer, mark + "\\")).isEmpty();
    }

    @Test
    void search_paginates() throws Exception {
        TestUser viewer = createUser("seeker");
        String mark = token();
        TestUser a = named(mark + " A");
        TestUser b = named(mark + " B");
        TestUser c = named(mark + " C");
        mvc.perform(getAs(SEARCH + "?size=2&q=" + mark, viewer))
                .andExpect(jsonPath("$.data.totalItems").value(3))
                .andExpect(jsonPath("$.data.totalPages").value(2))
                .andExpect(jsonPath("$.data.items.length()").value(2))
                .andExpect(jsonPath("$.data.items[0].id").value(a.id()))
                .andExpect(jsonPath("$.data.items[1].id").value(b.id()));
        mvc.perform(getAs(SEARCH + "?size=2&page=1&q=" + mark, viewer))
                .andExpect(jsonPath("$.data.items.length()").value(1))
                .andExpect(jsonPath("$.data.items[0].id").value(c.id()));
    }

    @Test
    void search_neverMatchesOrReturnsEmailOrPhone() throws Exception {
        TestUser viewer = createUser("seeker");
        String mark = token();
        TestUser u = named("Người " + mark);
        jdbc.update("UPDATE users SET phone = '0912345678' WHERE id = ?", u.id());

        assertThat(searchIds(viewer, u.email())).isEmpty();
        assertThat(searchIds(viewer, "0912345678")).doesNotContain(u.id());

        JsonNode found = item(search(viewer, mark).get("items"), u);
        Set<String> fields = found.properties().stream().map(java.util.Map.Entry::getKey).collect(Collectors.toSet());
        assertThat(fields).containsExactlyInAnyOrder("id", "fullName", "avatarUrl", "ratingAvg", "location",
                "isFollowing", "isFollowedBy", "mutualFriendCount", "sharedGroupCount", "sameArea");
    }

    @Test
    void bothEndpoints_excludeSelfBlockedAndInactive() throws Exception {
        String mark = token();
        String place = "Khu " + token();
        TestUser viewer = named(mark + " viewer");
        TestUser ok = named(mark + " ok");
        TestUser iBlocked = named(mark + " blocked");
        TestUser blockedMe = named(mark + " blocker");
        TestUser locked = named(mark + " locked");
        TestUser deleted = named(mark + " deleted");
        long pending = registerPending(uniqueEmail("pending"), PASSWORD, mark + " pending");
        TestUser admin = named(mark + " admin");
        // cùng khu vực + cùng nhóm: đều là ứng viên mạnh nhất nếu không bị loại
        List<TestUser> all = List.of(viewer, ok, iBlocked, blockedMe, locked, deleted, admin);
        all.forEach(u -> area(u, place));
        jdbc.update("UPDATE users SET location = ? WHERE id = ?", place, pending);
        long g = group(viewer, "PUBLIC", ok, iBlocked, blockedMe, locked, deleted, admin);
        jdbc.update("INSERT INTO group_members (group_id, user_id) VALUES (?, ?)", g, pending);
        block(viewer, iBlocked);
        block(blockedMe, viewer);
        lockUser(locked.id());
        jdbc.update("UPDATE users SET deleted_at = now() WHERE id = ?", deleted.id());
        jdbc.update("UPDATE users SET role = 'ADMIN' WHERE id = ?", admin.id());
        try {
            // Admin vẫn tìm được theo tên, chỉ không được gợi ý
            assertThat(searchIds(viewer, mark)).containsExactlyInAnyOrder(ok.id(), admin.id());
            assertThat(ids(suggestions(viewer)))
                    .contains(ok.id())
                    .doesNotContain(viewer.id(), iBlocked.id(), blockedMe.id(), locked.id(), deleted.id(), pending,
                            admin.id());
        } finally {
            jdbc.update("UPDATE users SET role = 'MEMBER' WHERE id = ?", admin.id());
        }
    }

    @Test
    void suggestions_rankByMutualFriendsThenGroupsThenArea() throws Exception {
        String place = "Quận " + token();
        TestUser viewer = createUser("rank");
        TestUser friend1 = createUser("friend1");
        TestUser friend2 = createUser("friend2");
        befriend(viewer, friend1);
        befriend(viewer, friend2);

        TestUser twoMutual = createUser("m2");
        befriend(twoMutual, friend1);
        befriend(twoMutual, friend2);
        TestUser oneMutual = createUser("m1");
        befriend(oneMutual, friend1);
        // theo dõi một chiều không phải bạn chung
        TestUser oneWay = createUser("oneway");
        follow(oneWay, friend1);
        follow(friend2, oneWay);

        TestUser twoGroups = createUser("g2");
        TestUser oneGroup = createUser("g1");
        group(viewer, "PUBLIC", twoGroups, oneGroup);
        group(viewer, "PRIVATE", twoGroups);

        TestUser neighbour = createUser("near");
        area(viewer, place);
        area(neighbour, "  " + place.toUpperCase() + " ");
        TestUser followsMe = createUser("fan");
        follow(followsMe, viewer);

        JsonNode data = suggestions(viewer);
        List<Long> order = ids(data);
        assertThat(order).startsWith(twoMutual.id(), oneMutual.id(), twoGroups.id(), oneGroup.id(), neighbour.id());
        assertThat(order).doesNotContain(viewer.id(), friend1.id(), friend2.id());
        assertThat(order).doesNotHaveDuplicates();

        assertThat(item(data, twoMutual).get("mutualFriendCount").asInt()).isEqualTo(2);
        assertThat(item(data, oneMutual).get("mutualFriendCount").asInt()).isEqualTo(1);
        assertThat(item(data, twoGroups).get("sharedGroupCount").asInt()).isEqualTo(2);
        assertThat(item(data, oneGroup).get("sharedGroupCount").asInt()).isEqualTo(1);
        assertThat(item(data, neighbour).get("sameArea").asBoolean()).isTrue();
        assertThat(item(data, twoMutual).get("sameArea").asBoolean()).isFalse();
        assertThat(item(data, twoMutual).get("isFollowing").asBoolean()).isFalse();

        mvc.perform(getAs(SUGGESTIONS + "?size=3", viewer))
                .andExpect(jsonPath("$.data.length()").value(3))
                .andExpect(jsonPath("$.data[0].id").value(twoMutual.id()));

        // theo dõi rồi thì không gợi ý nữa; kết quả tìm kiếm mang trạng thái theo dõi và cùng số liệu
        follow(viewer, twoMutual);
        assertThat(ids(suggestions(viewer))).doesNotContain(twoMutual.id());
        jdbc.update("UPDATE users SET full_name = ? WHERE id = ?", "Tên " + place, twoMutual.id());
        JsonNode found = item(search(viewer, place).get("items"), twoMutual);
        assertThat(found.get("isFollowing").asBoolean()).isTrue();
        assertThat(found.get("isFollowedBy").asBoolean()).isFalse();
        assertThat(found.get("mutualFriendCount").asInt()).isEqualTo(2);
    }

    @Test
    void sharedGroups_countOnlyGroupsOfTheViewer() throws Exception {
        TestUser viewer = createUser("outsider");
        TestUser owner = createUser("secretowner");
        TestUser member = createUser("secretmember");
        group(owner, "PRIVATE", member);
        long locked = group(viewer, "PUBLIC", member);
        jdbc.update("UPDATE groups SET status = 'LOCKED' WHERE id = ?", locked);
        String mark = token();
        jdbc.update("UPDATE users SET full_name = ? WHERE id = ?", mark, member.id());

        // nhóm riêng tư người xem không tham gia và nhóm bị khóa đều không được tính
        assertThat(item(search(viewer, mark).get("items"), member).get("sharedGroupCount").asInt()).isZero();
        JsonNode data = suggestions(viewer);
        for (JsonNode n : data) {
            assertThat(n.get("sharedGroupCount").asInt()).isZero();
        }
        // thành viên của cùng nhóm riêng tư thì thấy
        assertThat(item(suggestions(owner), member).get("sharedGroupCount").asInt()).isEqualTo(1);
    }

    @Test
    void suggestions_newAccountGetsFallback() throws Exception {
        TestUser popular = createUser("popular");
        for (int i = 0; i < 3; i++) {
            follow(createUser("fanof"), popular);
        }
        TestUser fresh = createUser("fresh");
        TestUser newcomer = createUser("newcomer");

        JsonNode data = suggestions(newcomer);
        assertThat(data.size()).isGreaterThan(1);
        assertThat(ids(data)).contains(fresh.id()).doesNotContain(newcomer.id());
        assertThat(ids(data)).doesNotHaveDuplicates();
        for (JsonNode n : data) {
            assertThat(n.get("mutualFriendCount").asInt()).isZero();
            assertThat(n.get("sharedGroupCount").asInt()).isZero();
        }
        // mặc định 10, tối đa 50
        mvc.perform(getAs(SUGGESTIONS, newcomer)).andExpect(jsonPath("$.data.length()").value(
                Math.min(10, data.size())));
        mvc.perform(getAs(SUGGESTIONS + "?size=0", newcomer)).andExpect(status().isBadRequest());
    }
}
