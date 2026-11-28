package com.techmarket.user.service;

import com.techmarket.auth.dto.AuthRequests;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.transaction.annotation.Transactional;

import java.util.Locale;

/** Tạo tài khoản Admin từ biến môi trường nếu chưa tồn tại (mục 6.3, Q24). Không có API tạo Admin. */
@Slf4j
@Component
public class AdminSeeder implements ApplicationRunner {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final TimeProvider time;
    private final AppProperties.Admin cfg;

    public AdminSeeder(UserRepository userRepository, PasswordEncoder passwordEncoder, TimeProvider time,
                       AppProperties props) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.time = time;
        this.cfg = props.admin();
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (cfg == null || cfg.email() == null || cfg.email().isBlank() || cfg.password() == null) {
            log.warn("Chưa cấu hình ADMIN_EMAIL/ADMIN_PASSWORD, bỏ qua tạo tài khoản Admin");
            return;
        }
        String email = cfg.email().trim().toLowerCase(Locale.ROOT);
        if (userRepository.findByEmailIgnoreCase(email).isPresent()) {
            return;
        }
        if (!cfg.password().matches(AuthRequests.PASSWORD_REGEX)) {
            log.warn("ADMIN_PASSWORD không đạt chính sách mật khẩu");
        }
        User admin = new User();
        admin.setEmail(email);
        admin.setPasswordHash(passwordEncoder.encode(cfg.password()));
        admin.setFullName(cfg.fullName() == null || cfg.fullName().isBlank() ? "Quản trị viên" : cfg.fullName());
        admin.setRole(UserRole.ADMIN);
        admin.setStatus(UserStatus.ACTIVE);
        admin.setCreatedAt(time.now());
        userRepository.save(admin);
        log.info("Đã tạo tài khoản Admin {}", email);
    }
}
