package com.techmarket.auth;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.support.IntegrationTest;
import jakarta.servlet.http.Cookie;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.test.web.servlet.MvcResult;

import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.cookie;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AuthIntegrationTest extends IntegrationTest {

    // ===== AUTH-01 =====

    @Test
    void AUTH01_register_success_returns201PendingVerify() throws Exception {
        String email = uniqueEmail("reg").toUpperCase();
        mvc.perform(postJson("/api/v1/auth/register",
                        Map.of("email", email, "password", PASSWORD, "fullName", "  An  ")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.email").value(email.toLowerCase()))
                .andExpect(jsonPath("$.data.status").value("PENDING_VERIFY"))
                .andExpect(jsonPath("$.data.otpExpiresIn").value(300));
        assertThat(mail.awaitOtp(email.toLowerCase(), 1)).hasSize(6);
    }

    @Test
    void AUTH01_register_whenWeakPasswordOrBadEmail_returns400() throws Exception {
        mvc.perform(postJson("/api/v1/auth/register",
                        Map.of("email", "not-an-email", "password", "weakpass", "fullName", "A")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.success").value(false))
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"))
                .andExpect(jsonPath("$.error.details.length()").value(2));
    }

    @Test
    void AUTH01_register_whenEmailActive_returns409() throws Exception {
        TestUser u = createUser("dup");
        mvc.perform(postJson("/api/v1/auth/register",
                        Map.of("email", u.email(), "password", PASSWORD, "fullName", "B")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.error.code").value("EMAIL_EXISTS"));
    }

    @Test
    void AUTH01_register_whenPendingVerify_overwritesAfterResendInterval() throws Exception {
        String email = uniqueEmail("repend");
        long id = registerPending(email, PASSWORD, "Cũ");

        mvc.perform(postJson("/api/v1/auth/register",
                        Map.of("email", email, "password", "NewPass123", "fullName", "Mới")))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("OTP_RESEND_TOO_SOON"))
                .andExpect(jsonPath("$.error.retryAfter").isNumber())
                .andExpect(header().exists(HttpHeaders.RETRY_AFTER));

        clock.advance(Duration.ofSeconds(61));
        mvc.perform(postJson("/api/v1/auth/register",
                        Map.of("email", email, "password", "NewPass123", "fullName", "Mới")))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.userId").value(id));

        // OTP cũ đã bị vô hiệu, chỉ OTP mới dùng được
        String oldOtp = mail.awaitOtp(email, 1);
        String newOtp = mail.awaitOtp(email, 2);
        if (!oldOtp.equals(newOtp)) {
            mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", oldOtp)))
                    .andExpect(jsonPath("$.error.code").value("OTP_INVALID"));
        }
        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", newOtp)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.user.fullName").value("Mới"));
        login(email, "NewPass123");
    }

    // ===== AUTH-02 =====

    @Test
    void AUTH02_verify_success_returnsTokensAndCookie() throws Exception {
        String email = uniqueEmail("verify");
        registerPending(email, PASSWORD, "Bình");
        String otp = mail.awaitOtp(email, 1);
        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", otp)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.tokenType").value("Bearer"))
                .andExpect(jsonPath("$.data.expiresIn").value(900))
                .andExpect(jsonPath("$.data.accessToken").isString())
                .andExpect(jsonPath("$.data.refreshToken").isString())
                .andExpect(jsonPath("$.data.user.role").value("MEMBER"))
                .andExpect(cookie().httpOnly("refresh_token", true))
                .andExpect(cookie().path("refresh_token", "/api/v1/auth"))
                .andExpect(cookie().maxAge("refresh_token", 7 * 24 * 3600));

        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", otp)))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.error.code").value("ALREADY_VERIFIED"));
    }

    @Test
    void AUTH02_verify_whenUnknownEmail_returnsOtpInvalid() throws Exception {
        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", uniqueEmail("none"), "otp", "123456")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("OTP_INVALID"));
    }

    @Test
    void AUTH02_verify_whenWrong5Times_returns429AndCancelsCode() throws Exception {
        String email = uniqueEmail("wrongotp");
        registerPending(email, PASSWORD, "C");
        String otp = mail.awaitOtp(email, 1);
        String wrong = otp.equals("000000") ? "111111" : "000000";
        for (int i = 0; i < 4; i++) {
            mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", wrong)))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.error.code").value("OTP_INVALID"));
        }
        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", wrong)))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("OTP_TOO_MANY_ATTEMPTS"));
        // mã đã bị hủy: kể cả mã đúng cũng không dùng được
        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", otp)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("OTP_INVALID"));
    }

    @Test
    void AUTH02_verify_whenExpired_returnsOtpExpired() throws Exception {
        String email = uniqueEmail("expotp");
        registerPending(email, PASSWORD, "D");
        String otp = mail.awaitOtp(email, 1);
        clock.advance(Duration.ofMinutes(5).plusSeconds(1));
        mvc.perform(postJson("/api/v1/auth/verify-email", Map.of("email", email, "otp", otp)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("OTP_EXPIRED"));
    }

    // ===== AUTH-03 =====

    @Test
    void AUTH03_resend_whenUnknownEmail_returns200WithoutSending() throws Exception {
        String email = uniqueEmail("ghost");
        mvc.perform(postJson("/api/v1/auth/resend-otp", Map.of("email", email, "purpose", "VERIFY_EMAIL")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.retryAfter").value(60));
        assertThat(mail.countFor(email)).isZero();
    }

    @Test
    void AUTH03_resend_whenTooSoon_returns429_thenSendsAfterInterval() throws Exception {
        String email = uniqueEmail("resend");
        registerPending(email, PASSWORD, "E");
        mvc.perform(postJson("/api/v1/auth/resend-otp", Map.of("email", email, "purpose", "VERIFY_EMAIL")))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("OTP_RESEND_TOO_SOON"));
        clock.advance(Duration.ofSeconds(61));
        mvc.perform(postJson("/api/v1/auth/resend-otp", Map.of("email", email, "purpose", "VERIFY_EMAIL")))
                .andExpect(status().isOk());
        mail.awaitOtp(email, 2);
    }

    // ===== AUTH-04 =====

    @Test
    void AUTH04_login_success() throws Exception {
        TestUser u = createUser("login");
        mvc.perform(postJson("/api/v1/auth/login", Map.of("email", u.email().toUpperCase(), "password", PASSWORD)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.user.id").value(u.id()))
                .andExpect(cookie().exists("refresh_token"));
    }

    @Test
    void AUTH04_login_whenUnknownEmail_returns401() throws Exception {
        mvc.perform(postJson("/api/v1/auth/login", Map.of("email", uniqueEmail("x"), "password", PASSWORD)))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("INVALID_CREDENTIALS"));
    }

    @Test
    void AUTH04_login_whenWrongPassword5Times_returns429() throws Exception {
        TestUser u = createUser("brute");
        for (int i = 0; i < 5; i++) {
            mvc.perform(postJson("/api/v1/auth/login", Map.of("email", u.email(), "password", "Wrong1234")))
                    .andExpect(status().isUnauthorized())
                    .andExpect(jsonPath("$.error.code").value("INVALID_CREDENTIALS"));
        }
        mvc.perform(postJson("/api/v1/auth/login", Map.of("email", u.email(), "password", PASSWORD)))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("LOGIN_TEMPORARILY_LOCKED"))
                .andExpect(jsonPath("$.error.retryAfter").isNumber());
        clock.advance(Duration.ofMinutes(15).plusSeconds(1));
        login(u.email(), PASSWORD);
        assertThat(jdbc.queryForObject("SELECT failed_login_count FROM users WHERE id = ?", Integer.class, u.id()))
                .isZero();
    }

    @Test
    void AUTH04_login_whenNotVerified_returns403() throws Exception {
        String email = uniqueEmail("unverified");
        registerPending(email, PASSWORD, "F");
        mvc.perform(postJson("/api/v1/auth/login", Map.of("email", email, "password", PASSWORD)))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error.code").value("ACCOUNT_NOT_VERIFIED"));
    }

    @Test
    void AUTH04_login_whenLocked_returns403WithReason_andAutoUnlocksWhenExpired() throws Exception {
        TestUser u = createUser("locked");
        jdbc.update("UPDATE users SET status = 'LOCKED', locked_reason = 'Lừa đảo', locked_until = ? WHERE id = ?",
                java.sql.Timestamp.from(clock.instant().plus(Duration.ofHours(1))), u.id());
        statusCache.evict(u.id());

        mvc.perform(postJson("/api/v1/auth/login", Map.of("email", u.email(), "password", PASSWORD)))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error.code").value("ACCOUNT_LOCKED"))
                .andExpect(jsonPath("$.error.reason").value("Lừa đảo"))
                .andExpect(jsonPath("$.error.lockedUntil").isString());

        // access token cũ cũng bị chặn ngay (Q1)
        mvc.perform(getAs("/api/v1/auth/me", u))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.error.code").value("ACCOUNT_LOCKED"));

        clock.advance(Duration.ofHours(1).plusSeconds(1));
        login(u.email(), PASSWORD);
        assertThat(jdbc.queryForObject("SELECT status FROM users WHERE id = ?", String.class, u.id()))
                .isEqualTo("ACTIVE");
        assertThat(jdbc.queryForObject(
                "SELECT count(*) FROM user_lock_history WHERE user_id = ? AND source = 'AUTO_EXPIRE'",
                Integer.class, u.id())).isEqualTo(1);
    }

    // ===== AUTH-05 =====

    @Test
    void AUTH05_refresh_rotatesToken() throws Exception {
        TestUser u = createUser("rotate");
        JsonNode data = refresh(u.refreshToken(), 200).get("data");
        assertThat(data.get("refreshToken").asText()).isNotEqualTo(u.refreshToken());
        assertThat(data.get("expiresIn").asInt()).isEqualTo(900);
        assertThat(jdbc.queryForObject("""
                SELECT revoked_reason FROM refresh_tokens
                WHERE user_id = ? AND replaced_by_id IS NOT NULL""", String.class, u.id())).isEqualTo("ROTATED");
    }

    @Test
    void AUTH05_refresh_concurrentSameToken_bothSucceed() throws Exception {
        TestUser u = createUser("concurrent");
        ExecutorService pool = Executors.newFixedThreadPool(2);
        CountDownLatch start = new CountDownLatch(1);
        Callable<Integer> call = () -> {
            start.await();
            return mvc.perform(postJson("/api/v1/auth/refresh", Map.of("refreshToken", u.refreshToken())))
                    .andReturn().getResponse().getStatus();
        };
        try {
            List<Future<Integer>> futures = List.of(pool.submit(call), pool.submit(call));
            start.countDown();
            assertThat(futures.get(0).get()).isEqualTo(200);
            assertThat(futures.get(1).get()).isEqualTo(200);
        } finally {
            pool.shutdownNow();
        }
    }

    @Test
    void AUTH05_refresh_withinGrace_succeeds_afterGrace_detectsReuseAndRevokesAll() throws Exception {
        TestUser u = createUser("reuse");
        String rotated = refresh(u.refreshToken(), 200).at("/data/refreshToken").asText();

        clock.advance(Duration.ofSeconds(10));
        refresh(u.refreshToken(), 200); // trong 30 giây ân hạn

        clock.advance(Duration.ofSeconds(21));
        JsonNode err = refresh(u.refreshToken(), 401);
        assertThat(err.at("/error/code").asText()).isEqualTo("REFRESH_TOKEN_REUSED");

        // mọi phiên của user đã bị thu hồi
        assertThat(refresh(rotated, 401).at("/error/code").asText()).isEqualTo("REFRESH_TOKEN_INVALID");
        assertThat(jdbc.queryForObject(
                "SELECT count(*) FROM refresh_tokens WHERE user_id = ? AND revoked_at IS NULL", Integer.class,
                u.id())).isZero();
    }

    @Test
    void AUTH05_refresh_whenUnknown_returnsInvalid_whenExpired_returnsExpired() throws Exception {
        assertThat(refresh("khong-ton-tai", 401).at("/error/code").asText()).isEqualTo("REFRESH_TOKEN_INVALID");
        TestUser u = createUser("refexp");
        clock.advance(Duration.ofDays(7).plusSeconds(1));
        assertThat(refresh(u.refreshToken(), 401).at("/error/code").asText()).isEqualTo("REFRESH_TOKEN_EXPIRED");
    }

    @Test
    void AUTH05_refresh_prefersCookieOverBody() throws Exception {
        TestUser u = createUser("cookie");
        mvc.perform(postJson("/api/v1/auth/refresh", Map.of("refreshToken", "rac"))
                        .cookie(new Cookie("refresh_token", u.refreshToken())))
                .andExpect(status().isOk())
                .andExpect(cookie().exists("refresh_token"));
    }

    @Test
    void AUTH05_refresh_whenUserLocked_returns403() throws Exception {
        TestUser u = createUser("reflock");
        jdbc.update("UPDATE users SET status = 'LOCKED', locked_reason = 'x' WHERE id = ?", u.id());
        statusCache.evict(u.id());
        assertThat(refresh(u.refreshToken(), 403).at("/error/code").asText()).isEqualTo("ACCOUNT_LOCKED");
    }

    // ===== AUTH-06 =====

    @Test
    void AUTH06_logout_revokesTokenAndClearsCookie() throws Exception {
        TestUser u = createUser("logout");
        mvc.perform(authed(postJson("/api/v1/auth/logout", Map.of("refreshToken", u.refreshToken())), u))
                .andExpect(status().isNoContent())
                .andExpect(cookie().maxAge("refresh_token", 0));
        assertThat(jdbc.queryForObject("SELECT revoked_reason FROM refresh_tokens WHERE user_id = ?", String.class,
                u.id())).isEqualTo("LOGOUT");
        // idempotent
        mvc.perform(authed(postJson("/api/v1/auth/logout", Map.of("refreshToken", "rac")), u))
                .andExpect(status().isNoContent());
    }

    @Test
    void AUTH05_refresh_withLoggedOutToken_returnsInvalid_andKeepsOtherSessions() throws Exception {
        TestUser u = createUser("staleck");
        TestUser otherDevice = login(u.email(), PASSWORD);
        mvc.perform(authed(postJson("/api/v1/auth/logout", Map.of("refreshToken", u.refreshToken())), u))
                .andExpect(status().isNoContent());
        // tab khác còn giữ token đã đăng xuất → chỉ báo không hợp lệ, không đăng xuất mọi thiết bị
        assertThat(refresh(u.refreshToken(), 401).at("/error/code").asText()).isEqualTo("REFRESH_TOKEN_INVALID");
        refresh(otherDevice.refreshToken(), 200);
        assertThat(jdbc.queryForObject(
                "SELECT count(*) FROM refresh_tokens WHERE user_id = ? AND revoked_reason = 'REUSE_DETECTED'",
                Integer.class, u.id())).isZero();
    }

    @Test
    void AUTH06_logout_allDevices_revokesEverySession() throws Exception {
        TestUser u = createUser("logoutall");
        TestUser second = login(u.email(), PASSWORD);
        mvc.perform(authed(postJson("/api/v1/auth/logout", Map.of("allDevices", true)), u))
                .andExpect(status().isNoContent());
        refresh(second.refreshToken(), 401);
    }

    @Test
    void AUTH06_logout_withoutToken_returns401() throws Exception {
        mvc.perform(post("/api/v1/auth/logout"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
    }

    // ===== AUTH-07, AUTH-08 =====

    @Test
    void AUTH07_AUTH08_forgotAndReset_revokesAllSessions() throws Exception {
        TestUser u = createUser("forgot");
        mvc.perform(postJson("/api/v1/auth/forgot-password", Map.of("email", u.email())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.message").value("Nếu email tồn tại, mã đã được gửi"));
        String otp = mail.awaitOtp(u.email(), 2);

        mvc.perform(postJson("/api/v1/auth/forgot-password", Map.of("email", u.email())))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.error.code").value("OTP_RESEND_TOO_SOON"));

        mvc.perform(postJson("/api/v1/auth/reset-password",
                        Map.of("email", u.email(), "otp", otp, "newPassword", "Reset1234")))
                .andExpect(status().isOk());
        refresh(u.refreshToken(), 401);
        login(u.email(), "Reset1234");
    }

    @Test
    void AUTH07_forgot_whenUnknownEmail_returns200() throws Exception {
        String email = uniqueEmail("noforgot");
        mvc.perform(postJson("/api/v1/auth/forgot-password", Map.of("email", email)))
                .andExpect(status().isOk());
        assertThat(mail.countFor(email)).isZero();
    }

    @Test
    void AUTH08_reset_whenWeakPassword_returns400_whenUnknownUser_returnsOtpInvalid() throws Exception {
        mvc.perform(postJson("/api/v1/auth/reset-password",
                        Map.of("email", uniqueEmail("r"), "otp", "123456", "newPassword", "weak")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        mvc.perform(postJson("/api/v1/auth/reset-password",
                        Map.of("email", uniqueEmail("r"), "otp", "123456", "newPassword", "Strong123")))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("OTP_INVALID"));
    }

    // ===== AUTH-09 =====

    @Test
    void AUTH09_changePassword_errorsInOrder() throws Exception {
        TestUser u = createUser("chpw");
        Map<String, Object> req = new HashMap<>(Map.of("currentPassword", "Sai12345", "newPassword", "weak"));
        mvc.perform(authed(putJson("/api/v1/auth/change-password", req), u))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("WRONG_CURRENT_PASSWORD"));
        req.put("currentPassword", PASSWORD);
        mvc.perform(authed(putJson("/api/v1/auth/change-password", req), u))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        req.put("newPassword", PASSWORD);
        mvc.perform(authed(putJson("/api/v1/auth/change-password", req), u))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("SAME_AS_OLD_PASSWORD"));
    }

    @Test
    void AUTH09_changePassword_keepsCurrentSession_revokesOthers() throws Exception {
        TestUser u = createUser("chpw2");
        TestUser other = login(u.email(), PASSWORD);
        mvc.perform(authed(putJson("/api/v1/auth/change-password", Map.of("currentPassword", PASSWORD,
                        "newPassword", "Changed123", "refreshToken", u.refreshToken())), u))
                .andExpect(status().isOk());
        refresh(u.refreshToken(), 200);
        assertThat(refresh(other.refreshToken(), 401).at("/error/code").asText()).isEqualTo("REFRESH_TOKEN_INVALID");
        login(u.email(), "Changed123");
    }

    // ===== AUTH-10 & JWT filter =====

    @Test
    void AUTH10_me_returnsProfile() throws Exception {
        TestUser u = createUser("me");
        mvc.perform(getAs("/api/v1/auth/me", u))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.id").value(u.id()))
                .andExpect(jsonPath("$.data.email").value(u.email()))
                .andExpect(jsonPath("$.data.status").value("ACTIVE"))
                .andExpect(jsonPath("$.data.ratingAvg").value(0))
                .andExpect(jsonPath("$.data.createdAt").value(org.hamcrest.Matchers.endsWith("+07:00")))
                .andExpect(jsonPath("$.data.passwordHash").doesNotExist());
    }

    @Test
    void AUTH10_me_whenNoToken_401_whenBadToken_401_whenExpired_tokenExpired() throws Exception {
        mvc.perform(get("/api/v1/auth/me"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
        mvc.perform(get("/api/v1/auth/me").header(HttpHeaders.AUTHORIZATION, "Bearer abc.def.ghi"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("UNAUTHORIZED"));
        TestUser u = createUser("expired");
        clock.advance(Duration.ofMinutes(15).plusSeconds(1));
        mvc.perform(getAs("/api/v1/auth/me", u))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error.code").value("TOKEN_EXPIRED"));
    }

    @Test
    void AUTH04_adminSeeded_canLogin() throws Exception {
        TestUser admin = loginAdmin();
        mvc.perform(getAs("/api/v1/auth/me", admin))
                .andExpect(jsonPath("$.data.role").value("ADMIN"));
    }

    private JsonNode refresh(String token, int expectedStatus) throws Exception {
        MvcResult r = mvc.perform(postJson("/api/v1/auth/refresh", Map.of("refreshToken", token)))
                .andExpect(status().is(expectedStatus))
                .andReturn();
        return body(r);
    }
}
