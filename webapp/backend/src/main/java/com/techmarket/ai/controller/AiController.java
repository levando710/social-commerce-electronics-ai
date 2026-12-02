package com.techmarket.ai.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.ai.service.AiChatService;
import com.techmarket.ai.service.AiConversationService;
import com.techmarket.ai.service.AiService;
import com.techmarket.common.api.ApiResponse;
import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.security.AuthUser;
import com.techmarket.common.security.CurrentUser;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lombok.RequiredArgsConstructor;

import java.io.IOException;
import org.springframework.http.CacheControl;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

@RestController
@RequestMapping("/api/v1/ai")
@RequiredArgsConstructor
public class AiController {

    private final AiService ai;
    private final AiChatService chat;
    private final AiConversationService conversations;

    @PostMapping("/search")
    public ApiResponse<JsonNode> search(@CurrentUser AuthUser user, @Valid @RequestBody AiDtos.SearchRequest request) {
        return ApiResponse.ok(ai.search(user, request));
    }

    /** The keyword search page reports what was searched so that recommendations can follow it. */
    @PostMapping("/searches")
    public ResponseEntity<Void> recordSearch(@CurrentUser AuthUser user,
                                             @Valid @RequestBody AiDtos.SearchRecord request) {
        ai.recordSearch(user, request);
        return ResponseEntity.noContent().build();
    }

    /** A hint for the author of a post; nothing is stored and no price is set automatically. */
    @PostMapping("/price-estimate")
    public ApiResponse<JsonNode> priceEstimate(@CurrentUser AuthUser user,
                                               @Valid @RequestBody AiDtos.PriceRequest request) {
        return ApiResponse.ok(ai.priceEstimate(user, request));
    }

    @GetMapping("/recommendations")
    public ApiResponse<JsonNode> recommendations(@CurrentUser AuthUser user,
            @RequestParam(defaultValue = AiDtos.DEFAULT_LIMIT) @Min(AiDtos.MIN_LIMIT) @Max(AiDtos.MAX_LIMIT) int limit,
            @RequestParam(defaultValue = "false") boolean graph) {
        return ApiResponse.ok(ai.recommendations(user, limit, graph));
    }

    @PostMapping("/chat")
    public ResponseEntity<StreamingResponseBody> chat(@CurrentUser AuthUser user,
                                                        @Valid @RequestBody AiDtos.ChatRequest request) {
        return ResponseEntity.ok().contentType(MediaType.TEXT_EVENT_STREAM).cacheControl(CacheControl.noCache())
                .header("X-Accel-Buffering", "no").body(chat.chat(user, request));
    }

    /** The same chat with a picture attached: multipart with sessionId, message (may be empty) and image. */
    @PostMapping(value = "/chat", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<StreamingResponseBody> chatWithImage(@CurrentUser AuthUser user,
                                                                 @Valid @ModelAttribute AiDtos.ChatForm form)
            throws IOException {
        return ResponseEntity.ok().contentType(MediaType.TEXT_EVENT_STREAM).cacheControl(CacheControl.noCache())
                .header("X-Accel-Buffering", "no")
                .body(chat.chatWithImage(user, form.request(), form.image().getBytes()));
    }

    @GetMapping("/conversations")
    public ApiResponse<PageResponse<AiDtos.Conversation>> conversations(@CurrentUser AuthUser user,
            @RequestParam(required = false) Integer page, @RequestParam(required = false) Integer size) {
        return ApiResponse.ok(conversations.list(user.id(), PageQuery.of(page, size)));
    }

    @GetMapping("/conversations/{sessionId}")
    public ApiResponse<AiDtos.ConversationDetail> conversation(@CurrentUser AuthUser user,
                                                               @PathVariable String sessionId) {
        return ApiResponse.ok(conversations.detail(user, sessionId));
    }

    @DeleteMapping("/conversations/{sessionId}")
    public ResponseEntity<Void> deleteConversation(@CurrentUser AuthUser user, @PathVariable String sessionId) {
        conversations.delete(user.id(), sessionId);
        return ResponseEntity.noContent().build();
    }
}
