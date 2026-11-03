package com.techmarket.common.api;

import com.fasterxml.jackson.annotation.JsonAnyGetter;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonPropertyOrder;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@JsonPropertyOrder({"code", "message", "details"})
public class ApiError {

    private final String code;
    private final String message;
    private final List<FieldErrorDetail> details;
    private final Map<String, Object> extra;

    public ApiError(String code, String message, List<FieldErrorDetail> details, Map<String, Object> extra) {
        this.code = code;
        this.message = message;
        this.details = details == null || details.isEmpty() ? null : details;
        this.extra = extra == null ? Map.of() : new LinkedHashMap<>(extra);
    }

    public String getCode() {
        return code;
    }

    public String getMessage() {
        return message;
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public List<FieldErrorDetail> getDetails() {
        return details;
    }

    /** Trường ngữ cảnh bổ sung, ví dụ retryAfter, reason, lockedUntil. */
    @JsonAnyGetter
    public Map<String, Object> getExtra() {
        return extra;
    }

    public record FieldErrorDetail(String field, String message) {
    }
}
