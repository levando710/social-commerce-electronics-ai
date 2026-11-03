package com.techmarket.common.util;

import org.springframework.stereotype.Component;

import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;

/**
 * Nguồn thời gian duy nhất của ứng dụng (dùng Clock để test giả lập được).
 * Luôn cắt về mili-giây để cursor (epochMillis_id) so sánh chính xác với giá trị trong DB.
 */
@Component
public class TimeProvider {

    private final Clock clock;

    public TimeProvider(Clock clock) {
        this.clock = clock;
    }

    public Instant now() {
        return clock.instant().truncatedTo(ChronoUnit.MILLIS);
    }

    public Clock clock() {
        return clock;
    }
}
