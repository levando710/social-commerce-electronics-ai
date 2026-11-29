package com.techmarket.feed.service;

import com.techmarket.common.util.CursorCodec;

import java.util.Arrays;
import java.util.List;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Cursor của bảng tin trang chủ: Base64URL("millis_sortId[|r=&lt;id&gt;&lt;mã&gt;,…][|x=&lt;id&gt;,…]").
 * r = bài gợi ý chưa chèn, x = bài đã chèn cần bỏ qua. Không có r và x thì giống hệt cursor thường.
 * Nội dung do client gửi lên: r chỉ được dùng sau khi kiểm tra lại quyền xem, x chỉ làm ẩn bài với chính họ.
 */
public record FeedCursor(CursorCodec.Cursor position, List<FeedBlender.Entry> queue, List<Long> excluded) {

    public static final int MAX_ENTRIES = 2 * FeedBlender.QUEUE_PER_SOURCE;
    private static final String QUEUE = "r=";
    private static final String EXCLUDED = "x=";

    public static String encode(CursorCodec.Cursor position, List<FeedBlender.Entry> queue, List<Long> excluded) {
        StringBuilder raw = new StringBuilder(CursorCodec.raw(position.createdAt(), position.id()));
        if (!queue.isEmpty()) {
            raw.append('|').append(QUEUE).append(queue.stream()
                    .map(e -> e.postId() + String.valueOf(e.basis().code())).collect(Collectors.joining(",")));
        }
        if (!excluded.isEmpty()) {
            raw.append('|').append(EXCLUDED)
                    .append(excluded.stream().map(String::valueOf).collect(Collectors.joining(",")));
        }
        return CursorCodec.pack(raw.toString());
    }

    /** Trả null nếu cursor rỗng; sai định dạng → 400 VALIDATION_ERROR. */
    public static FeedCursor decode(String cursor) {
        if (cursor == null || cursor.isBlank()) {
            return null;
        }
        try {
            String[] parts = CursorCodec.unpack(cursor).split("\\|", -1);
            CursorCodec.Cursor position = CursorCodec.parse(parts[0]);
            int next = 1;
            List<FeedBlender.Entry> queue = List.of();
            if (next < parts.length && parts[next].startsWith(QUEUE)) {
                queue = list(parts[next++].substring(QUEUE.length()), FeedCursor::entry);
            }
            List<Long> excluded = List.of();
            if (next < parts.length && parts[next].startsWith(EXCLUDED)) {
                excluded = list(parts[next++].substring(EXCLUDED.length()), FeedCursor::postId);
            }
            if (next != parts.length) {
                throw new IllegalArgumentException();
            }
            return new FeedCursor(position, queue, excluded);
        } catch (IllegalArgumentException e) {
            throw CursorCodec.invalid();
        }
    }

    private static <T> List<T> list(String text, Function<String, T> parser) {
        String[] values = text.split(",", -1);
        if (values.length > MAX_ENTRIES) {
            throw new IllegalArgumentException();
        }
        return Arrays.stream(values).map(parser).toList();
    }

    private static FeedBlender.Entry entry(String text) {
        FeedBlender.Basis basis = text.isEmpty() ? null : FeedBlender.Basis.ofCode(text.charAt(text.length() - 1));
        if (basis == null) {
            throw new IllegalArgumentException();
        }
        return new FeedBlender.Entry(postId(text.substring(0, text.length() - 1)), basis);
    }

    private static long postId(String text) {
        long id = Long.parseLong(text);
        if (id <= 0) {
            throw new IllegalArgumentException();
        }
        return id;
    }
}
