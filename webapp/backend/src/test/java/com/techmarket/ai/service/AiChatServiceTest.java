package com.techmarket.ai.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.techmarket.ai.client.AiClient;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.common.security.AuthUser;
import com.techmarket.user.entity.UserRole;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.http.client.ClientHttpResponse;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class AiChatServiceTest {

    private static final String RESPONSE = """
            event: constraints
            data: []

            event: results
            data: []

            event: token
            data: {"text":"A completed answer"}

            event: evidence
            data: []

            """;
    private static final String DONE = """
            event: done
            data: {"mode":"template","warnings":[]}

            """;

    private final AiClient client = mock(AiClient.class);
    private final AiConversationService conversations = mock(AiConversationService.class);
    private final ObjectMapper mapper = new ObjectMapper();
    private final AiPostFilter filter = new AiPostFilter(null, null, mapper);
    private final AiChatService service = new AiChatService(client, filter, mapper, conversations);
    private final AuthUser user = new AuthUser(13, UserRole.MEMBER);
    private final AiDtos.ChatRequest request = new AiDtos.ChatRequest("session", "Find a laptop");

    @Test
    void queuesTheAnswerAfterForwardingDone() throws Exception {
        respond(RESPONSE + DONE);
        var out = new ByteArrayOutputStream();
        service.chat(user, request).writeTo(out);

        var turn = ArgumentCaptor.forClass(AiDtos.Turn.class);
        verify(conversations).save(eq(user.id()), eq(request.sessionId()), turn.capture());
        assertThat(turn.getValue().answer()).isEqualTo("A completed answer");
        assertThat(out.toString(StandardCharsets.UTF_8)).endsWith(DONE);
    }

    @Test
    void doesNotQueueAnIncompleteUpstreamTurn() throws Exception {
        respond(RESPONSE);
        service.chat(user, request).writeTo(new ByteArrayOutputStream());
        verifyNoInteractions(conversations);
    }

    @Test
    void doesNotQueueIfDoneCannotBeSent() throws Exception {
        respond(RESPONSE + DONE);
        var out = new OutputStream() {
            @Override
            public void write(int value) {
                throw new AssertionError("Expected a complete SSE frame");
            }

            @Override
            public void write(byte[] frame) throws IOException {
                if (new String(frame, StandardCharsets.UTF_8).startsWith("event: done")) {
                    throw new IOException("Client disconnected");
                }
            }
        };
        service.chat(user, request).writeTo(out);
        verifyNoInteractions(conversations);
    }

    private void respond(String contents) throws IOException {
        var response = mock(ClientHttpResponse.class);
        when(response.getBody()).thenReturn(new ByteArrayInputStream(contents.getBytes(StandardCharsets.UTF_8)));
        when(client.chat(user.id(), request)).thenReturn(response);
    }
}
