package com.techmarket.common.exception;

import com.techmarket.common.api.ApiError;
import org.springframework.http.HttpStatus;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class BusinessException extends RuntimeException {

    private final ErrorCode code;
    private final Map<String, Object> extra;
    private final List<ApiError.FieldErrorDetail> details;
    private HttpStatus statusOverride;

    public BusinessException(ErrorCode code) {
        this(code, Map.of(), List.of());
    }

    public BusinessException(ErrorCode code, Map<String, Object> extra) {
        this(code, extra, List.of());
    }

    public BusinessException(ErrorCode code, Map<String, Object> extra, List<ApiError.FieldErrorDetail> details) {
        super(code.name(), null, false, false);
        this.code = code;
        this.extra = extra == null ? Map.of() : new LinkedHashMap<>(extra);
        this.details = details == null ? List.of() : details;
    }

    public static BusinessException validation(String field, String message) {
        return new BusinessException(ErrorCode.VALIDATION_ERROR, Map.of(),
                List.of(new ApiError.FieldErrorDetail(field, message)));
    }

    public static BusinessException retryAfter(ErrorCode code, long seconds) {
        return new BusinessException(code, Map.of("retryAfter", Math.max(1, seconds)));
    }

    /** Cùng mã lỗi nhưng HTTP status khác catalog, khi đặc tả nghiệp vụ quy định riêng (vd 404 NOT_GROUP_MEMBER). */
    public static BusinessException withStatus(ErrorCode code, HttpStatus status) {
        BusinessException ex = new BusinessException(code);
        ex.statusOverride = status;
        return ex;
    }

    public ErrorCode getCode() {
        return code;
    }

    public HttpStatus getStatus() {
        return statusOverride != null ? statusOverride : code.status();
    }

    public Map<String, Object> getExtra() {
        return extra;
    }

    public List<ApiError.FieldErrorDetail> getDetails() {
        return details;
    }

    public ApiError toApiError() {
        return new ApiError(code.name(), code.message(), details, extra);
    }
}
