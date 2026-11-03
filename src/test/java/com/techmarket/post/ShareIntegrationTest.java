package com.techmarket.post;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ShareIntegrationTest extends IntegrationTest {

    private JsonNode share(TestUser u, long postId, Map<String, Object> body, int expected) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/posts/" + postId + "/shares", body), u))
                .andExpect(status().is(expected)).andReturn());
    }

    private long group(TestUser owner, String privacy) throws Exception {
        return body(mvc.perform(authed(postJson("/api/v1/groups", Map.of("name", "Nhóm " + token(),
                "privacy", privacy)), owner)).andReturn()).at("/data/id").asLong();
    }

    /** Lấy danh sách (postId, shareId|null) theo thứ tự của một trang cursor. */
    private List<String> items(String url, TestUser viewer) throws Exception {
        var b = viewer == null ? get(url) : getAs(url, viewer);
        JsonNode items = body(mvc.perform(b).andExpect(status().isOk()).andReturn()).at("/data/items");
        List<String> out = new ArrayList<>();
        items.forEach(n -> out.add(n.get("id").asLong() + ":" + (n.get("share").isNull() ? "-" : n.at("/share/id").asLong())));
        return out;
    }

    @Test
    void share_toProfile_appearsInTimelineAndFeed_andNotifiesAuthor() throws Exception {
        TestUser seller = createUser("sh-s");
        TestUser sharer = createUser("sh-u");
        long postId = createPost(seller);
        JsonNode item = share(sharer, postId, Map.of("caption", "Bạn nào cần máy này không?"), 201).get("data");
        long shareId = item.at("/share/id").asLong();
        assertThat(item.get("id").asLong()).isEqualTo(postId);
        assertThat(item.at("/share/user/id").asLong()).isEqualTo(sharer.id());
        assertThat(item.at("/share/caption").asText()).isEqualTo("Bạn nào cần máy này không?");
        assertThat(item.at("/share/visibility").asText()).isEqualTo("PUBLIC");

        // dòng thời gian của người chia sẻ: chỉ lượt chia sẻ; của người bán: bài gốc
        assertThat(items("/api/v1/users/" + sharer.id() + "/timeline", null)).containsExactly(postId + ":" + shareId);
        assertThat(items("/api/v1/users/" + seller.id() + "/timeline", null)).containsExactly(postId + ":-");
        // bảng tin: lượt chia sẻ (mới hơn) đứng trước bài gốc
        List<String> feed = items("/api/v1/feed?size=50", sharer);
        assertThat(feed.indexOf(postId + ":" + shareId)).isLessThan(feed.indexOf(postId + ":-"));

        for (int i = 0; i < 100 && jdbc.queryForObject(
                "SELECT count(*) FROM notifications WHERE recipient_id = ? AND type = 'POST_SHARED'", Integer.class,
                seller.id()) == 0; i++) {
            Thread.sleep(50);
        }
        assertThat(jdbc.queryForObject("SELECT count(*) FROM notifications WHERE recipient_id = ? AND type = 'POST_SHARED'",
                Integer.class, seller.id())).isEqualTo(1);
    }

    @Test
    void share_respectsVisibility_ofOriginalAndShare() throws Exception {
        TestUser seller = createUser("shv-s");
        TestUser friend = createUser("shv-f");
        TestUser stranger = createUser("shv-x");
        befriend(seller, friend);
        long friendsOnly = createPost(seller, Map.of("visibility", "FRIENDS"));
        // bạn bè chia sẻ công khai bài "Bạn bè" → người lạ vẫn không thấy (phải xem được bài gốc)
        long s1 = share(friend, friendsOnly, Map.of(), 201).at("/data/share/id").asLong();
        assertThat(items("/api/v1/users/" + friend.id() + "/timeline", stranger)).isEmpty();
        assertThat(items("/api/v1/users/" + friend.id() + "/timeline", seller)).containsExactly(friendsOnly + ":" + s1);
        // người lạ không chia sẻ được bài không xem được
        share(stranger, friendsOnly, Map.of(), 404);

        // lượt chia sẻ chỉ bạn bè của người chia sẻ thấy
        long pub = createPost(seller);
        long s2 = share(friend, pub, Map.of("visibility", "FRIENDS"), 201).at("/data/share/id").asLong();
        assertThat(items("/api/v1/users/" + friend.id() + "/timeline", stranger)).doesNotContain(pub + ":" + s2);
        assertThat(items("/api/v1/users/" + friend.id() + "/timeline", seller)).contains(pub + ":" + s2);

        // chặn người chia sẻ → không thấy lượt chia sẻ
        mvc.perform(authed(post("/api/v1/users/" + friend.id() + "/block"), stranger));
        mvc.perform(getAs("/api/v1/users/" + friend.id() + "/timeline", stranger)).andExpect(status().isNotFound());
    }

    @Test
    void share_toGroup_requiresMembership_forcesPublic_andPrivateGroupPostsCannotBeShared() throws Exception {
        TestUser owner = createUser("shg-o");
        TestUser member = createUser("shg-m");
        TestUser outsider = createUser("shg-x");
        long g = group(owner, "PUBLIC");
        mvc.perform(authed(postJson("/api/v1/groups/" + g + "/join", Map.of()), member));
        long postId = createPost(owner);

        Map<String, Object> body = new HashMap<>(Map.of("groupId", g, "visibility", "FRIENDS", "caption", "Hàng đẹp"));
        assertThat(share(outsider, postId, body, 403).at("/error/code").asText()).isEqualTo("NOT_GROUP_MEMBER");
        JsonNode item = share(member, postId, body, 201).get("data");
        long shareId = item.at("/share/id").asLong();
        assertThat(item.at("/share/group/id").asLong()).isEqualTo(g);
        assertThat(item.at("/share/visibility").asText()).isEqualTo("PUBLIC");
        assertThat(items("/api/v1/groups/" + g + "/posts", null)).contains(postId + ":" + shareId);
        assertThat(items("/api/v1/groups/feed", member)).contains(postId + ":" + shareId);

        long priv = group(owner, "PRIVATE");
        long privatePost = createPost(owner, Map.of("groupId", priv));
        assertThat(share(owner, privatePost, Map.of(), 400).at("/error/code").asText()).isEqualTo("VALIDATION_ERROR");

        jdbc.update("UPDATE groups SET status = 'LOCKED' WHERE id = ?", g);
        assertThat(share(member, postId, Map.of("groupId", g), 403).at("/error/code").asText()).isEqualTo("GROUP_LOCKED");
    }

    @Test
    void deleteShare_ownerOrAdmin_andCursorPagingAcrossPostsAndShares() throws Exception {
        TestUser seller = createUser("shd-s");
        TestUser sharer = createUser("shd-u");
        TestUser other = createUser("shd-x");
        TestUser admin = loginAdmin();
        long p1 = createPost(sharer);
        long p2 = createPost(seller);
        long s1 = share(sharer, p2, Map.of(), 201).at("/data/share/id").asLong();
        long p3 = createPost(sharer);
        long s2 = share(sharer, p1, Map.of(), 201).at("/data/share/id").asLong();

        // phân trang 1 phần tử/trang qua cả bài và lượt chia sẻ: đủ, đúng thứ tự, không trùng
        List<String> all = new ArrayList<>();
        String cursor = null;
        do {
            String url = "/api/v1/users/" + sharer.id() + "/timeline?size=1" + (cursor == null ? "" : "&cursor=" + cursor);
            JsonNode data = body(mvc.perform(get(url)).andReturn()).get("data");
            data.get("items").forEach(n -> all.add(n.get("id").asLong() + ":"
                    + (n.get("share").isNull() ? "-" : n.at("/share/id").asLong())));
            cursor = data.get("nextCursor").isNull() ? null : data.get("nextCursor").asText();
        } while (cursor != null);
        assertThat(all).containsExactly(p1 + ":" + s2, p3 + ":-", p2 + ":" + s1, p1 + ":-");

        mvc.perform(deleteAs("/api/v1/shares/" + s1, other))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.error.code").value("FORBIDDEN"));
        mvc.perform(deleteAs("/api/v1/shares/" + s1, sharer)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/shares/" + s2, admin)).andExpect(status().isNoContent());
        mvc.perform(deleteAs("/api/v1/shares/" + s2, admin)).andExpect(status().isNotFound());
        assertThat(items("/api/v1/users/" + sharer.id() + "/timeline", null)).containsExactly(p3 + ":-", p1 + ":-");
    }
}
