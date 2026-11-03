package com.techmarket.auth.service;

import com.techmarket.auth.entity.OtpPurpose;

/** Phát sau khi tạo OTP; email được gửi sau commit. Không log trường code. */
public record OtpIssuedEvent(String email, String fullName, OtpPurpose purpose, String code, long ttlMinutes) {

    @Override
    public String toString() {
        return "OtpIssuedEvent[purpose=" + purpose + "]";
    }
}
