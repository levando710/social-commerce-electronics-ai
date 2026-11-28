package com.techmarket.ai.controller;

import com.techmarket.ai.dto.AiDtos;
import com.techmarket.ai.service.AiIndexService;
import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/admin/ai")
@RequiredArgsConstructor
public class AiAdminController {

    private final AiIndexService index;

    @PostMapping("/reindex")
    public ApiResponse<AiDtos.ReindexResult> reindex(@CurrentUser AuthUser user) {
        return ApiResponse.ok(index.reindex(user));
    }
}
