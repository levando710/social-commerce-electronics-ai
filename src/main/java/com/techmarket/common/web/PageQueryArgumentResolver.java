package com.techmarket.common.web;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.exception.BusinessException;
import org.springframework.core.MethodParameter;
import org.springframework.stereotype.Component;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;

/** Tham số controller kiểu {@link PageQuery} ← query ?page=&size= (chuẩn hóa/kiểm tra như PageQuery.of). */
@Component
public class PageQueryArgumentResolver implements HandlerMethodArgumentResolver {

    @Override
    public boolean supportsParameter(MethodParameter parameter) {
        return parameter.getParameterType() == PageQuery.class;
    }

    @Override
    public PageQuery resolveArgument(MethodParameter parameter, ModelAndViewContainer mav, NativeWebRequest request,
                                     WebDataBinderFactory binderFactory) {
        return PageQuery.of(intParam(request, "page"), intParam(request, "size"));
    }

    private static Integer intParam(NativeWebRequest request, String name) {
        String v = request.getParameter(name);
        if (v == null || v.isBlank()) {
            return null;
        }
        try {
            return Integer.valueOf(v.trim());
        } catch (NumberFormatException e) {
            throw BusinessException.validation(name, name + " phải là số nguyên");
        }
    }
}
