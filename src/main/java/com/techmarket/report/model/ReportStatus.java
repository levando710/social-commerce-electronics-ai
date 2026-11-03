package com.techmarket.report.model;

/** reports.status. */
public enum ReportStatus {
    PENDING, RESOLVED, REJECTED;

    public static boolean isValid(String s) {
        for (ReportStatus v : values()) {
            if (v.name().equals(s)) {
                return true;
            }
        }
        return false;
    }
}
