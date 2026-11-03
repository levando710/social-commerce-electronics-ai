package com.techmarket.post.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.techmarket.common.api.ApiError;
import com.techmarket.common.exception.BusinessException;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class PostSpecsValidatorTest {

    private static final ObjectMapper MAPPER = new ObjectMapper();

    private static String json(Object o) {
        try {
            return MAPPER.writeValueAsString(o);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void validate(Map<String, Object> specs) {
        PostSpecsValidator.validate(specs, PostSpecsValidatorTest::json);
    }

    private static void assertInvalid(Map<String, Object> specs, String field) {
        assertThatThrownBy(() -> validate(specs)).isInstanceOfSatisfying(BusinessException.class,
                e -> assertThat(e.getDetails()).extracting(ApiError.FieldErrorDetail::field).containsExactly(field));
    }

    @Test
    void acceptsTypicalSpecs() {
        Map<String, Object> specs = new HashMap<>();
        specs.put("ramGb", 8);
        specs.put("storageGb", 256L);
        specs.put("batteryHealth", 87.5);
        specs.put("screenInch", 6.1);
        specs.put("color", "Titan");
        specs.put("faceId", true);
        specs.put("note", null);
        assertThatCode(() -> validate(specs)).doesNotThrowAnyException();
        assertThatCode(() -> validate(null)).doesNotThrowAnyException();
    }

    @Test
    void rejectsNestedValues() {
        assertInvalid(Map.of("ports", List.of("usb-c")), "specs.ports");
        assertInvalid(Map.of("cpu", Map.of("cores", 8)), "specs.cpu");
    }

    @Test
    void enforcesTypedKeys() {
        assertInvalid(Map.of("ramGb", 0), "specs.ramGb");
        assertInvalid(Map.of("storageGb", 128.5), "specs.storageGb");
        assertInvalid(Map.of("ramGb", "8"), "specs.ramGb");
        assertInvalid(Map.of("batteryHealth", 101), "specs.batteryHealth");
        assertInvalid(Map.of("batteryHealth", -1), "specs.batteryHealth");
        assertInvalid(Map.of("screenInch", 0), "specs.screenInch");
    }

    @Test
    void rejectsMoreThan4Kb() {
        assertInvalid(Map.of("note", "x".repeat(4100)), "specs");
    }
}
