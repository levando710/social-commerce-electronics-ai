package com.techmarket.common.config;

import com.fasterxml.jackson.core.JsonGenerator;
import com.fasterxml.jackson.databind.JsonSerializer;
import com.fasterxml.jackson.databind.SerializerProvider;
import com.fasterxml.jackson.databind.module.SimpleModule;
import org.springframework.boot.autoconfigure.jackson.Jackson2ObjectMapperBuilderCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.io.IOException;
import java.time.Clock;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;

/**
 * Mọi thời điểm (Instant / OffsetDateTime) được serialize dạng ISO 8601 theo Asia/Ho_Chi_Minh,
 * ví dụ "2026-10-31T20:30:00+07:00".
 */
@Configuration
public class JacksonConfig {

    @Bean
    public Clock clock() {
        return Clock.systemUTC();
    }

    @Bean
    public ZoneId appZone(AppProperties props) {
        return ZoneId.of(props.timezone());
    }

    @Bean
    public Jackson2ObjectMapperBuilderCustomizer timeCustomizer(ZoneId appZone) {
        DateTimeFormatter fmt = DateTimeFormatter.ISO_OFFSET_DATE_TIME;
        SimpleModule module = new SimpleModule("app-time");
        module.addSerializer(Instant.class, new JsonSerializer<>() {
            @Override
            public void serialize(Instant value, JsonGenerator gen, SerializerProvider serializers) throws IOException {
                gen.writeString(fmt.format(value.atZone(appZone).toOffsetDateTime()));
            }
        });
        module.addSerializer(OffsetDateTime.class, new JsonSerializer<>() {
            @Override
            public void serialize(OffsetDateTime value, JsonGenerator gen, SerializerProvider serializers)
                    throws IOException {
                gen.writeString(fmt.format(value.atZoneSameInstant(appZone).toOffsetDateTime()));
            }
        });
        return builder -> builder.modulesToInstall(module);
    }
}
