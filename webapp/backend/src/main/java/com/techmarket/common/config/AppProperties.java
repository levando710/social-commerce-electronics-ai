package com.techmarket.common.config;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;
import org.springframework.util.unit.DataSize;
import org.springframework.validation.annotation.Validated;

import java.time.Duration;
import java.util.List;
import java.util.Map;

/** Cấu hình app.* — được validate lúc khởi động (thiếu/sai → ứng dụng không chạy). */
@Validated
@ConfigurationProperties(prefix = "app")
public record AppProperties(
        @Valid @NotNull Jwt jwt,
        @Valid @NotNull Otp otp,
        @NotNull Login login,
        @NotNull RateLimit rateLimit,
        @NotNull Upload upload,
        Notification notification,
        @NotNull Cookie cookie,
        @DefaultValue("Asia/Ho_Chi_Minh") String timezone,
        @Valid @NotNull Cors cors,
        Mail mail,
        Admin admin,
        Jobs jobs,
        @DefaultValue Ai ai) {

    /** HS256 cần khóa ≥ 256 bit. */
    public record Jwt(@NotBlank @Size(min = 32) String secret, @NotNull Duration accessTtl,
                      @NotNull Duration refreshTtl, @NotNull Duration refreshReuseGrace, @NotBlank String issuer) {
    }

    public record Otp(@NotBlank @Size(min = 16) String secret, @NotNull Duration ttl, int maxAttempts,
                      @NotNull Duration resendInterval) {
    }

    public record Login(int maxFailed, Duration lockDuration) {
    }

    /**
     * perUser: action → "số lượng/khoảng thời gian", ví dụ "20/1h", "30/1m", "5/1d".
     */
    public record RateLimit(@DefaultValue("true") boolean enabled, @DefaultValue("false") boolean trustedProxy,
                            int authPerMinute, int publicGetPerMinute, Map<String, String> perUser) {
    }

    public record Upload(DataSize maxFileSize, List<String> allowedTypes, String baseUrl, String localDir,
                         long maxPixels, int maxDimension, int thumbnailDimension, double jpegQuality) {
    }

    public record Notification(Duration retention) {
    }

    public record Cookie(String refreshName, boolean secure) {
    }

    public record Cors(@NotEmpty List<String> allowedOrigins) {
    }

    public record Mail(String from) {
    }

    public record Admin(String email, String password, String fullName) {
    }

    public record Jobs(@DefaultValue("true") boolean enabled) {
    }

    public record Ai(@DefaultValue("false") boolean enabled,
                     @DefaultValue("http://localhost:8001") String baseUrl,
                     String token,
                     @DefaultValue("2s") Duration connectTimeout,
                     @DefaultValue("20s") Duration readTimeout,
                     // The home feed waits for recommendations, so it gives up much sooner than the other calls.
                     @DefaultValue("800ms") Duration feedReadTimeout,
                     @DefaultValue("300ms") Duration feedConnectTimeout) {
    }
}
