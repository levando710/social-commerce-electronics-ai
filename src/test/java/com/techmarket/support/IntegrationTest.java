package com.techmarket.support;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.springframework.mock.web.MockMultipartFile;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import java.util.concurrent.atomic.AtomicLong;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;

/**
 * Base cho test tích hợp: PostgreSQL thật (Testcontainers), MockMvc, clock tua được, mail giả.
 * Dữ liệu không bị xóa giữa các test — mỗi test tự tạo user với email riêng.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Import(TestInfraConfig.class)
public abstract class IntegrationTest {

    public static final String PASSWORD = "Password1";
    private static final AtomicLong SEQ = new AtomicLong();

    @DynamicPropertySource
    static void database(DynamicPropertyRegistry registry) {
        SharedPostgres.register(registry);
    }

    @Autowired
    protected MockMvc mvc;
    @Autowired
    protected ObjectMapper mapper;
    @Autowired
    protected MutableClock clock;
    @Autowired
    protected CapturingMailSender mail;
    @Autowired
    protected JdbcTemplate jdbc;
    @Autowired
    protected com.techmarket.user.service.UserStatusCache statusCache;

    /** Thông tin user đã đăng ký + xác thực. */
    public record TestUser(long id, String email, String accessToken, String refreshToken) {

        public String bearer() {
            return "Bearer " + accessToken;
        }
    }

    protected static String uniqueEmail(String prefix) {
        return prefix + "-" + SEQ.incrementAndGet() + "-" + UUID.randomUUID().toString().substring(0, 8)
                + "@test.local";
    }

    protected String json(Object body) throws Exception {
        return mapper.writeValueAsString(body);
    }

    protected JsonNode body(MvcResult result) throws Exception {
        return mapper.readTree(result.getResponse().getContentAsByteArray());
    }

    protected MockHttpServletRequestBuilder postJson(String url, Object body) throws Exception {
        return post(url).contentType(MediaType.APPLICATION_JSON).content(json(body));
    }

    protected MockHttpServletRequestBuilder putJson(String url, Object body) throws Exception {
        return put(url).contentType(MediaType.APPLICATION_JSON).content(json(body));
    }

    protected MockHttpServletRequestBuilder patchJson(String url, Object body) throws Exception {
        return patch(url).contentType(MediaType.APPLICATION_JSON).content(json(body));
    }

    protected MockHttpServletRequestBuilder authed(MockHttpServletRequestBuilder b, TestUser u) {
        return b.header(HttpHeaders.AUTHORIZATION, u.bearer());
    }

    protected MockHttpServletRequestBuilder getAs(String url, TestUser u) {
        return authed(get(url), u);
    }

    protected MockHttpServletRequestBuilder deleteAs(String url, TestUser u) {
        return authed(delete(url), u);
    }

    /** Đăng ký (PENDING_VERIFY), trả userId. */
    protected long registerPending(String email, String password, String fullName) throws Exception {
        MvcResult r = mvc.perform(postJson("/api/v1/auth/register",
                Map.of("email", email, "password", password, "fullName", fullName))).andReturn();
        if (r.getResponse().getStatus() != 201) {
            throw new AssertionError("Đăng ký thất bại: " + r.getResponse().getContentAsString());
        }
        return body(r).at("/data/userId").asLong();
    }

    /** Đăng ký + xác thực email, trả user ACTIVE kèm token. */
    protected TestUser createUser(String prefix) throws Exception {
        String email = uniqueEmail(prefix);
        long id = registerPending(email, PASSWORD, "Người dùng " + prefix);
        String otp = mail.awaitOtp(email, 1);
        MvcResult r = mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", otp)))
                .andReturn();
        if (r.getResponse().getStatus() != 200) {
            throw new AssertionError("Xác thực thất bại: " + r.getResponse().getContentAsString());
        }
        JsonNode data = body(r).get("data");
        return new TestUser(id, email, data.get("accessToken").asText(), data.get("refreshToken").asText());
    }

    protected TestUser login(String email, String password) throws Exception {
        MvcResult r = mvc.perform(postJson("/api/v1/auth/login", Map.of("email", email, "password", password)))
                .andReturn();
        if (r.getResponse().getStatus() != 200) {
            throw new AssertionError("Đăng nhập thất bại: " + r.getResponse().getContentAsString());
        }
        JsonNode data = body(r).get("data");
        return new TestUser(data.at("/user/id").asLong(), email, data.get("accessToken").asText(),
                data.get("refreshToken").asText());
    }

    protected TestUser loginAdmin() throws Exception {
        return login("admin@techmarket.local", "Admin@12345");
    }

    // ===== Upload & bài đăng =====

    protected MvcResult uploadRaw(TestUser u, String purpose, byte[]... files) throws Exception {
        var b = multipart("/api/v1/uploads/images");
        for (byte[] f : files) {
            b.file(new MockMultipartFile("files", "a.jpg", "image/jpeg", f));
        }
        return mvc.perform(authed(b.param("purpose", purpose), u)).andReturn();
    }

    /** Upload 1 ảnh JPEG nhỏ, trả URL. */
    protected String upload(TestUser u, String purpose) throws Exception {
        MvcResult r = uploadRaw(u, purpose, TestImages.jpeg(64, 48));
        if (r.getResponse().getStatus() != 200) {
            throw new AssertionError("Upload thất bại: " + r.getResponse().getContentAsString());
        }
        return body(r).at("/data/0/url").asText();
    }

    protected long categoryId(String slug) {
        return jdbc.queryForObject("SELECT id FROM categories WHERE slug = ?", Long.class, slug);
    }

    protected long brandId(String name) {
        return jdbc.queryForObject("SELECT id FROM brands WHERE name = ?", Long.class, name);
    }

    protected long modelId(String name) {
        return jdbc.queryForObject("SELECT id FROM product_models WHERE name = ?", Long.class, name);
    }

    /** Body POST-01 hợp lệ (điện thoại Apple iPhone 13 Pro), có thể ghi đè trường. */
    protected Map<String, Object> postBody(TestUser u, Map<String, Object> overrides) throws Exception {
        Map<String, Object> m = new HashMap<>();
        m.put("title", "iPhone 13 Pro 256GB");
        m.put("description", "Máy đẹp, pin tốt");
        m.put("price", 13_500_000);
        m.put("condition", "LIKE_NEW");
        m.put("categoryId", categoryId("dien-thoai"));
        m.put("brandId", brandId("Apple"));
        m.put("modelId", modelId("iPhone 13 Pro"));
        m.put("location", "Hà Nội");
        m.put("specs", Map.of("ramGb", 6, "storageGb", 256, "batteryHealth", 89));
        if (!overrides.containsKey("imageUrls")) {
            m.put("imageUrls", List.of(upload(u, "POST")));
        }
        m.putAll(overrides);
        return m;
    }

    protected long createPost(TestUser u, Map<String, Object> overrides) throws Exception {
        MvcResult r = mvc.perform(authed(postJson("/api/v1/posts", postBody(u, overrides)), u)).andReturn();
        if (r.getResponse().getStatus() != 201) {
            throw new AssertionError("Đăng bài thất bại: " + r.getResponse().getContentAsString());
        }
        return body(r).at("/data/id").asLong();
    }

    protected long createPost(TestUser u) throws Exception {
        return createPost(u, Map.of());
    }

    protected int statusOf(MockHttpServletRequestBuilder b) throws Exception {
        return mvc.perform(b).andReturn().getResponse().getStatus();
    }

    protected void follow(TestUser a, TestUser b) throws Exception {
        mvc.perform(authed(post("/api/v1/users/" + b.id() + "/follow"), a)).andReturn();
    }

    protected void befriend(TestUser a, TestUser b) throws Exception {
        follow(a, b);
        follow(b, a);
    }

    protected void lockUser(long id) {
        jdbc.update("UPDATE users SET status = 'LOCKED', locked_reason = 'test' WHERE id = ?", id);
        statusCache.evict(id);
    }

    protected void unlockUser(long id) {
        jdbc.update("UPDATE users SET status = 'ACTIVE', locked_reason = NULL, locked_until = NULL WHERE id = ?", id);
        statusCache.evict(id);
    }

    /** Một từ khóa duy nhất để cô lập kết quả tìm kiếm giữa các test. */
    protected static String token() {
        String alphabet = "abcdefghijklmnopqrstuvwxyz";
        StringBuilder sb = new StringBuilder("tk");
        java.util.concurrent.ThreadLocalRandom r = java.util.concurrent.ThreadLocalRandom.current();
        for (int i = 0; i < 10; i++) {
            sb.append(alphabet.charAt(r.nextInt(alphabet.length())));
        }
        return sb.toString();
    }
}
