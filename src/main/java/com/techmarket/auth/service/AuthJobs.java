package com.techmarket.auth.service;

import com.techmarket.auth.repository.OtpCodeRepository;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.repository.UserRepository;
import com.techmarket.user.service.UserLockService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.util.List;

/** Job định kỳ liên quan tài khoản & phiên (mục 11). Lịch theo múi giờ Asia/Ho_Chi_Minh. */
@Slf4j
@Component
public class AuthJobs {

    private static final String ZONE = "Asia/Ho_Chi_Minh";

    private final UserLockService lockService;
    private final TokenService tokenService;
    private final OtpCodeRepository otpRepository;
    private final UserRepository userRepository;
    private final NamedParameterJdbcTemplate jdbc;
    private final TimeProvider time;

    public AuthJobs(UserLockService lockService, TokenService tokenService, OtpCodeRepository otpRepository,
                    UserRepository userRepository, NamedParameterJdbcTemplate jdbc, TimeProvider time) {
        this.lockService = lockService;
        this.tokenService = tokenService;
        this.otpRepository = otpRepository;
        this.userRepository = userRepository;
        this.jdbc = jdbc;
        this.time = time;
    }

    @Scheduled(fixedDelay = 5 * 60 * 1000L, initialDelay = 60 * 1000L)
    public void unlockExpiredAccounts() {
        int n = lockService.unlockExpired();
        if (n > 0) {
            log.info("Tự mở khóa {} tài khoản hết hạn khóa", n);
        }
    }

    @Scheduled(cron = "0 0 3 * * *", zone = ZONE)
    public void purgeRefreshTokens() {
        log.info("Đã xóa {} refresh token hết hạn", tokenService.purgeExpired());
    }

    @Scheduled(cron = "0 0 * * * *", zone = ZONE)
    @Transactional
    public void purgeOtps() {
        otpRepository.deleteCreatedBefore(time.now().minus(Duration.ofDays(1)));
    }

    /** Xóa cứng tài khoản PENDING_VERIFY quá 7 ngày (Q10) kèm OTP, token, file upload. */
    @Scheduled(cron = "0 0 2 * * *", zone = ZONE)
    @Transactional
    public void purgeUnverifiedAccounts() {
        List<Long> ids = userRepository.findStalePendingIds(time.now().minus(Duration.ofDays(7)));
        if (ids.isEmpty()) {
            return;
        }
        MapSqlParameterSource p = new MapSqlParameterSource("ids", ids);
        jdbc.update("DELETE FROM otp_codes WHERE user_id IN (:ids)", p);
        jdbc.update("DELETE FROM refresh_tokens WHERE user_id IN (:ids)", p);
        jdbc.update("DELETE FROM uploaded_files WHERE owner_id IN (:ids)", p);
        jdbc.update("DELETE FROM users WHERE id IN (:ids) AND status = 'PENDING_VERIFY'", p);
        log.info("Đã xóa {} tài khoản chưa xác thực quá 7 ngày", ids.size());
    }
}
