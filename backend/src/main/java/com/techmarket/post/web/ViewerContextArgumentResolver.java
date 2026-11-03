package com.techmarket.post.web;

import com.techmarket.common.security.AuthUser;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.post.service.ViewerContextFactory;
import lombok.RequiredArgsConstructor;
import org.springdoc.core.utils.SpringDocUtils;
import org.springframework.core.MethodParameter;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.context.request.RequestAttributes;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;

/**
 * Tham số controller kiểu {@link ViewerContext} ← người dùng hiện tại (khách nếu chưa đăng nhập).
 * Tạo một lần mỗi request (mục 12.2) và lưu vào request attribute.
 */
@Component
@RequiredArgsConstructor
public class ViewerContextArgumentResolver implements HandlerMethodArgumentResolver {

    private static final String ATTR = ViewerContext.class.getName();

    static {
        // không phải tham số API → ẩn khỏi tài liệu OpenAPI
        SpringDocUtils.getConfig().addRequestWrapperToIgnore(ViewerContext.class);
    }

    private final ViewerContextFactory viewerFactory;

    @Override
    public boolean supportsParameter(MethodParameter parameter) {
        return parameter.getParameterType() == ViewerContext.class;
    }

    @Override
    public ViewerContext resolveArgument(MethodParameter parameter, ModelAndViewContainer mav,
                                         NativeWebRequest request, WebDataBinderFactory binderFactory) {
        Object cached = request.getAttribute(ATTR, RequestAttributes.SCOPE_REQUEST);
        if (cached instanceof ViewerContext v) {
            return v;
        }
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        ViewerContext v = viewerFactory.of(auth != null && auth.getPrincipal() instanceof AuthUser u ? u : null);
        request.setAttribute(ATTR, v, RequestAttributes.SCOPE_REQUEST);
        return v;
    }
}
