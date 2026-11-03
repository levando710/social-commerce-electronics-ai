package com.techmarket.common.api;

/** Wrapper cho response lỗi: { success: false, error: {...} }. */
public record ErrorResponse(boolean success, ApiError error) {

    public static ErrorResponse of(ApiError error) {
        return new ErrorResponse(false, error);
    }
}
