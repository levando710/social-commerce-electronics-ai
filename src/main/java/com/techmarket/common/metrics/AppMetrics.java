package com.techmarket.common.metrics;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.Gauge;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import org.springframework.stereotype.Component;

import java.util.Locale;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Supplier;

/** Metrics nghiệp vụ (mục 12.1). Không đưa userId/email/IP/nội dung vào tag. */
@Component
public class AppMetrics {

    private final MeterRegistry registry;
    private final AtomicInteger wsSessions = new AtomicInteger();

    public AppMetrics(MeterRegistry registry) {
        this.registry = registry;
        Gauge.builder("ws.sessions.active", wsSessions, AtomicInteger::get)
                .description("Số phiên WebSocket đang mở").register(registry);
    }

    public void login(String result) {
        counter("auth.login", "result", result);
    }

    public void refresh(String result) {
        counter("auth.refresh", "result", result);
        if ("reuse_detected".equals(result)) {
            registry.counter("auth.refresh.reuse_detected").increment();
        }
    }

    public void otpSent(String purpose) {
        counter("auth.otp.sent", "purpose", purpose);
    }

    public void rateLimited(String action) {
        counter("ratelimit.rejected", "action", action);
    }

    public void postCreated(boolean inGroup) {
        counter("posts.created", "in_group", String.valueOf(inGroup));
    }

    public void messageSent(String channel, String type) {
        Counter.builder("messages.sent").tag("channel", channel).tag("type", type).register(registry).increment();
    }

    public void notificationCreated(String type) {
        counter("notifications.created", "type", type);
    }

    public void reportCreated(String targetType) {
        counter("reports.created", "target_type", targetType);
    }

    public void reportHandled(String action) {
        counter("reports.handled", "action", action);
    }

    public void mailSend(String result) {
        counter("mail.send", "result", result);
    }

    public void wsConnected() {
        wsSessions.incrementAndGet();
    }

    public void wsDisconnected() {
        wsSessions.updateAndGet(v -> Math.max(0, v - 1));
    }

    public <T> T timeUpload(String purpose, Supplier<T> body) {
        return timer("upload.processing", "purpose", purpose).record(body);
    }

    public <T> T timeFeed(boolean member, Supplier<T> body) {
        return timer("feed.query", "viewer", member ? "member" : "guest").record(body);
    }

    public <T> T timeSearch(boolean hasKeyword, Supplier<T> body) {
        return timer("search.query", "has_keyword", String.valueOf(hasKeyword)).record(body);
    }

    private void counter(String name, String tag, String value) {
        registry.counter(name, tag, value == null ? "unknown" : value.toLowerCase(Locale.ROOT)).increment();
    }

    private Timer timer(String name, String tag, String value) {
        return Timer.builder(name).tag(tag, value).publishPercentileHistogram().register(registry);
    }
}
