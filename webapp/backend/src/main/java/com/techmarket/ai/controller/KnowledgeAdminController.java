package com.techmarket.ai.controller;

import com.techmarket.ai.dto.KnowledgeDtos;
import com.techmarket.ai.service.KnowledgeService;
import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/** /api/v1/admin/** — chỉ ADMIN (SecurityConfig). */
@RestController
@RequestMapping("/api/v1/admin/knowledge")
@RequiredArgsConstructor
public class KnowledgeAdminController {

    private final KnowledgeService knowledge;

    @GetMapping
    public ApiResponse<List<KnowledgeDtos.Document>> list() {
        return ApiResponse.ok(knowledge.list());
    }

    @GetMapping("/{id}")
    public ApiResponse<KnowledgeDtos.Detail> get(@PathVariable long id) {
        return ApiResponse.ok(knowledge.get(id));
    }

    @PostMapping
    public ResponseEntity<ApiResponse<KnowledgeDtos.Document>> add(@CurrentUser AuthUser user,
            @Valid @RequestBody KnowledgeDtos.AddRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(ApiResponse.ok(knowledge.add(user, request)));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable long id) {
        knowledge.delete(id);
        return ResponseEntity.noContent().build();
    }
}
