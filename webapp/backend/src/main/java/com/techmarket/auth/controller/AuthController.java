package com.techmarket.auth.controller;

import com.techmarket.auth.dto.AuthRequests;
import com.techmarket.auth.dto.AuthResponses;
import com.techmarket.auth.service.AuthService;
import com.techmarket.auth.service.TokenService;
import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.config.AppProperties;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import com.techmarket.common.web.ClientInfo;
import com.techmarket.user.dto.UserProfileResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseCookie;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CookieValue;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.time.Duration;

@Tag(name = "Auth")
@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {

    private static final String COOKIE_PATH = "/api/v1/auth";

    private final AuthService authService;
    private final TokenService tokenService;
    private final ClientInfo clientInfo;
    private final AppProperties.Cookie cookieCfg;

    public AuthController(AuthService authService, TokenService tokenService, ClientInfo clientInfo,
                          AppProperties props) {
        this.authService = authService;
        this.tokenService = tokenService;
        this.clientInfo = clientInfo;
        this.cookieCfg = props.cookie();
    }

    @Operation(summary = "AUTH-01 Đăng ký", description = "409 EMAIL_EXISTS, 429 OTP_RESEND_TOO_SOON")
    @PostMapping("/register")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<AuthResponses.Registered> register(@Valid @RequestBody AuthRequests.Register req) {
        return ApiResponse.ok(authService.register(req));
    }

    @Operation(summary = "AUTH-02 Xác thực email",
            description = "400 OTP_INVALID/OTP_EXPIRED, 409 ALREADY_VERIFIED, 429 OTP_TOO_MANY_ATTEMPTS")
    @PostMapping("/verify-email")
    public ApiResponse<AuthResponses.Tokens> verifyEmail(@Valid @RequestBody AuthRequests.VerifyEmail req,
                                                         HttpServletRequest request, HttpServletResponse response) {
        return ApiResponse.ok(tokens(authService.verifyEmail(req, meta(request)), response));
    }

    @Operation(summary = "AUTH-03 Gửi lại OTP", description = "429 OTP_RESEND_TOO_SOON")
    @PostMapping("/resend-otp")
    public ApiResponse<AuthResponses.OtpSent> resendOtp(@Valid @RequestBody AuthRequests.ResendOtp req) {
        return ApiResponse.ok(authService.resendOtp(req));
    }

    @Operation(summary = "AUTH-04 Đăng nhập", description = "401 INVALID_CREDENTIALS, 403 ACCOUNT_NOT_VERIFIED/"
            + "ACCOUNT_LOCKED, 429 LOGIN_TEMPORARILY_LOCKED")
    @PostMapping("/login")
    public ApiResponse<AuthResponses.Tokens> login(@Valid @RequestBody AuthRequests.Login req,
                                                   HttpServletRequest request, HttpServletResponse response) {
        return ApiResponse.ok(tokens(authService.login(req, meta(request)), response));
    }

    @Operation(summary = "AUTH-05 Làm mới token", description = "Cookie được ưu tiên hơn body. 401 REFRESH_TOKEN_"
            + "INVALID/EXPIRED/REUSED, 403 ACCOUNT_LOCKED")
    @PostMapping("/refresh")
    public ApiResponse<AuthResponses.Refreshed> refresh(
            @CookieValue(name = "${app.cookie.refresh-name}", required = false) String cookie,
            @RequestBody(required = false) AuthRequests.Refresh body,
            HttpServletRequest request, HttpServletResponse response) {
        String raw = pick(cookie, body == null ? null : body.refreshToken());
        TokenService.IssuedTokens issued = tokenService.refresh(raw, meta(request));
        setCookie(response, issued.refreshToken(), tokenService.refreshTtlSeconds());
        return ApiResponse.ok(new AuthResponses.Refreshed(issued.accessToken(), issued.refreshToken(),
                issued.expiresIn()));
    }

    @Operation(summary = "AUTH-06 Đăng xuất")
    @PostMapping("/logout")
    public ResponseEntity<Void> logout(@CurrentUser AuthUser user,
                                       @CookieValue(name = "${app.cookie.refresh-name}", required = false) String cookie,
                                       @RequestBody(required = false) AuthRequests.Logout body,
                                       HttpServletResponse response) {
        boolean all = body != null && Boolean.TRUE.equals(body.allDevices());
        authService.logout(user.id(), pick(cookie, body == null ? null : body.refreshToken()), all);
        setCookie(response, "", 0);
        return ResponseEntity.noContent().build();
    }

    @Operation(summary = "AUTH-07 Quên mật khẩu", description = "429 OTP_RESEND_TOO_SOON")
    @PostMapping("/forgot-password")
    public ApiResponse<AuthResponses.Message> forgotPassword(@Valid @RequestBody AuthRequests.ForgotPassword req) {
        authService.forgotPassword(req);
        return ApiResponse.ok(new AuthResponses.Message("Nếu email tồn tại, mã đã được gửi"));
    }

    @Operation(summary = "AUTH-08 Đặt lại mật khẩu", description = "400 OTP_INVALID/OTP_EXPIRED, "
            + "429 OTP_TOO_MANY_ATTEMPTS")
    @PostMapping("/reset-password")
    public ApiResponse<AuthResponses.Message> resetPassword(@Valid @RequestBody AuthRequests.ResetPassword req) {
        authService.resetPassword(req);
        return ApiResponse.ok(new AuthResponses.Message("Đặt lại mật khẩu thành công"));
    }

    @Operation(summary = "AUTH-09 Đổi mật khẩu", description = "400 WRONG_CURRENT_PASSWORD/VALIDATION_ERROR/"
            + "SAME_AS_OLD_PASSWORD")
    @PutMapping("/change-password")
    public ApiResponse<AuthResponses.Message> changePassword(
            @CurrentUser AuthUser user,
            @CookieValue(name = "${app.cookie.refresh-name}", required = false) String cookie,
            @Valid @RequestBody AuthRequests.ChangePassword req) {
        authService.changePassword(user.id(), req, pick(cookie, req.refreshToken()));
        return ApiResponse.ok(new AuthResponses.Message("Đổi mật khẩu thành công"));
    }

    @Operation(summary = "AUTH-10 Thông tin tài khoản hiện tại")
    @GetMapping("/me")
    public ApiResponse<UserProfileResponse> me(@CurrentUser AuthUser user) {
        return ApiResponse.ok(authService.me(user.id()));
    }

    private AuthResponses.Tokens tokens(TokenService.IssuedTokens issued, HttpServletResponse response) {
        setCookie(response, issued.refreshToken(), tokenService.refreshTtlSeconds());
        return new AuthResponses.Tokens(issued.accessToken(), issued.refreshToken(), "Bearer", issued.expiresIn(),
                AuthResponses.TokenUser.from(issued.user()));
    }

    private void setCookie(HttpServletResponse response, String value, long maxAgeSeconds) {
        ResponseCookie cookie = ResponseCookie.from(cookieCfg.refreshName(), value)
                .httpOnly(true)
                .secure(cookieCfg.secure())
                .sameSite("Strict")
                .path(COOKIE_PATH)
                .maxAge(Duration.ofSeconds(maxAgeSeconds))
                .build();
        response.addHeader(HttpHeaders.SET_COOKIE, cookie.toString());
    }

    private TokenService.ClientMeta meta(HttpServletRequest request) {
        return new TokenService.ClientMeta(clientInfo.ip(request), clientInfo.userAgent(request));
    }

    /** Có cookie thì dùng cookie, bỏ qua body (mục 4.2). */
    private static String pick(String cookie, String body) {
        return cookie != null && !cookie.isBlank() ? cookie : body;
    }
}
