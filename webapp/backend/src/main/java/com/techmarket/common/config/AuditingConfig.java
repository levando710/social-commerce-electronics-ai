package com.techmarket.common.config;

import com.techmarket.common.util.TimeProvider;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.auditing.DateTimeProvider;
import org.springframework.data.jpa.repository.config.EnableJpaAuditing;

import java.util.Optional;

/** created_at / updated_at của entity lấy từ TimeProvider (test giả lập được), không dùng Instant.now(). */
@Configuration
@EnableJpaAuditing(dateTimeProviderRef = "auditingDateTimeProvider")
public class AuditingConfig {

    @Bean
    public DateTimeProvider auditingDateTimeProvider(TimeProvider time) {
        return () -> Optional.of(time.now());
    }
}
