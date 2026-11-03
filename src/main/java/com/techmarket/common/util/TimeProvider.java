package com.techmarket.common.util;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;

/**
 * Nguồn thời gian duy nhất của ứng dụng (dùng Clock để test giả lập được).
 * Luôn cắt về mili-giây để cursor (epochMillis_id) so sánh chính xác với giá trị trong DB.
 */
@Component
@RequiredArgsConstructor
public class TimeProvider {

    private final Clock clock;

    public Instant now() {
        return clock.instant().truncatedTo(ChronoUnit.MILLIS);
    }

    public Clock clock() {
        return clock;
    }
}
