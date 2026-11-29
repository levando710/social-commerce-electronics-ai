package com.techmarket.common.db;

/**
 * Mẫu LIKE không dấu "chứa chuỗi tìm". Phải bỏ dấu TRƯỚC rồi mới escape, ngay trong SQL: unaccent đổi cả ký tự
 * toàn chiều rộng (％ ＿ ＼) thành % _ \, nên escape từ trước ở Java sẽ để lọt ký tự đại diện.
 */
public final class LikeSql {

    private LikeSql() {
    }

    /** Biểu thức đặt sau ILIKE; tham số {@code param} (ví dụ ":q") nhận chuỗi tìm gốc, chưa escape. */
    public static String unaccentContains(String param) {
        return " ('%' || replace(replace(replace(unaccent_immutable(" + param
                + "), '\\', '\\\\'), '%', '\\%'), '_', '\\_') || '%') ";
    }
}
