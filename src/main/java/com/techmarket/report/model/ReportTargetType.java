package com.techmarket.report.model;

import java.util.EnumSet;
import java.util.Set;

import static com.techmarket.report.model.ReportAction.DELETE_COMMENT;
import static com.techmarket.report.model.ReportAction.DELETE_MESSAGE;
import static com.techmarket.report.model.ReportAction.HIDE_POST;
import static com.techmarket.report.model.ReportAction.LOCK_GROUP;
import static com.techmarket.report.model.ReportAction.LOCK_USER;
import static com.techmarket.report.model.ReportAction.NONE;

/** Loại đối tượng bị báo cáo và hành động hợp lệ với từng loại (Q21). */
public enum ReportTargetType {
    POST(EnumSet.of(NONE, HIDE_POST, LOCK_USER)),
    COMMENT(EnumSet.of(NONE, DELETE_COMMENT, LOCK_USER)),
    USER(EnumSet.of(NONE, LOCK_USER)),
    GROUP(EnumSet.of(NONE, LOCK_GROUP)),
    MESSAGE(EnumSet.of(NONE, DELETE_MESSAGE, LOCK_USER));

    private final Set<ReportAction> allowed;

    ReportTargetType(Set<ReportAction> allowed) {
        this.allowed = allowed;
    }

    public boolean allows(ReportAction action) {
        return allowed.contains(action);
    }
}
