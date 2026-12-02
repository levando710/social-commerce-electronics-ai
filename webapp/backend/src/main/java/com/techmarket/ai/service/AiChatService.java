package com.techmarket.ai.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.techmarket.ai.client.AiClient;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import com.techmarket.upload.service.ImageProcessor;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.client.ClientHttpResponse;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

@Slf4j
@Service
@RequiredArgsConstructor
public class AiChatService {

    private static final int MAX_BUFFERED_TOKEN_CHARS = 256 * 1024;
    private static final String PHOTO_ONLY_MESSAGE = "(Tìm bằng ảnh)";

    private final AiClient client;
    private final AiPostFilter filter;
    private final ObjectMapper mapper;
    private final AiConversationService conversations;
    private final ImageProcessor images;

    @RateLimited(action = "ai-chat", user = "user")
    public StreamingResponseBody chat(AuthUser user, AiDtos.ChatRequest request) {
        return stream(user, request.sessionId(), request.message(), client.chat(user.id(), request));
    }

    /**
     * A turn that searches by a picture as well. The picture is checked and shrunk like an upload (a file that is
     * not an image is refused here, before anything is streamed); only the small copy goes on, and none is kept.
     */
    @RateLimited(action = "ai-chat", user = "user")
    public StreamingResponseBody chatWithImage(AuthUser user, AiDtos.ChatRequest request, byte[] photo) {
        byte[] small = images.process(photo).thumbnail().data();
        // The history lists turns by their text, so a turn made of a picture alone needs one.
        String saved = request.message().isBlank() ? PHOTO_ONLY_MESSAGE : request.message();
        return stream(user, request.sessionId(), saved, client.chat(user.id(), request, small));
    }

    private StreamingResponseBody stream(AuthUser user, String sessionId, String message,
                                         ClientHttpResponse upstream) {
        return out -> {
            AiDtos.Turn turn;
            try (upstream; var reader = new BufferedReader(new InputStreamReader(upstream.getBody(), StandardCharsets.UTF_8))) {
                turn = proxyTurn(reader, out, user, message);
            } catch (IOException | RuntimeException ex) {
                log.warn("AI chat stream ended early ({})", ex.getClass().getSimpleName());
                return;
            }
            saveCompletedTurn(user.id(), sessionId, turn);
        };
    }

    private void saveCompletedTurn(long ownerId, String sessionId, AiDtos.Turn turn) {
        try {
            conversations.save(ownerId, sessionId, turn);
        } catch (RuntimeException ex) {
            log.warn("Could not queue AI history turn ({})", ex.getClass().getSimpleName());
        }
    }

    private AiDtos.Turn proxyTurn(BufferedReader reader, OutputStream out, AuthUser user, String message)
            throws IOException {
        String rawConstraints = readFrame(reader).dataFor("constraints");
        JsonNode constraints = mapper.readTree(rawConstraints);
        send(out, "constraints", rawConstraints);

        String rawResults = readFrame(reader).dataFor("results");
        JsonNode results = mapper.readTree(rawResults);
        var visibleResults = filter.filter(user, results, true);
        send(out, "results", mapper.writeValueAsString(visibleResults.items()));

        // Evidence arrives after tokens and token text has no per-post provenance.
        var tokens = new StringBuilder();
        var answer = new StringBuilder();
        boolean keepTokens = !visibleResults.dropped();
        Frame frame = readFrame(reader);
        while ("token".equals(frame.name())) {
            if (keepTokens && frame.data().length() <= MAX_BUFFERED_TOKEN_CHARS - tokens.length()) {
                String encoded = encode("token", frame.data());
                keepTokens = encoded.length() <= MAX_BUFFERED_TOKEN_CHARS - tokens.length();
                if (keepTokens) {
                    tokens.append(encoded);
                    answer.append(mapper.readTree(frame.data()).path("text").asText(""));
                }
            } else if (keepTokens) {
                keepTokens = false;
            }
            frame = readFrame(reader);
        }

        JsonNode rawEvidence = mapper.readTree(frame.dataFor("evidence"));
        String rawDone = readFrame(reader).dataFor("done");
        JsonNode done = mapper.readTree(rawDone);
        if (!done.isObject()) {
            throw new IOException("Invalid AI chat completion");
        }
        var evidence = filter.filter(user, rawEvidence, false);
        boolean showAnswer = keepTokens && !evidence.dropped() && !filter.filter(user, results, false).dropped();
        if (showAnswer) {
            out.write(tokens.toString().getBytes(StandardCharsets.UTF_8));
            out.flush();
        }
        send(out, "evidence", mapper.writeValueAsString(evidence.items()));
        send(out, "done", rawDone);
        var metadata = new AiDtos.Done(done.path("mode").asText(null),
                done.path("warnings").isArray() ? done.path("warnings") : mapper.createArrayNode());
        return new AiDtos.Turn(message, constraints, visibleResults.items(), evidence.items(),
                showAnswer ? answer.toString() : null, metadata);
    }

    private static Frame readFrame(BufferedReader reader) throws IOException {
        String event = null;
        var data = new StringBuilder();
        String line;
        while ((line = reader.readLine()) != null) {
            if (line.isEmpty() && event != null) {
                return new Frame(event, data.toString());
            }
            if (line.startsWith("event:")) {
                event = line.substring("event:".length()).stripLeading();
            } else if (line.startsWith("data:")) {
                if (!data.isEmpty()) {
                    data.append('\n');
                }
                data.append(line.substring("data:".length()).stripLeading());
            }
        }
        throw new IOException("Incomplete AI chat stream");
    }

    private static void send(OutputStream out, String event, String data) throws IOException {
        out.write(encode(event, data).getBytes(StandardCharsets.UTF_8));
        out.flush();
    }

    private static String encode(String event, String data) {
        return "event: " + event + "\ndata: " + data.replace("\n", "\ndata: ") + "\n\n";
    }

    private record Frame(String name, String data) {
        String dataFor(String expected) throws IOException {
            if (!expected.equals(name)) {
                throw new IOException("Unexpected AI chat event");
            }
            return data;
        }
    }
}
