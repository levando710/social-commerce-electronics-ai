package com.techmarket.upload.entity;

public enum UploadPurpose {
    /** BRAND: logo thương hiệu, chỉ Admin được upload. */
    POST(10), REPORT(2), AVATAR(1), COVER(1), GROUP(1), MESSAGE(1), BRAND(1);

    private final int maxFiles;

    UploadPurpose(int maxFiles) {
        this.maxFiles = maxFiles;
    }

    public int maxFiles() {
        return maxFiles;
    }
}
