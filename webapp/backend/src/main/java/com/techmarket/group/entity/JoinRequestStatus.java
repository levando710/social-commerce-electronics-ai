package com.techmarket.group.entity;

/** group_join_requests.status. */
public enum JoinRequestStatus {
    PENDING, APPROVED, REJECTED, CANCELLED;

    public static boolean isValid(String s) {
        for (JoinRequestStatus v : values()) {
            if (v.name().equals(s)) {
                return true;
            }
        }
        return false;
    }
}
