package com.techmarket.common.api;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;

/**
 * Tham số phân trang offset đã chuẩn hóa: page từ 0, size mặc định 20, tối đa 50.
 * page × size vượt 10.000 → 400 VALIDATION_ERROR (mục 12.2).
 */
public record PageQuery(int page, int size) {

    public static final int DEFAULT_SIZE = 20;
    public static final int MAX_SIZE = 50;
    public static final int MAX_OFFSET = 10_000;

    public static PageQuery of(Integer page, Integer size) {
        int p = page == null ? 0 : page;
        int s = size == null ? DEFAULT_SIZE : size;
        if (p < 0 || s < 1) {
            throw BusinessException.validation("page", "page phải >= 0 và size phải >= 1");
        }
        if (s > MAX_SIZE) {
            s = MAX_SIZE;
        }
        if ((long) p * s > MAX_OFFSET) {
            throw BusinessException.validation("page", "Không thể phân trang quá 10.000 bản ghi");
        }
        return new PageQuery(p, s);
    }

    public long offset() {
        return (long) page * size;
    }

    public Pageable pageable() {
        return PageRequest.of(page, size);
    }

    public Pageable pageable(Sort sort) {
        return PageRequest.of(page, size, sort);
    }

    public static int clampSize(Integer size, int defaultSize) {
        int s = size == null ? defaultSize : size;
        if (s < 1) {
            throw new BusinessException(ErrorCode.VALIDATION_ERROR);
        }
        return Math.min(s, MAX_SIZE);
    }
}
