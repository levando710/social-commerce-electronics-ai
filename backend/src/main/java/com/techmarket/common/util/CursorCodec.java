package com.techmarket.common.util;

import com.techmarket.common.exception.BusinessException;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;

/** Cursor = Base64URL("&lt;createdAtEpochMillis&gt;_&lt;id&gt;"), sắp xếp created_at DESC, id DESC. */
public final class CursorCodec {

    private CursorCodec() {
    }

    public record Cursor(Instant createdAt, long id) {
    }

    public static String encode(Instant createdAt, long id) {
        String raw = createdAt.toEpochMilli() + "_" + id;
        return Base64.getUrlEncoder().withoutPadding().encodeToString(raw.getBytes(StandardCharsets.UTF_8));
    }

    /** Trả null nếu cursor rỗng; sai định dạng → 400 VALIDATION_ERROR. */
    public static Cursor decode(String cursor) {
        if (cursor == null || cursor.isBlank()) {
            return null;
        }
        try {
            String raw = new String(Base64.getUrlDecoder().decode(cursor.trim()), StandardCharsets.UTF_8);
            int i = raw.indexOf('_');
            if (i <= 0) {
                throw new IllegalArgumentException();
            }
            long millis = Long.parseLong(raw.substring(0, i));
            long id = Long.parseLong(raw.substring(i + 1));
            return new Cursor(Instant.ofEpochMilli(millis), id);
        } catch (IllegalArgumentException e) {
            throw BusinessException.validation("cursor", "Cursor không hợp lệ");
        }
    }
}
