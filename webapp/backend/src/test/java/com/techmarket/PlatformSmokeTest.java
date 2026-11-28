package com.techmarket;

import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.hasItems;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PlatformSmokeTest extends IntegrationTest {

    @Test
    void migrationsApplied_andSeedDataPresent() {
        assertThat(jdbc.queryForObject("""
                SELECT count(*) FROM categories WHERE slug IN
                  ('dien-thoai', 'laptop', 'may-tinh-bang', 'phu-kien', 'dong-ho-thong-minh')""", Integer.class))
                .isEqualTo(5);
        // Other tests add their own categories to the shared database, so only the seeded ones are checked.
        assertThat(jdbc.queryForList("""
                SELECT slug FROM categories WHERE is_active AND slug IN
                  ('dien-thoai', 'laptop', 'tai-nghe', 'may-tinh-bang', 'phu-kien', 'dong-ho-thong-minh')
                ORDER BY slug""", String.class)).containsExactly("dien-thoai", "laptop", "tai-nghe");
        assertThat(jdbc.queryForObject("""
                SELECT count(*) FROM brands WHERE name IN
                  ('Apple', 'Samsung', 'Xiaomi', 'OPPO', 'Dell', 'HP', 'Lenovo', 'ASUS')""", Integer.class))
                .isEqualTo(8);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM product_models", Integer.class)).isPositive();
        assertThat(jdbc.queryForObject("SELECT count(*) FROM users WHERE role = 'ADMIN'", Integer.class))
                .isEqualTo(1);
    }

    @Test
    void unknownRoute_requiresAuth_returnsErrorFormat() throws Exception {
        mvc.perform(get("/api/v1/khong-ton-tai"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"))
                .andExpect(jsonPath("$.error.message").value("Bạn cần đăng nhập"));
    }

    @Test
    void wrongMethod_returns405WithAllowHeader() throws Exception {
        mvc.perform(getAs("/api/v1/auth/login", createUser("m405")))
                .andExpect(status().isMethodNotAllowed())
                .andExpect(header().string("Allow", "POST"))
                .andExpect(jsonPath("$.error.code").value("METHOD_NOT_ALLOWED"));
    }

    @Test
    void requestId_isEchoed() throws Exception {
        mvc.perform(get("/api/v1/auth/me").header("X-Request-Id", "abc-123"))
                .andExpect(header().string("X-Request-Id", "abc-123"));
        mvc.perform(get("/api/v1/auth/me"))
                .andExpect(header().exists("X-Request-Id"));
    }

    @Test
    void openApiDocs_available() throws Exception {
        mvc.perform(get("/v3/api-docs")).andExpect(status().isOk())
                // PageQuery → ?page=&size=; ViewerContext do resolver tạo, không lộ ra tài liệu
                .andExpect(jsonPath("$.paths['/api/v1/posts/search'].get.parameters[*].name",
                        hasItems("page", "size", "q")))
                .andExpect(jsonPath("$.paths['/api/v1/posts/search'].get.parameters[*].name",
                        not(hasItems("blockedIds"))));
    }
}
