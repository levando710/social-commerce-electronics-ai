package com.techmarket.common.db;

import org.springframework.jdbc.core.support.AbstractSqlTypeValue;

import java.sql.Connection;
import java.sql.SQLException;
import java.sql.Types;
import java.util.Collection;

/** Truyền tập id làm tham số mảng PostgreSQL bigint[] (dùng với = ANY(:ids) / &lt;&gt; ALL(:ids)). */
public final class SqlArrays {

    private SqlArrays() {
    }

    public static AbstractSqlTypeValue bigint(Collection<Long> ids) {
        Long[] arr = ids == null ? new Long[0] : ids.toArray(Long[]::new);
        return new AbstractSqlTypeValue() {
            @Override
            protected Object createTypeValue(Connection con, int sqlType, String typeName) throws SQLException {
                return con.createArrayOf("bigint", arr);
            }
        };
    }

    public static AbstractSqlTypeValue text(Collection<String> values) {
        String[] arr = values == null ? new String[0] : values.toArray(String[]::new);
        return new AbstractSqlTypeValue() {
            @Override
            protected Object createTypeValue(Connection con, int sqlType, String typeName) throws SQLException {
                return con.createArrayOf("text", arr);
            }
        };
    }

    public static int arrayType() {
        return Types.ARRAY;
    }
}
