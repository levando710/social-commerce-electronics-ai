package com.techmarket.auth;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimitService;
import com.techmarket.support.IntegrationTest;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.test.context.TestPropertySource;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@TestPropertySource(properties = "app.rate-limit.enabled=true")
class RateLimitIntegrationTest extends IntegrationTest {

    @Autowired
    private RateLimitService rateLimitService;

    @BeforeEach
    void reset() {
        rateLimitService.reset();
    }

    @Test
    void authEndpoints_limitedTo10PerMinutePerIp() throws Exception {
        for (int i = 0; i < 10; i++) {
            mvc.perform(postJson("/api/v1/auth/login", Map.of("email", uniqueEmail("rl"), "password", PASSWORD)))
                    .andExpect(status().isUnauthorized());
        }
        mvc.perform(postJson("/api/v1/auth/login", Map.of("email", uniqueEmail("rl"), "password", PASSWORD)))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("TOO_MANY_REQUESTS"))
                .andExpect(jsonPath("$.error.retryAfter").isNumber())
                .andExpect(header().exists(HttpHeaders.RETRY_AFTER));
    }

    @Test
    void peopleSearch_limitedTo60PerMinutePerUser() throws Exception {
        TestUser a = createUser("rlsearch");
        rateLimitService.reset();
        for (int i = 0; i < 60; i++) {
            mvc.perform(getAs("/api/v1/users/search?q=khong-co-ai", a)).andExpect(status().isOk());
        }
        mvc.perform(getAs("/api/v1/users/search?q=khong-co-ai", a))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("TOO_MANY_REQUESTS"))
                .andExpect(header().exists(HttpHeaders.RETRY_AFTER));
    }

    @Test
    void suggestions_limitedTo120PerMinutePerUser() throws Exception {
        TestUser a = createUser("rlsuggest");
        rateLimitService.reset();
        mvc.perform(getAs("/api/v1/users/suggestions?size=1", a)).andExpect(status().isOk());
        // dùng nốt 119 lượt còn lại trực tiếp: gọi HTTP 119 lần thì bucket đã kịp hồi (1 lượt mỗi 0,5 giây)
        rateLimitService.checkUser("user-suggestions", a.id(), 119);
        mvc.perform(getAs("/api/v1/users/suggestions?size=1", a))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("TOO_MANY_REQUESTS"))
                .andExpect(header().exists(HttpHeaders.RETRY_AFTER));
    }

    @Test
    void perUserLimit_rejectsAfterQuota_andIsIsolatedPerUser() {
        for (int i = 0; i < 20; i++) {
            rateLimitService.checkUser("post-create", 1L, 1);
        }
        assertThatThrownBy(() -> rateLimitService.checkUser("post-create", 1L, 1))
                .isInstanceOf(BusinessException.class)
                .satisfies(e -> {
                    BusinessException be = (BusinessException) e;
                    assertThat(be.getCode()).isEqualTo(ErrorCode.TOO_MANY_REQUESTS);
                    assertThat((Long) be.getExtra().get("retryAfter")).isPositive();
                });
        rateLimitService.checkUser("post-create", 2L, 1);
    }

    @Test
    void uploadLimit_countsFiles() {
        rateLimitService.checkUser("upload-file", 3L, 95);
        assertThatThrownBy(() -> rateLimitService.checkUser("upload-file", 3L, 10))
                .isInstanceOf(BusinessException.class);
        rateLimitService.checkUser("upload-file", 3L, 5);
    }
}
