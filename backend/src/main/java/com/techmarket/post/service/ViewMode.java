package com.techmarket.post.service;

/**
 * Phạm vi bỏ qua quyền xem của Admin hệ thống (mục 5.4 điều 2, Q13).
 * NORMAL: Admin như Member. ADMIN_DETAIL: POST-04 và /admin/** — bỏ qua điều kiện 3–8.
 * ADMIN_GROUP: GRP-10/16/17 — chỉ bỏ qua nhóm riêng tư / nhóm LOCKED.
 */
public enum ViewMode {
    NORMAL, ADMIN_DETAIL, ADMIN_GROUP
}
