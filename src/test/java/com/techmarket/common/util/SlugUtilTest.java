package com.techmarket.common.util;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class SlugUtilTest {

    @Test
    void slugifyVietnamese() {
        assertThat(SlugUtil.slugify("Điện thoại di động")).isEqualTo("dien-thoai-di-dong");
        assertThat(SlugUtil.slugify("  iPhone 15 Pro Max (256GB)!  ")).isEqualTo("iphone-15-pro-max-256gb");
        assertThat(SlugUtil.slugify("Đồng hồ thông minh")).isEqualTo("dong-ho-thong-minh");
        assertThat(SlugUtil.slugify(null)).isEmpty();
        assertThat(SlugUtil.slugify("---")).isEmpty();
    }

    @Test
    void slugifyCapsAt100CharsWithoutTrailingDash() {
        String slug = SlugUtil.slugify("ab ".repeat(60));
        assertThat(slug.length()).isLessThanOrEqualTo(100);
        assertThat(slug).doesNotEndWith("-");
    }

    @Test
    void unaccentKeepsCase() {
        assertThat(SlugUtil.unaccent("Máy Tính Bảng Đẹp")).isEqualTo("May Tinh Bang Dep");
        assertThat(SlugUtil.unaccent(null)).isNull();
    }

    @Test
    void likeEscape() {
        assertThat(SlugUtil.likeEscape("50%_off\\")).isEqualTo("50\\%\\_off\\\\");
    }
}
