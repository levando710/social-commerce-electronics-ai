package com.techmarket.post.service;

import com.techmarket.common.exception.BusinessException;

import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.function.Function;

/** Quy tắc cho trường specs (jsonb) của bài đăng: ≤ 4 KB, giá trị phẳng, vài khóa có kiểu cố định. */
public final class PostSpecsValidator {

    private PostSpecsValidator() {
    }

    /** Kiểm tra specs (mục 6.4); sai → 400 VALIDATION_ERROR với field "specs.&lt;key&gt;". */
    public static void validate(Map<String, Object> specs, Function<Object, String> toJson) {
        if (specs == null) {
            return;
        }
        if (toJson.apply(specs).getBytes(StandardCharsets.UTF_8).length > 4096) {
            throw BusinessException.validation("specs", "specs tối đa 4 KB");
        }
        for (Map.Entry<String, Object> e : specs.entrySet()) {
            Object v = e.getValue();
            if (v != null && !(v instanceof String) && !(v instanceof Number) && !(v instanceof Boolean)) {
                throw BusinessException.validation("specs." + e.getKey(), "Chỉ chấp nhận string/number/boolean/null");
            }
        }
        positiveInt(specs, "ramGb");
        positiveInt(specs, "storageGb");
        Object battery = specs.get("batteryHealth");
        if (battery != null && (!(battery instanceof Number n) || n.doubleValue() < 0 || n.doubleValue() > 100)) {
            throw BusinessException.validation("specs.batteryHealth", "batteryHealth phải từ 0 đến 100");
        }
        Object screen = specs.get("screenInch");
        if (screen != null && (!(screen instanceof Number n) || n.doubleValue() <= 0)) {
            throw BusinessException.validation("specs.screenInch", "screenInch phải > 0");
        }
    }

    private static void positiveInt(Map<String, Object> specs, String key) {
        Object v = specs.get(key);
        if (v == null) {
            return;
        }
        boolean ok = (v instanceof Integer || v instanceof Long) && ((Number) v).longValue() > 0;
        if (!ok) {
            throw BusinessException.validation("specs." + key, key + " phải là số nguyên dương");
        }
    }
}
