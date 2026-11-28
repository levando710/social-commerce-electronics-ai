package com.techmarket.report.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.time.Instant;
import java.util.List;

public final class ReportDtos {

    public static final List<String> TARGET_TYPES = List.of("POST", "COMMENT", "USER", "GROUP", "MESSAGE");

    private ReportDtos() {
    }

    public record CreateReport(
            @NotNull @Pattern(regexp = "POST|COMMENT|USER|GROUP|MESSAGE") String targetType,
            @NotNull Long targetId,
            @NotNull @Pattern(regexp = "SCAM|FAKE_INFO|PROHIBITED_ITEM|SPAM|HARASSMENT|OTHER") String reason,
            @Size(max = 1000) String description,
            List<String> imageUrls) {
    }

    public record Created(long id, String status, Instant createdAt) {
    }

    /** RPT-02 — không có handledNote (ghi chú nội bộ của Admin). */
    public record MyReport(long id, String targetType, long targetId, String reason, String status,
                           List<String> imageUrls, Instant createdAt, Instant handledAt) {
    }
}
