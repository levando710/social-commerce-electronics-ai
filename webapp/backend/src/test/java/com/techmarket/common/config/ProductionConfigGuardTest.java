package com.techmarket.common.config;

import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class ProductionConfigGuardTest {

    private static AppProperties props(String jwt, String otp, String adminPw, boolean secureCookie) {
        return new AppProperties(
                new AppProperties.Jwt(jwt, Duration.ofMinutes(15), Duration.ofDays(7), Duration.ofSeconds(30), "tm"),
                new AppProperties.Otp(otp, Duration.ofMinutes(5), 5, Duration.ofSeconds(60)),
                null, null, null, null,
                new AppProperties.Cookie("refresh_token", secureCookie),
                "Asia/Ho_Chi_Minh",
                new AppProperties.Cors(List.of("https://techmarket.vn")),
                null,
                new AppProperties.Admin("admin@x", adminPw, "Admin"),
                null);
    }

    @Test
    void devDefaultsAreRejected() {
        var p = props("dev-only-secret-change-me-dev-only-secret", "dev-only-otp-secret", "Admin@12345", false);
        assertThat(ProductionConfigGuard.problems(p)).hasSize(4);
    }

    @Test
    void realSecretsPass() {
        var p = props("a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8", "otp-0123456789abcdef", "S3cure!Pass", true);
        assertThat(ProductionConfigGuard.problems(p)).isEmpty();
    }
}
