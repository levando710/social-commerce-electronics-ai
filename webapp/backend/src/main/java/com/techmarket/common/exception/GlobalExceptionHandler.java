package com.techmarket.common.exception;

import com.techmarket.common.api.ApiError;
import com.techmarket.common.api.ErrorResponse;
import jakarta.validation.ConstraintViolationException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.authorization.AuthorizationDeniedException;
import org.springframework.validation.BindException;
import org.springframework.web.HttpMediaTypeNotSupportedException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MissingRequestCookieException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.HandlerMethodValidationException;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.web.multipart.MaxUploadSizeExceededException;
import org.springframework.web.multipart.MultipartException;
import org.springframework.web.multipart.support.MissingServletRequestPartException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.util.List;
import java.util.Map;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

    /** Tên constraint DB → mã lỗi nghiệp vụ, dùng khi tranh chấp đồng thời lọt qua kiểm tra ở service. */
    private static final Map<String, ErrorCode> CONSTRAINTS = Map.ofEntries(
            Map.entry("uq_users_email", ErrorCode.EMAIL_EXISTS),
            Map.entry("uq_categories_parent_name", ErrorCode.DUPLICATE_NAME),
            Map.entry("categories_slug_key", ErrorCode.DUPLICATE_NAME),
            Map.entry("uq_brands_name", ErrorCode.DUPLICATE_NAME),
            Map.entry("uq_models_brand_name", ErrorCode.DUPLICATE_NAME),
            Map.entry("uq_reports_pending", ErrorCode.REPORT_ALREADY_PENDING),
            Map.entry("uq_join_request_pending", ErrorCode.REQUEST_ALREADY_PENDING),
            Map.entry("follows_pkey", ErrorCode.ALREADY_FOLLOWING),
            Map.entry("user_blocks_pkey", ErrorCode.ALREADY_BLOCKED),
            Map.entry("saved_posts_pkey", ErrorCode.ALREADY_SAVED),
            Map.entry("group_members_pkey", ErrorCode.ALREADY_MEMBER),
            Map.entry("group_bans_pkey", ErrorCode.ALREADY_BANNED));

    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<ErrorResponse> handleBusiness(BusinessException ex) {
        ResponseEntity.BodyBuilder builder = ResponseEntity.status(ex.getStatus());
        if (ex.getCode() == ErrorCode.AI_UNAVAILABLE) {
            builder.contentType(MediaType.APPLICATION_JSON);
        }
        Object retryAfter = ex.getExtra().get("retryAfter");
        if (retryAfter != null) {
            builder.header(HttpHeaders.RETRY_AFTER, String.valueOf(retryAfter));
        }
        return builder.body(ErrorResponse.of(ex.toApiError()));
    }

    @ExceptionHandler(org.springframework.web.bind.MethodArgumentNotValidException.class)
    public ResponseEntity<ErrorResponse> handleInvalid(org.springframework.web.bind.MethodArgumentNotValidException ex) {
        return validation(fieldErrors(ex));
    }

    @ExceptionHandler(BindException.class)
    public ResponseEntity<ErrorResponse> handleBind(BindException ex) {
        return validation(fieldErrors(ex));
    }

    @ExceptionHandler(ConstraintViolationException.class)
    public ResponseEntity<ErrorResponse> handleConstraint(ConstraintViolationException ex) {
        List<ApiError.FieldErrorDetail> details = ex.getConstraintViolations().stream()
                .map(v -> new ApiError.FieldErrorDetail(lastNode(v.getPropertyPath().toString()), v.getMessage()))
                .toList();
        return validation(details);
    }

    @ExceptionHandler(HandlerMethodValidationException.class)
    public ResponseEntity<ErrorResponse> handleMethodValidation(HandlerMethodValidationException ex) {
        List<ApiError.FieldErrorDetail> details = ex.getParameterValidationResults().stream()
                .flatMap(r -> r.getResolvableErrors().stream()
                        .map(e -> new ApiError.FieldErrorDetail(r.getMethodParameter().getParameterName(),
                                e.getDefaultMessage())))
                .toList();
        return validation(details);
    }

    @ExceptionHandler({HttpMessageNotReadableException.class, MethodArgumentTypeMismatchException.class,
            MissingServletRequestParameterException.class, MissingServletRequestPartException.class,
            MissingRequestCookieException.class})
    public ResponseEntity<ErrorResponse> handleBadInput(Exception ex) {
        String field = null;
        if (ex instanceof MethodArgumentTypeMismatchException m) {
            field = m.getName();
        } else if (ex instanceof MissingServletRequestParameterException m) {
            field = m.getParameterName();
        } else if (ex instanceof MissingServletRequestPartException m) {
            field = m.getRequestPartName();
        }
        List<ApiError.FieldErrorDetail> details = field == null ? List.of()
                : List.of(new ApiError.FieldErrorDetail(field, "Giá trị không hợp lệ"));
        return validation(details);
    }

    @ExceptionHandler(MaxUploadSizeExceededException.class)
    public ResponseEntity<ErrorResponse> handleTooLarge(MaxUploadSizeExceededException ex) {
        return build(ErrorCode.FILE_TOO_LARGE, null, null);
    }

    @ExceptionHandler(MultipartException.class)
    public ResponseEntity<ErrorResponse> handleMultipart(MultipartException ex) {
        if (ex.getCause() != null && ex.getCause().getMessage() != null
                && ex.getCause().getMessage().toLowerCase().contains("size")) {
            return build(ErrorCode.FILE_TOO_LARGE, null, null);
        }
        return validation(List.of());
    }

    @ExceptionHandler({AccessDeniedException.class, AuthorizationDeniedException.class})
    public ResponseEntity<ErrorResponse> handleDenied(Exception ex) {
        return build(ErrorCode.FORBIDDEN, null, null);
    }

    @ExceptionHandler(NoResourceFoundException.class)
    public ResponseEntity<ErrorResponse> handleNoResource(NoResourceFoundException ex) {
        return build(ErrorCode.NOT_FOUND, null, null);
    }

    @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
    public ResponseEntity<ErrorResponse> handleMethod(HttpRequestMethodNotSupportedException ex) {
        ErrorCode code = ErrorCode.METHOD_NOT_ALLOWED;
        ResponseEntity.BodyBuilder builder = ResponseEntity.status(code.status());
        if (ex.getSupportedHttpMethods() != null) {
            builder.allow(ex.getSupportedHttpMethods().toArray(HttpMethod[]::new));
        }
        return builder.body(ErrorResponse.of(new ApiError(code.name(), code.message(), null, null)));
    }

    @ExceptionHandler(HttpMediaTypeNotSupportedException.class)
    public ResponseEntity<ErrorResponse> handleMediaType(HttpMediaTypeNotSupportedException ex) {
        return validation(List.of());
    }

    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ErrorResponse> handleIntegrity(DataIntegrityViolationException ex) {
        String msg = String.valueOf(ex.getMostSpecificCause().getMessage());
        for (Map.Entry<String, ErrorCode> e : CONSTRAINTS.entrySet()) {
            if (msg.contains("\"" + e.getKey() + "\"")) {
                return build(e.getValue(), null, null);
            }
        }
        log.error("Vi phạm ràng buộc dữ liệu chưa được map", ex);
        return build(ErrorCode.INTERNAL_ERROR, null, null);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleOther(Exception ex) {
        log.error("Lỗi không mong đợi", ex);
        return build(ErrorCode.INTERNAL_ERROR, null, null);
    }

    private ResponseEntity<ErrorResponse> validation(List<ApiError.FieldErrorDetail> details) {
        ErrorCode code = ErrorCode.VALIDATION_ERROR;
        return build(code, new ApiError(code.name(), code.message(), details, null), null);
    }

    private ResponseEntity<ErrorResponse> build(ErrorCode code, ApiError error, Object retryAfter) {
        ApiError body = error != null ? error : new ApiError(code.name(), code.message(), null, null);
        ResponseEntity.BodyBuilder builder = ResponseEntity.status(code.status());
        if (retryAfter != null) {
            builder.header(HttpHeaders.RETRY_AFTER, String.valueOf(retryAfter));
        }
        return builder.body(ErrorResponse.of(body));
    }

    private static List<ApiError.FieldErrorDetail> fieldErrors(BindException ex) {
        return ex.getBindingResult().getFieldErrors().stream()
                .map(f -> new ApiError.FieldErrorDetail(f.getField(), f.getDefaultMessage()))
                .toList();
    }

    private static String lastNode(String path) {
        int i = path.lastIndexOf('.');
        return i >= 0 ? path.substring(i + 1) : path;
    }
}
