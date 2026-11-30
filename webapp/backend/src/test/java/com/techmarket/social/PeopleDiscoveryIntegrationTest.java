package com.techmarket.social;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.social.service.PopularUsers;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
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

    @Autowired
    private PopularUsers popularUsers;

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

    private JsonNode suggestions(TestUser viewer, int size) throws Exception {
        return body(mvc.perform(getAs(SUGGESTIONS + "?size=" + size, viewer)).andExpect(status().isOk()).andReturn())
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
    }

    @Test
    void search_boostsWordStartsThenOrdersByUnaccentedName() throws Exception {
        TestUser viewer = createUser("seeker");
        String head = token();
        TestUser inside = named("Aa x" + head);
        TestUser zung = named(head + " Zung");
        TestUser dung = named("Đặng " + head);
        TestUser an = named("an " + head);
        TestUser em = named("Êm " + head);

        // từ bất kỳ bắt đầu bằng chuỗi tìm đứng trước tên chỉ chứa nó; Đ, Ê, chữ thường xếp như không dấu
        assertThat(searchIds(viewer, head))
                .containsExactly(an.id(), dung.id(), em.id(), zung.id(), inside.id());
    }

    @Test
    void search_fullWidthWildcardsAreLiteral() throws Exception {
        TestUser viewer = createUser("seeker");
        String mark = token();
        TestUser plain = named(mark + " 1000 axb");
        TestUser percent = named(mark + " 100%% pin");
        TestUser underscore = named(mark + " a__b");
        TestUser backslash = named(mark + " c\\\\d");

        // ％ ＿ ＼ được unaccent đổi thành % _ \ : phải coi là ký tự thường, không phải ký tự đại diện
        assertThat(searchIds(viewer, "％％")).contains(percent.id()).doesNotContain(plain.id(), underscore.id());
        assertThat(searchIds(viewer, "＿＿")).contains(underscore.id()).doesNotContain(plain.id(), percent.id());
        assertThat(searchIds(viewer, "＼＼")).contains(backslash.id()).doesNotContain(plain.id(), percent.id());
        assertThat(searchIds(viewer, mark + " ％")).isEmpty();
        assertThat(searchIds(viewer, mark + "＼")).isEmpty();
        // bỏ dấu xong còn dưới 2 ký tự (dấu rời, khoảng trắng đặc biệt) thì không được tìm
        String marks = Character.toString(0x301).repeat(2);
        String[] empties = {marks, "a" + marks, Character.toString(0xA0).repeat(2), Character.toString(0x3000).repeat(2)};
        for (String q : empties) {
            mvc.perform(getAs(SEARCH, viewer).param("q", q)).andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        }
    }

    /** Mỗi mẫu chỉ khớp "head tail" nếu ký tự toàn chiều rộng bị coi là ký tự đại diện / ký tự escape. */
    private static List<String> disguised(String head, String tail) {
        return List.of(head + "％" + tail, head + "＿" + tail, head + " ＼" + tail);
    }

    private void expectMatches(MockHttpServletRequestBuilder request, String path, int count) throws Exception {
        mvc.perform(request).andExpect(status().isOk()).andExpect(jsonPath(path).value(count));
    }

    @Test
    void otherNameFilters_treatFullWidthWildcardsAsLiteral() throws Exception {
        TestUser viewer = createUser("filterer");
        String mark = token();
        TestUser friend = named("Bạn " + mark);
        befriend(viewer, friend);
        long g = group(viewer, "PUBLIC", friend);
        jdbc.update("UPDATE groups SET name = ? WHERE id = ?", "Nhóm " + mark, g);
        createPost(friend, Map.of("title", "Máy " + mark));
        TestUser admin = loginAdmin();
        String total = "$.data.totalItems";

        for (String q : disguised("ban", mark)) {
            expectMatches(getAs("/api/v1/users/me/friends", viewer).param("q", q), total, 0);
            expectMatches(getAs("/api/v1/groups/" + g + "/members", viewer).param("q", q), total, 0);
            expectMatches(getAs("/api/v1/admin/users", admin).param("q", q), total, 0);
        }
        for (String q : disguised("nhom", mark)) {
            expectMatches(getAs("/api/v1/groups", viewer).param("q", q), total, 0);
        }
        for (String q : disguised("ha", "noi")) {
            expectMatches(get("/api/v1/posts/search").param("q", mark).param("location", q), total, 0);
        }
        for (String q : disguised("iphone", "13")) {
            expectMatches(get("/api/v1/models").param("q", q), "$.data.length()", 0);
            expectMatches(getAs("/api/v1/admin/models", admin).param("q", q), total, 0);
        }
        // lọc bình thường vẫn chạy, không phân biệt dấu
        expectMatches(getAs("/api/v1/users/me/friends", viewer).param("q", "ban " + mark), total, 1);
        expectMatches(getAs("/api/v1/groups/" + g + "/members", viewer).param("q", mark), total, 1);
        expectMatches(getAs("/api/v1/admin/users", admin).param("q", "ban " + mark), total, 1);
        expectMatches(getAs("/api/v1/admin/users", admin).param("q", friend.email()), total, 1);
        expectMatches(getAs("/api/v1/groups", viewer).param("q", "nhom " + mark), total, 1);
        expectMatches(get("/api/v1/posts/search").param("q", mark).param("location", "ha noi"), total, 1);
        mvc.perform(get("/api/v1/models").param("q", "iphone 13")).andExpect(jsonPath("$.data[0]").exists());
        mvc.perform(getAs("/api/v1/admin/models", admin).param("q", "iphone 13"))
                .andExpect(jsonPath("$.data.items[0]").exists());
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
    void suggestions_popularListIsCachedButExclusionsAreLive() throws Exception {
        TestUser star = createUser("star");
        List<TestUser> fans = new ArrayList<>();
        for (int i = 0; i < 40; i++) {
            fans.add(createUser("starfan"));
        }
        // người xem đăng ký sau cùng: star không nằm trong nhóm "mới đăng ký", chỉ lọt vào nhờ được theo dõi nhiều
        TestUser viewer = createUser("late");
        popularUsers.evict();
        suggestions(viewer, 1);
        fans.forEach(f -> jdbc.update("INSERT INTO follows (follower_id, following_id) VALUES (?, ?)",
                f.id(), star.id()));

        // danh sách phổ biến còn trong cache, hết hạn thì tải lại
        assertThat(ids(suggestions(viewer, 1))).doesNotContain(star.id());
        clock.advance(Duration.ofSeconds(61));
        assertThat(ids(suggestions(viewer, 1))).containsExactly(star.id());

        // đã khóa / chặn thì biến mất ngay dù id còn trong cache
        lockUser(star.id());
        assertThat(ids(suggestions(viewer))).doesNotContain(star.id());
        unlockUser(star.id());
        block(star, viewer);
        assertThat(ids(suggestions(viewer))).doesNotContain(star.id());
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
