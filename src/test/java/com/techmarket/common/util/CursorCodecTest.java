package com.techmarket.common.util;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class CursorCodecTest {

    @Test
    void roundTrip() {
        Instant t = Instant.parse("2026-05-01T10:15:30.123Z");
        String c = CursorCodec.encode(t, 42);
        assertThat(c).doesNotContain("=", "+", "/");
        assertThat(CursorCodec.decode(c)).isEqualTo(new CursorCodec.Cursor(t, 42));
    }

    @Test
    void negativeIdForSharesSurvives() {
        Instant t = Instant.ofEpochMilli(1_700_000_000_000L);
        assertThat(CursorCodec.decode(CursorCodec.encode(t, -7)).id()).isEqualTo(-7);
    }

    @Test
    void blankMeansFirstPage() {
        assertThat(CursorCodec.decode(null)).isNull();
        assertThat(CursorCodec.decode("  ")).isNull();
    }

    @Test
    void notBase64IsValidationError() {
        assertValidationError("%%%");
    }

    @ParameterizedTest
    @ValueSource(strings = {"abc_def", "_12", "12", "x_1", "1_"})
    void malformedPayloadIsValidationError(String raw) {
        assertValidationError(Base64.getUrlEncoder().withoutPadding()
                .encodeToString(raw.getBytes(StandardCharsets.UTF_8)));
    }

    private static void assertValidationError(String cursor) {
        assertThatThrownBy(() -> CursorCodec.decode(cursor))
                .isInstanceOfSatisfying(BusinessException.class,
                        e -> assertThat(e.getCode()).isEqualTo(ErrorCode.VALIDATION_ERROR));
    }
}
