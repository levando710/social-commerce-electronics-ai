package com.techmarket.common.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.techmarket.common.api.ApiError;
import com.techmarket.common.api.ErrorResponse;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Map;

/** Ghi lỗi theo format chung từ tầng filter (ngoài phạm vi @RestControllerAdvice). */
@Component
public class ErrorResponseWriter {

    private final ObjectMapper mapper;

    public ErrorResponseWriter(ObjectMapper mapper) {
        this.mapper = mapper;
    }

    public void write(HttpServletResponse response, ErrorCode code) throws IOException {
        write(response, new BusinessException(code));
    }

    public void write(HttpServletResponse response, BusinessException ex) throws IOException {
        if (response.isCommitted()) {
            return;
        }
        ErrorCode code = ex.getCode();
        Map<String, Object> extra = ex.getExtra();
        response.setStatus(ex.getStatus().value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding(StandardCharsets.UTF_8.name());
        if (extra.get("retryAfter") != null) {
            response.setHeader(HttpHeaders.RETRY_AFTER, String.valueOf(extra.get("retryAfter")));
        }
        ApiError error = new ApiError(code.name(), code.message(), ex.getDetails(), extra);
        mapper.writeValue(response.getOutputStream(), ErrorResponse.of(error));
    }
}
