package com.techmarket.auth.dto;

import com.techmarket.auth.entity.OtpPurpose;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** Request body của các API /auth/**. */
public final class AuthRequests {

    /** Tối thiểu 8 ký tự, có chữ hoa, chữ thường, số; tối đa 72 do BCrypt (mục 4.3). */
    public static final String PASSWORD_REGEX = "^(?=.*[a-z])(?=.*[A-Z])(?=.*\\d).{8,72}$";
    public static final String PASSWORD_MESSAGE =
            "Mật khẩu 8–72 ký tự, gồm ít nhất 1 chữ hoa, 1 chữ thường và 1 chữ số";
    private static final String OTP_REGEX = "^\\d{6}$";

    private AuthRequests() {
    }

    public record Register(
            @NotBlank @Email(message = "Email không đúng định dạng") @Size(max = 255) String email,
            @NotNull @Pattern(regexp = PASSWORD_REGEX, message = PASSWORD_MESSAGE) String password,
            @NotBlank(message = "Họ tên không được để trống") @Size(max = 100) String fullName) {
    }

    public record VerifyEmail(@NotBlank @Size(max = 255) String email,
                              @NotBlank @Pattern(regexp = OTP_REGEX, message = "Mã gồm 6 chữ số") String otp) {
    }

    public record ResendOtp(@NotBlank @Size(max = 255) String email, @NotNull OtpPurpose purpose) {
    }

    public record Login(@NotBlank @Size(max = 255) String email, @NotBlank @Size(max = 200) String password) {
    }

    /** Body tùy chọn; web dùng cookie, mobile gửi refreshToken trong body. */
    public record Refresh(String refreshToken) {
    }

    public record Logout(String refreshToken, Boolean allDevices) {
    }

    public record ForgotPassword(@NotBlank @Size(max = 255) String email) {
    }

    public record ResetPassword(
            @NotBlank @Size(max = 255) String email,
            @NotBlank @Pattern(regexp = OTP_REGEX, message = "Mã gồm 6 chữ số") String otp,
            @NotNull @Pattern(regexp = PASSWORD_REGEX, message = PASSWORD_MESSAGE) String newPassword) {
    }

    /** newPassword kiểm tra ở service vì thứ tự lỗi: WRONG_CURRENT_PASSWORD trước VALIDATION_ERROR. */
    public record ChangePassword(@NotNull @Size(max = 200) String currentPassword,
                                 @NotNull @Size(max = 200) String newPassword,
                                 String refreshToken) {
    }
}
