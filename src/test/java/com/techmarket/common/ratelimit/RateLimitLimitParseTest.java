package com.techmarket.common.ratelimit;

import com.techmarket.common.ratelimit.RateLimitService.Limit;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;

import java.time.Duration;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class RateLimitLimitParseTest {

    @ParameterizedTest
    @CsvSource({"20/1h,20,PT1H", "30/1m,30,PT1M", "5/1d,5,PT24H", "10/30s,10,PT30S", "' 7 / 2H ',7,PT2H"})
    void parsesSpec(String spec, long capacity, Duration period) {
        assertThat(Limit.parse(spec)).isEqualTo(new Limit(capacity, period));
    }

    @ParameterizedTest
    @ValueSource(strings = {"20/1w", "abc/1m", "20", "20/m"})
    void rejectsBadSpec(String spec) {
        assertThatThrownBy(() -> Limit.parse(spec)).isInstanceOf(RuntimeException.class);
    }

    @Test
    void unknownUnitMessageNamesTheSpec() {
        assertThatThrownBy(() -> Limit.parse("3/5y")).hasMessageContaining("3/5y");
    }
}
