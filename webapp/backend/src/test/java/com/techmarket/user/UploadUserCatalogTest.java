package com.techmarket.user;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.common.storage.LocalStorageService;
import com.techmarket.support.IntegrationTest;
import com.techmarket.support.TestImages;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MvcResult;

import java.nio.file.Files;
import java.util.HashMap;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class UploadUserCatalogTest extends IntegrationTest {

    @Autowired
    private LocalStorageService storage;

    // ===== UPL-01 =====

    @Test
    void UPL01_upload_jpegWithGps_storedWithoutExif_andHasThumbnail() throws Exception {
        TestUser u = createUser("upl");
        byte[] src = TestImages.jpegWithGps(800, 600);
        assertThat(TestImages.containsExif(src)).isTrue();

        MvcResult r = uploadRaw(u, "POST", src);
        assertThat(r.getResponse().getStatus()).isEqualTo(200);
        JsonNode item = body(r).at("/data/0");
        assertThat(item.get("width").asInt()).isEqualTo(800);
        assertThat(item.get("height").asInt()).isEqualTo(600);
        assertThat(item.get("thumbnailUrl").asText()).contains("_thumb.");

        byte[] stored = Files.readAllBytes(storage.resolve(key(item.get("url").asText())));
        assertThat(TestImages.containsExif(stored)).isFalse();
        assertThat(stored).isNotEqualTo(src);
        byte[] thumb = Files.readAllBytes(storage.resolve(key(item.get("thumbnailUrl").asText())));
        assertThat(TestImages.containsExif(thumb)).isFalse();

        // phục vụ qua /files/**
        mvc.perform(get("/files/" + key(item.get("url").asText()))).andExpect(status().isOk());
        assertThat(jdbc.queryForObject("SELECT mime_type FROM uploaded_files WHERE url = ?", String.class,
                item.get("url").asText())).isEqualTo("image/jpeg");
    }

    @Test
    void UPL01_upload_largeImage_resizedTo2048_andAlphaKeptAsPng() throws Exception {
        TestUser u = createUser("upl2");
        JsonNode item = body(uploadRaw(u, "POST", TestImages.png(3000, 1000, false))).at("/data/0");
        assertThat(item.get("width").asInt()).isEqualTo(2048);
        assertThat(item.get("url").asText()).endsWith(".jpg");

        JsonNode alpha = body(uploadRaw(u, "POST", TestImages.png(100, 100, true))).at("/data/0");
        assertThat(alpha.get("url").asText()).endsWith(".png");
    }

    @Test
    void UPL01_upload_wrongMagicBytes_returns415() throws Exception {
        TestUser u = createUser("upl3");
        MvcResult r = uploadRaw(u, "POST", "không phải ảnh".getBytes());
        assertThat(r.getResponse().getStatus()).isEqualTo(415);
        assertThat(body(r).at("/error/code").asText()).isEqualTo("UNSUPPORTED_FILE_TYPE");
    }

    @Test
    void UPL01_upload_tooLarge_returns413() throws Exception {
        TestUser u = createUser("upl4");
        byte[] big = new byte[5 * 1024 * 1024 + 1];
        System.arraycopy(TestImages.jpeg(10, 10), 0, big, 0, 3);
        MvcResult r = uploadRaw(u, "POST", big);
        assertThat(r.getResponse().getStatus()).isEqualTo(413);
        assertThat(body(r).at("/error/code").asText()).isEqualTo("FILE_TOO_LARGE");
    }

    @Test
    void UPL01_upload_tooManyFiles_returns400() throws Exception {
        TestUser u = createUser("upl5");
        byte[] img = TestImages.jpeg(10, 10);
        MvcResult r = uploadRaw(u, "AVATAR", img, img);
        assertThat(r.getResponse().getStatus()).isEqualTo(400);
        assertThat(body(r).at("/error/code").asText()).isEqualTo("TOO_MANY_FILES");
        r = uploadRaw(u, "REPORT", img, img, img);
        assertThat(body(r).at("/error/code").asText()).isEqualTo("TOO_MANY_FILES");
    }

    @Test
    void UPL01_upload_pixelBomb_returns400_noFiles_returns400() throws Exception {
        TestUser u = createUser("upl6");
        MvcResult r = uploadRaw(u, "POST", TestImages.hugePng(8000, 6000));
        assertThat(r.getResponse().getStatus()).isEqualTo(400);
        assertThat(body(r).at("/error/code").asText()).isEqualTo("VALIDATION_ERROR");
        assertThat(uploadRaw(u, "POST").getResponse().getStatus()).isEqualTo(400);
    }

    @Test
    void UPL01_upload_withoutToken_returns401() throws Exception {
        mvc.perform(post("/api/v1/uploads/images")).andExpect(status().isUnauthorized());
    }

    // ===== USER-01, USER-02 =====

    @Test
    void USER01_updateProfile_success_andNullClears() throws Exception {
        TestUser u = createUser("prof");
        Map<String, Object> req = new HashMap<>(Map.of("fullName", " Nguyễn Văn A ", "bio", "Bán đồ cũ",
                "phone", "0901 234 567", "location", "Hà Nội"));
        mvc.perform(authed(putJson("/api/v1/users/me", req), u))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.fullName").value("Nguyễn Văn A"))
                .andExpect(jsonPath("$.data.phone").value("0901 234 567"));
        req.put("bio", null);
        mvc.perform(authed(putJson("/api/v1/users/me", req), u))
                .andExpect(jsonPath("$.data.bio").doesNotExist());
        req.put("phone", "abc");
        mvc.perform(authed(putJson("/api/v1/users/me", req), u))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }

    @Test
    void USER02_updateImages_ownedUrlOnly() throws Exception {
        TestUser u = createUser("img");
        TestUser other = createUser("img2");
        String avatar = upload(u, "AVATAR");
        mvc.perform(authed(patchJson("/api/v1/users/me/images", Map.of("avatarUrl", avatar)), u))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.avatarUrl").value(avatar));
        // purpose sai
        mvc.perform(authed(patchJson("/api/v1/users/me/images", Map.of("coverUrl", avatar)), u))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
        // URL của người khác
        mvc.perform(authed(patchJson("/api/v1/users/me/images", Map.of("avatarUrl", upload(other, "AVATAR"))), u))
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
        // URL ngoài
        mvc.perform(authed(patchJson("/api/v1/users/me/images", Map.of("avatarUrl", "https://evil.com/a.jpg")), u))
                .andExpect(jsonPath("$.error.code").value("INVALID_IMAGE_URL"));
        mvc.perform(authed(patchJson("/api/v1/users/me/images", Map.of()), u))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
    }

    // ===== USER-03 =====

    @Test
    void USER03_profile_publicAndRelationship() throws Exception {
        TestUser a = createUser("pa");
        TestUser b = createUser("pb");
        createPost(a);
        follow(b, a);
        mvc.perform(get("/api/v1/users/" + a.id()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.followerCount").value(1))
                .andExpect(jsonPath("$.data.postCount").value(1))
                .andExpect(jsonPath("$.data.relationship").doesNotExist())
                .andExpect(jsonPath("$.data.email").doesNotExist());
        mvc.perform(getAs("/api/v1/users/" + a.id(), b))
                .andExpect(jsonPath("$.data.relationship.isFollowing").value(true))
                .andExpect(jsonPath("$.data.relationship.isFollowedBy").value(false))
                .andExpect(jsonPath("$.data.relationship.isFriend").value(false))
                .andExpect(jsonPath("$.data.relationship.canRate").value(false))
                .andExpect(jsonPath("$.data.relationship.isBlockedByMe").doesNotExist());
        mvc.perform(getAs("/api/v1/users/" + a.id(), a))
                .andExpect(jsonPath("$.data.relationship").doesNotExist());
    }

    @Test
    void USER03_profile_blockedEitherWay_orLocked_orPending_returns404() throws Exception {
        TestUser a = createUser("bl1");
        TestUser b = createUser("bl2");
        TestUser admin = loginAdmin();
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/block"), a)).andExpect(status().isNoContent());
        mvc.perform(getAs("/api/v1/users/" + b.id(), a))
                .andExpect(status().isNotFound()).andExpect(jsonPath("$.error.code").value("USER_NOT_FOUND"));
        mvc.perform(getAs("/api/v1/users/" + a.id(), b)).andExpect(status().isNotFound());

        lockUser(b.id());
        mvc.perform(getAs("/api/v1/users/" + b.id(), admin)).andExpect(status().isNotFound());
        unlockUser(b.id());

        String email = uniqueEmail("pend");
        long pendingId = registerPending(email, PASSWORD, "P");
        mvc.perform(get("/api/v1/users/" + pendingId)).andExpect(status().isNotFound());
    }

    // ===== CAT-01..03 =====

    @Test
    void CAT_publicCatalog() throws Exception {
        mvc.perform(get("/api/v1/categories"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[?(@.slug == 'dien-thoai')]").exists());
        mvc.perform(get("/api/v1/brands").param("categoryId", String.valueOf(categoryId("laptop"))))
                .andExpect(jsonPath("$.data[?(@.name == 'Dell')]").exists())
                .andExpect(jsonPath("$.data[?(@.name == 'Acer')]").exists())
                .andExpect(jsonPath("$.data[?(@.name == 'Khác')]").exists())
                .andExpect(jsonPath("$.data[?(@.name == 'Samsung')]").doesNotExist());
        mvc.perform(get("/api/v1/models").param("brandId", String.valueOf(brandId("Apple"))).param("q", "iphone"))
                .andExpect(jsonPath("$.data.length()").value(5))
                .andExpect(jsonPath("$.data[0].releaseYear").isNumber());
    }

    private static String key(String url) {
        return url.substring(url.indexOf("/files/") + "/files/".length());
    }
}
