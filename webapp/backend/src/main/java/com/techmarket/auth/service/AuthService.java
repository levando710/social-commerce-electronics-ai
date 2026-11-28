package com.techmarket.auth.service;

import com.techmarket.auth.dto.AuthRequests;
import com.techmarket.auth.dto.AuthResponses;
import com.techmarket.auth.entity.OtpPurpose;
import com.techmarket.auth.entity.RefreshToken;
import com.techmarket.auth.entity.RevokeReason;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.metrics.AppMetrics;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.user.dto.UserProfileResponse;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserRole;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserRepository;
import com.techmarket.user.service.UserLockService;
import com.techmarket.user.service.UserStatusCache;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

@Service
public class AuthService {

    private final UserRepository userRepository;
    private final OtpService otpService;
    private final TokenService tokenService;
    private final UserLockService lockService;
    private final UserStatusCache statusCache;
    private final PasswordEncoder passwordEncoder;
    private final AppMetrics metrics;
    private final TimeProvider time;
    private final AppProperties.Login loginCfg;
    /** Hash giả để cân thời gian khi email không tồn tại (chống dò email qua thời gian phản hồi). */
    private final String dummyHash;

    public AuthService(UserRepository userRepository, OtpService otpService, TokenService tokenService,
                       UserLockService lockService, UserStatusCache statusCache, PasswordEncoder passwordEncoder,
                       AppMetrics metrics, TimeProvider time, AppProperties props) {
        this.userRepository = userRepository;
        this.otpService = otpService;
        this.tokenService = tokenService;
        this.lockService = lockService;
        this.statusCache = statusCache;
        this.passwordEncoder = passwordEncoder;
        this.metrics = metrics;
        this.time = time;
        this.loginCfg = props.login();
        this.dummyHash = passwordEncoder.encode("dummy-Password-1");
    }

    /** AUTH-01. */
    @Transactional
    public AuthResponses.Registered register(AuthRequests.Register req) {
        String email = normalizeEmail(req.email());
        String fullName = req.fullName().trim();
        Optional<User> existing = userRepository.findByEmailIgnoreCase(email);
        User user;
        if (existing.isPresent()) {
            user = existing.get();
            if (user.isDeleted() || user.getStatus() != UserStatus.PENDING_VERIFY) {
                throw new BusinessException(ErrorCode.EMAIL_EXISTS);
            }
            // Q10: đăng ký lại khi đang chờ xác thực → ghi đè mật khẩu, họ tên
            otpService.assertCanResend(user.getId(), OtpPurpose.VERIFY_EMAIL);
            user.setPasswordHash(passwordEncoder.encode(req.password()));
            user.setFullName(fullName);
        } else {
            user = new User();
            user.setEmail(email);
            user.setPasswordHash(passwordEncoder.encode(req.password()));
            user.setFullName(fullName);
            user.setRole(UserRole.MEMBER);
            user.setStatus(UserStatus.PENDING_VERIFY);
            user.setCreatedAt(time.now());
            user = userRepository.saveAndFlush(user);
        }
        otpService.issue(user, OtpPurpose.VERIFY_EMAIL);
        return new AuthResponses.Registered(user.getId(), user.getEmail(), UserStatus.PENDING_VERIFY,
                otpService.ttlSeconds());
    }

    /** AUTH-02. */
    @Transactional(noRollbackFor = BusinessException.class)
    public TokenService.IssuedTokens verifyEmail(AuthRequests.VerifyEmail req, TokenService.ClientMeta meta) {
        User user = userRepository.findByEmailIgnoreCase(normalizeEmail(req.email()))
                .filter(u -> !u.isDeleted())
                .orElseThrow(() -> new BusinessException(ErrorCode.OTP_INVALID));
        if (user.getStatus() != UserStatus.PENDING_VERIFY) {
            throw new BusinessException(ErrorCode.ALREADY_VERIFIED);
        }
        otpService.verify(user.getId(), OtpPurpose.VERIFY_EMAIL, req.otp());
        user.setStatus(UserStatus.ACTIVE);
        statusCache.evict(user.getId());
        return tokenService.issueNewFamily(user, meta);
    }

    /** AUTH-03. Email không tồn tại / sai trạng thái → vẫn 200 nhưng không gửi (Q11). */
    @Transactional
    public AuthResponses.OtpSent resendOtp(AuthRequests.ResendOtp req) {
        Optional<User> found = userRepository.findByEmailIgnoreCase(normalizeEmail(req.email()))
                .filter(u -> !u.isDeleted())
                .filter(u -> req.purpose() == OtpPurpose.VERIFY_EMAIL
                        ? u.getStatus() == UserStatus.PENDING_VERIFY
                        : u.getStatus() == UserStatus.ACTIVE);
        if (found.isPresent()) {
            otpService.assertCanResend(found.get().getId(), req.purpose());
            otpService.issue(found.get(), req.purpose());
        }
        return new AuthResponses.OtpSent("Đã gửi mã", otpService.resendIntervalSeconds());
    }

    /** AUTH-04. Không rollback khi lỗi để bộ đếm sai mật khẩu được lưu. */
    @Transactional(noRollbackFor = BusinessException.class)
    public TokenService.IssuedTokens login(AuthRequests.Login req, TokenService.ClientMeta meta) {
        Instant now = time.now();
        User user = userRepository.findByEmailIgnoreCase(normalizeEmail(req.email()))
                .filter(u -> !u.isDeleted())
                .orElse(null);
        if (user == null) {
            passwordEncoder.matches(req.password(), dummyHash);
            metrics.login("invalid_credentials");
            throw new BusinessException(ErrorCode.INVALID_CREDENTIALS);
        }
        if (user.getLoginLockedUntil() != null && user.getLoginLockedUntil().isAfter(now)) {
            metrics.login("temporarily_locked");
            throw BusinessException.retryAfter(ErrorCode.LOGIN_TEMPORARILY_LOCKED,
                    secondsUntil(now, user.getLoginLockedUntil()));
        }
        if (!passwordEncoder.matches(req.password(), user.getPasswordHash())) {
            int failed = user.getFailedLoginCount() + 1;
            if (failed >= loginCfg.maxFailed()) {
                user.setLoginLockedUntil(now.plus(loginCfg.lockDuration()));
                failed = 0;
            }
            user.setFailedLoginCount(failed);
            metrics.login("invalid_credentials");
            throw new BusinessException(ErrorCode.INVALID_CREDENTIALS);
        }
        if (user.getStatus() == UserStatus.PENDING_VERIFY) {
            metrics.login("not_verified");
            throw new BusinessException(ErrorCode.ACCOUNT_NOT_VERIFIED);
        }
        if (user.getStatus() == UserStatus.LOCKED && !lockService.autoUnlockIfExpired(user)) {
            metrics.login("locked");
            Map<String, Object> extra = new HashMap<>();
            extra.put("reason", user.getLockedReason());
            extra.put("lockedUntil", user.getLockedUntil());
            throw new BusinessException(ErrorCode.ACCOUNT_LOCKED, extra);
        }
        user.setFailedLoginCount(0);
        user.setLoginLockedUntil(null);
        metrics.login("success");
        return tokenService.issueNewFamily(user, meta);
    }

    /** AUTH-06. Luôn idempotent; token không hợp lệ thì bỏ qua. */
    @Transactional
    public void logout(long userId, String refreshToken, boolean allDevices) {
        if (allDevices) {
            tokenService.revokeAll(userId, RevokeReason.LOGOUT);
            return;
        }
        tokenService.findActive(refreshToken, userId).ifPresent(t -> tokenService.revoke(t, RevokeReason.LOGOUT));
    }

    /** AUTH-07. Luôn 200; chỉ gửi khi user tồn tại và ACTIVE. */
    @Transactional
    public void forgotPassword(AuthRequests.ForgotPassword req) {
        userRepository.findByEmailIgnoreCase(normalizeEmail(req.email()))
                .filter(u -> !u.isDeleted() && u.getStatus() == UserStatus.ACTIVE)
                .ifPresent(u -> {
                    otpService.assertCanResend(u.getId(), OtpPurpose.RESET_PASSWORD);
                    otpService.issue(u, OtpPurpose.RESET_PASSWORD);
                });
    }

    /** AUTH-08. */
    @Transactional(noRollbackFor = BusinessException.class)
    public void resetPassword(AuthRequests.ResetPassword req) {
        User user = userRepository.findByEmailIgnoreCase(normalizeEmail(req.email()))
                .filter(u -> !u.isDeleted() && u.getStatus() == UserStatus.ACTIVE)
                .orElseThrow(() -> new BusinessException(ErrorCode.OTP_INVALID));
        otpService.verify(user.getId(), OtpPurpose.RESET_PASSWORD, req.otp());
        user.setPasswordHash(passwordEncoder.encode(req.newPassword()));
        user.setFailedLoginCount(0);
        user.setLoginLockedUntil(null);
        userRepository.flush();
        tokenService.revokeAll(user.getId(), RevokeReason.PASSWORD_RESET);
    }

    /** AUTH-09. Giữ lại family của phiên hiện tại (Q32); không có token hợp lệ → thu hồi tất cả. */
    @Transactional
    public void changePassword(long userId, AuthRequests.ChangePassword req, String currentRefreshToken) {
        User user = userRepository.findById(userId).orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED));
        if (!passwordEncoder.matches(req.currentPassword(), user.getPasswordHash())) {
            throw new BusinessException(ErrorCode.WRONG_CURRENT_PASSWORD);
        }
        if (!req.newPassword().matches(AuthRequests.PASSWORD_REGEX)) {
            throw BusinessException.validation("newPassword", AuthRequests.PASSWORD_MESSAGE);
        }
        if (passwordEncoder.matches(req.newPassword(), user.getPasswordHash())) {
            throw new BusinessException(ErrorCode.SAME_AS_OLD_PASSWORD);
        }
        user.setPasswordHash(passwordEncoder.encode(req.newPassword()));
        userRepository.flush();
        Optional<RefreshToken> current = tokenService.findActive(currentRefreshToken, userId);
        if (current.isPresent()) {
            tokenService.revokeAllExceptFamily(userId, current.get().getFamilyId(), RevokeReason.PASSWORD_CHANGED);
        } else {
            tokenService.revokeAll(userId, RevokeReason.PASSWORD_CHANGED);
        }
    }

    /** AUTH-10. */
    @Transactional(readOnly = true)
    public UserProfileResponse me(long userId) {
        return userRepository.findById(userId)
                .map(UserProfileResponse::from)
                .orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED));
    }

    public static String normalizeEmail(String email) {
        return email == null ? null : email.trim().toLowerCase(Locale.ROOT);
    }

    private static long secondsUntil(Instant now, Instant until) {
        return (Duration.between(now, until).toMillis() + 999) / 1000;
    }
}
