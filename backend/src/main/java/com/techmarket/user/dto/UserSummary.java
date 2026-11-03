package com.techmarket.user.dto;

import java.math.BigDecimal;
import java.sql.ResultSet;
import java.sql.SQLException;

public record UserSummary(long id, String fullName, String avatarUrl, BigDecimal ratingAvg) {

    /** Cột SELECT cho bảng users có alias {@code alias}, đặt tiền tố {@code prefix}. */
    public static String columns(String alias, String prefix) {
        return alias + ".id AS " + prefix + "id, " + alias + ".full_name AS " + prefix + "full_name, "
                + alias + ".avatar_url AS " + prefix + "avatar_url, " + alias + ".rating_avg AS " + prefix + "rating_avg ";
    }

    public static UserSummary map(ResultSet rs, String prefix) throws SQLException {
        long id = rs.getLong(prefix + "id");
        if (rs.wasNull()) {
            return null;
        }
        return new UserSummary(id, rs.getString(prefix + "full_name"), rs.getString(prefix + "avatar_url"),
                rs.getBigDecimal(prefix + "rating_avg"));
    }
}
