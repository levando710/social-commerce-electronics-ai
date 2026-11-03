package com.techmarket.common.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;
import org.springframework.util.unit.DataSize;

import java.time.Duration;
import java.util.List;
import java.util.Map;

@ConfigurationProperties(prefix = "app")
public record AppProperties(
        Jwt jwt,
        Otp otp,
        Login login,
        RateLimit rateLimit,
        Upload upload,
        Notification notification,
        Cookie cookie,
        @DefaultValue("Asia/Ho_Chi_Minh") String timezone,
        Cors cors,
        Mail mail,
        Admin admin,
        Jobs jobs) {

    public record Jwt(String secret, Duration accessTtl, Duration refreshTtl, Duration refreshReuseGrace,
                      String issuer) {
    }

    public record Otp(String secret, Duration ttl, int maxAttempts, Duration resendInterval) {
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

    public record Cors(List<String> allowedOrigins) {
    }

    public record Mail(String from) {
    }

    public record Admin(String email, String password, String fullName) {
    }

    public record Jobs(@DefaultValue("true") boolean enabled) {
    }
}
