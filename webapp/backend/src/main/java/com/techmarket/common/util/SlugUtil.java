package com.techmarket.common.util;

import java.text.Normalizer;
import java.util.Locale;

public final class SlugUtil {

    private SlugUtil() {
    }

    /** "Điện thoại di động" → "dien-thoai-di-dong". */
    public static String slugify(String input) {
        if (input == null) {
            return "";
        }
        String s = input.trim().replace('đ', 'd').replace('Đ', 'D');
        s = Normalizer.normalize(s, Normalizer.Form.NFD).replaceAll("\\p{M}+", "");
        s = s.toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]+", "-").replaceAll("(^-+|-+$)", "");
        return s.length() > 100 ? s.substring(0, 100).replaceAll("-+$", "") : s;
    }

    /** Bỏ dấu tiếng Việt, dùng cho so khớp không dấu ở phía Java. */
    public static String unaccent(String input) {
        if (input == null) {
            return null;
        }
        String s = input.replace('đ', 'd').replace('Đ', 'D');
        return Normalizer.normalize(s, Normalizer.Form.NFD).replaceAll("\\p{M}+", "");
    }

    /** Escape ký tự đặc biệt của LIKE. */
    public static String likeEscape(String q) {
        return q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_");
    }
}
