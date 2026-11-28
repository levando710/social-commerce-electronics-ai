package com.techmarket.common.config;

import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

/**
 * Profile prod: không cho khởi động khi còn dùng giá trị mặc định dành cho dev (secret JWT/OTP, mật khẩu Admin
 * seed, cookie không Secure). Tránh trường hợp quên đặt biến môi trường mà ứng dụng vẫn chạy với secret công khai.
 */
@Component
@Profile("prod")
@RequiredArgsConstructor
public class ProductionConfigGuard implements InitializingBean {

    static final String DEV_MARKER = "dev-only";
    static final String DEV_ADMIN_PASSWORD = "Admin@12345";

    private final AppProperties props;

    @Override
    public void afterPropertiesSet() {
        List<String> problems = problems(props);
        if (!problems.isEmpty()) {
            throw new IllegalStateException("Cấu hình prod không an toàn: " + String.join("; ", problems));
        }
    }

    static List<String> problems(AppProperties p) {
        List<String> out = new ArrayList<>();
        if (p.jwt().secret().contains(DEV_MARKER)) {
            out.add("JWT_SECRET đang là giá trị mặc định dev");
        }
        if (p.otp().secret().contains(DEV_MARKER)) {
            out.add("OTP_SECRET đang là giá trị mặc định dev");
        }
        if (p.admin() != null && DEV_ADMIN_PASSWORD.equals(p.admin().password())) {
            out.add("ADMIN_PASSWORD đang là giá trị mặc định dev");
        }
        if (!p.cookie().secure()) {
            out.add("COOKIE_SECURE phải bật (true) khi chạy prod");
        }
        String aiToken = p.ai().token();
        if (aiToken != null && (aiToken.contains(DEV_MARKER) || "local-dev-token".equals(aiToken))) {
            out.add("AI_SERVICE_TOKEN đang là giá trị mặc định dev");
        }
        return out;
    }
}
