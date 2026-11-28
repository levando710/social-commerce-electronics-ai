package com.techmarket.support;

import org.springframework.test.context.DynamicPropertyRegistry;
import org.testcontainers.containers.PostgreSQLContainer;

/**
 * Một container PostgreSQL cho cả lần chạy test, dùng chung giữa mọi Spring context (MockMvc, RANDOM_PORT,
 * cấu hình rate-limit riêng...). Ryuk của Testcontainers dọn container khi JVM kết thúc.
 */
public final class SharedPostgres {

    private static final PostgreSQLContainer<?> CONTAINER = new PostgreSQLContainer<>("postgres:16-alpine");

    static {
        CONTAINER.start();
    }

    private SharedPostgres() {
    }

    public static void register(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", CONTAINER::getJdbcUrl);
        registry.add("spring.datasource.username", CONTAINER::getUsername);
        registry.add("spring.datasource.password", CONTAINER::getPassword);
    }
}
