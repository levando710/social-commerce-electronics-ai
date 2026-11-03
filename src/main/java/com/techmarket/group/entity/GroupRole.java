package com.techmarket.group.entity;

/** Vai trò trong nhóm (group_members.role). */
public enum GroupRole {
    OWNER, ADMIN, MEMBER;

    public boolean isManager() {
        return this == OWNER || this == ADMIN;
    }

    /** Giá trị từ DB/tham số; null hoặc không hợp lệ → null. */
    public static GroupRole parse(String s) {
        if (s == null) {
            return null;
        }
        for (GroupRole r : values()) {
            if (r.name().equals(s)) {
                return r;
            }
        }
        return null;
    }
}
