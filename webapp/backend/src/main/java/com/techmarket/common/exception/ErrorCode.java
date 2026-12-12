package com.techmarket.common.exception;

import org.springframework.http.HttpStatus;

public enum ErrorCode {
    // 400
    VALIDATION_ERROR(HttpStatus.BAD_REQUEST, "Dữ liệu không hợp lệ"),
    OTP_INVALID(HttpStatus.BAD_REQUEST, "Mã xác thực không đúng"),
    OTP_EXPIRED(HttpStatus.BAD_REQUEST, "Mã xác thực đã hết hạn"),
    WRONG_CURRENT_PASSWORD(HttpStatus.BAD_REQUEST, "Mật khẩu hiện tại không đúng"),
    SAME_AS_OLD_PASSWORD(HttpStatus.BAD_REQUEST, "Mật khẩu mới phải khác mật khẩu cũ"),
    TOO_MANY_FILES(HttpStatus.BAD_REQUEST, "Số lượng ảnh vượt quá giới hạn"),
    INVALID_IMAGE_URL(HttpStatus.BAD_REQUEST, "Đường dẫn ảnh không hợp lệ"),
    INVALID_IMAGE_COUNT(HttpStatus.BAD_REQUEST, "Bài đăng phải có từ 1 đến 10 ảnh"),
    TOO_MANY_IMAGES(HttpStatus.BAD_REQUEST, "Báo cáo chỉ được đính kèm tối đa 2 ảnh"),
    CANNOT_FOLLOW_SELF(HttpStatus.BAD_REQUEST, "Không thể tự theo dõi chính mình"),
    CANNOT_BLOCK_SELF(HttpStatus.BAD_REQUEST, "Không thể tự chặn chính mình"),
    CANNOT_RATE_SELF(HttpStatus.BAD_REQUEST, "Không thể tự đánh giá chính mình"),
    INVALID_STARS(HttpStatus.BAD_REQUEST, "Số sao phải từ 1 đến 5"),
    CANNOT_REPORT_SELF(HttpStatus.BAD_REQUEST, "Không thể báo cáo chính mình"),
    CANNOT_CHAT_SELF(HttpStatus.BAD_REQUEST, "Không thể nhắn tin cho chính mình"),
    REPLY_DEPTH_EXCEEDED(HttpStatus.BAD_REQUEST, "Chỉ được trả lời 1 cấp"),
    NOT_ALLOWED_IN_GROUP(HttpStatus.BAD_REQUEST, "Bài trong nhóm hiển thị theo quyền của nhóm"),
    INVALID_PRICE_RANGE(HttpStatus.BAD_REQUEST, "Khoảng giá không hợp lệ"),
    MODEL_MISMATCH(HttpStatus.BAD_REQUEST, "Model không thuộc thương hiệu/danh mục đã chọn"),
    CONFIRMATION_REQUIRED(HttpStatus.BAD_REQUEST, "Cần xác nhận khi chuyển nhóm riêng tư sang công khai"),
    CANNOT_CHANGE_OWNER(HttpStatus.BAD_REQUEST, "Không thể thay đổi vai trò của chủ nhóm"),
    NEW_OWNER_MUST_BE_ADMIN(HttpStatus.BAD_REQUEST, "Chủ nhóm mới phải là quản trị viên nhóm"),
    OWNER_MUST_TRANSFER_FIRST(HttpStatus.BAD_REQUEST, "Chủ nhóm phải chuyển quyền sở hữu trước khi rời nhóm"),
    CANNOT_LOCK_ADMIN(HttpStatus.BAD_REQUEST, "Không thể khóa tài khoản quản trị viên"),
    ACTION_NOT_VALID_FOR_TARGET(HttpStatus.BAD_REQUEST, "Hành động không phù hợp với đối tượng bị báo cáo"),

    // 401
    UNAUTHORIZED(HttpStatus.UNAUTHORIZED, "Bạn cần đăng nhập"),
    TOKEN_EXPIRED(HttpStatus.UNAUTHORIZED, "Phiên đăng nhập đã hết hạn"),
    INVALID_CREDENTIALS(HttpStatus.UNAUTHORIZED, "Email hoặc mật khẩu không đúng"),
    REFRESH_TOKEN_INVALID(HttpStatus.UNAUTHORIZED, "Phiên không hợp lệ"),
    REFRESH_TOKEN_EXPIRED(HttpStatus.UNAUTHORIZED, "Phiên đã hết hạn, vui lòng đăng nhập lại"),
    REFRESH_TOKEN_REUSED(HttpStatus.UNAUTHORIZED, "Phát hiện phiên bất thường, vui lòng đăng nhập lại"),

    // 403
    FORBIDDEN(HttpStatus.FORBIDDEN, "Bạn không có quyền thực hiện thao tác này"),
    ACCOUNT_LOCKED(HttpStatus.FORBIDDEN, "Tài khoản đã bị khóa"),
    ACCOUNT_NOT_VERIFIED(HttpStatus.FORBIDDEN, "Tài khoản chưa xác thực email"),
    BLOCKED_RELATIONSHIP(HttpStatus.FORBIDDEN, "Không thể thực hiện do quan hệ chặn"),
    NOT_POST_OWNER(HttpStatus.FORBIDDEN, "Bạn không phải chủ bài đăng"),
    NOT_COMMENT_OWNER(HttpStatus.FORBIDDEN, "Bạn không phải tác giả bình luận"),
    NOT_GROUP_MEMBER(HttpStatus.FORBIDDEN, "Bạn không phải thành viên nhóm"),
    NOT_GROUP_ADMIN(HttpStatus.FORBIDDEN, "Bạn không phải quản trị viên nhóm"),
    NOT_GROUP_OWNER(HttpStatus.FORBIDDEN, "Chỉ chủ nhóm được thực hiện"),
    ONLY_OWNER_CAN_DEMOTE(HttpStatus.FORBIDDEN, "Chỉ chủ nhóm được gỡ quản trị viên"),
    CANNOT_REMOVE_ADMIN(HttpStatus.FORBIDDEN, "Không thể xóa/cấm quản trị viên hoặc chủ nhóm"),
    BANNED_FROM_GROUP(HttpStatus.FORBIDDEN, "Bạn đã bị cấm khỏi nhóm này"),
    PRIVATE_GROUP(HttpStatus.FORBIDDEN, "Nhóm riêng tư, chỉ thành viên được xem"),
    GROUP_LOCKED(HttpStatus.FORBIDDEN, "Nhóm đã bị khóa"),
    NOT_PARTICIPANT(HttpStatus.FORBIDDEN, "Bạn không thuộc hội thoại này"),
    RATING_NOT_ALLOWED(HttpStatus.FORBIDDEN, "Bạn chỉ có thể đánh giá người đã từng trao đổi tin nhắn với mình"),

    // 404
    NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy tài nguyên"),
    USER_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy người dùng"),
    POST_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy bài đăng"),
    COMMENT_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy bình luận"),
    GROUP_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy nhóm"),
    CONVERSATION_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy hội thoại"),
    REPORT_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy báo cáo"),
    TARGET_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy đối tượng bị báo cáo"),
    REQUEST_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy yêu cầu tham gia"),
    RATING_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy đánh giá"),
    CATEGORY_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy danh mục"),
    BRAND_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy thương hiệu"),
    MODEL_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy model"),
    NOTIFICATION_NOT_FOUND(HttpStatus.NOT_FOUND, "Không tìm thấy thông báo"),
    NOT_FOLLOWING(HttpStatus.NOT_FOUND, "Bạn chưa theo dõi người dùng này"),
    NOT_BLOCKED(HttpStatus.NOT_FOUND, "Bạn chưa chặn người dùng này"),
    NOT_BANNED(HttpStatus.NOT_FOUND, "Người dùng chưa bị cấm khỏi nhóm"),

    // 409
    EMAIL_EXISTS(HttpStatus.CONFLICT, "Email đã được sử dụng"),
    ALREADY_VERIFIED(HttpStatus.CONFLICT, "Tài khoản đã được xác thực"),
    ALREADY_FOLLOWING(HttpStatus.CONFLICT, "Bạn đã theo dõi người dùng này"),
    ALREADY_SAVED(HttpStatus.CONFLICT, "Bạn đã lưu bài đăng này"),
    ALREADY_BLOCKED(HttpStatus.CONFLICT, "Bạn đã chặn người dùng này"),
    ALREADY_MEMBER(HttpStatus.CONFLICT, "Bạn đã là thành viên nhóm"),
    ALREADY_BANNED(HttpStatus.CONFLICT, "Người dùng đã bị cấm khỏi nhóm"),
    REQUEST_ALREADY_PENDING(HttpStatus.CONFLICT, "Yêu cầu tham gia đang chờ duyệt"),
    REQUEST_ALREADY_HANDLED(HttpStatus.CONFLICT, "Yêu cầu tham gia đã được xử lý"),
    REPORT_ALREADY_PENDING(HttpStatus.CONFLICT, "Bạn đã báo cáo đối tượng này và đang chờ xử lý"),
    REPORT_ALREADY_HANDLED(HttpStatus.CONFLICT, "Báo cáo đã được xử lý"),
    POST_REMOVED_BY_ADMIN(HttpStatus.CONFLICT, "Bài đã bị quản trị viên gỡ"),
    DUPLICATE_NAME(HttpStatus.CONFLICT, "Tên đã tồn tại"),
    IN_USE_BY_POSTS(HttpStatus.CONFLICT, "Đang được bài đăng sử dụng, chỉ có thể ẩn"),
    HAS_DEPENDENCIES(HttpStatus.CONFLICT, "Còn dữ liệu phụ thuộc, không thể xóa"),

    // 413, 415
    FILE_TOO_LARGE(HttpStatus.PAYLOAD_TOO_LARGE, "Ảnh vượt quá 5 MB"),
    METHOD_NOT_ALLOWED(HttpStatus.METHOD_NOT_ALLOWED, "Phương thức HTTP không được hỗ trợ"),
    UNSUPPORTED_FILE_TYPE(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Chỉ hỗ trợ jpg, png, webp"),

    // 429
    OTP_TOO_MANY_ATTEMPTS(HttpStatus.TOO_MANY_REQUESTS, "Nhập sai quá số lần cho phép, vui lòng yêu cầu mã mới"),
    OTP_RESEND_TOO_SOON(HttpStatus.TOO_MANY_REQUESTS, "Vui lòng chờ trước khi gửi lại mã"),
    LOGIN_TEMPORARILY_LOCKED(HttpStatus.TOO_MANY_REQUESTS, "Đăng nhập tạm khóa do nhập sai nhiều lần"),
    TOO_MANY_REQUESTS(HttpStatus.TOO_MANY_REQUESTS, "Bạn thao tác quá nhanh, vui lòng thử lại sau"),

    // 500
    INTERNAL_ERROR(HttpStatus.INTERNAL_SERVER_ERROR, "Đã có lỗi xảy ra"),

    // 503
    AI_UNAVAILABLE(HttpStatus.SERVICE_UNAVAILABLE, "Dịch vụ AI hiện không khả dụng"),
    STORAGE_UNAVAILABLE(HttpStatus.SERVICE_UNAVAILABLE, "Chưa lưu được ảnh, vui lòng thử lại");

    private final HttpStatus status;
    private final String message;

    ErrorCode(HttpStatus status, String message) {
        this.status = status;
        this.message = message;
    }

    public HttpStatus status() {
        return status;
    }

    public String message() {
        return message;
    }
}
