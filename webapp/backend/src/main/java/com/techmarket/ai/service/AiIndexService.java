package com.techmarket.ai.service;

import com.techmarket.ai.client.AiClient;
import com.techmarket.ai.dto.AiDtos;
import com.techmarket.ai.repository.AiIndexRepository;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.security.AuthUser;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.function.LongFunction;

@Service
@RequiredArgsConstructor
public class AiIndexService {

    private static final int REINDEX_PAGE_SIZE = 100;

    private final AiIndexRepository posts;
    private final AiClient client;
    private final KnowledgeService knowledge;

    // Serialize the read and write so a rebuild cannot overwrite a newer event with an older snapshot.
    public synchronized void syncPost(long postId) {
        posts.load(postId).ifPresentOrElse(payload -> client.putPost(postId, payload), () -> client.deletePost(postId));
    }

    @RateLimited(action = "ai-reindex", user = "user")
    public AiDtos.ReindexResult reindex(AuthUser user) {
        client.requireAvailable();
        long indexed = syncPages(afterId -> posts.eligibleIdsAfter(afterId, REINDEX_PAGE_SIZE));
        return new AiDtos.ReindexResult(indexed, knowledge.indexAll());
    }

    public void refreshGroup(long groupId) {
        syncPages(afterId -> posts.groupPostIdsAfter(groupId, afterId, REINDEX_PAGE_SIZE));
    }

    public void refreshAuthor(long authorId) {
        syncPages(afterId -> posts.authorPostIdsAfter(authorId, afterId, REINDEX_PAGE_SIZE));
    }

    private long syncPages(LongFunction<List<Long>> loadPage) {
        long afterId = 0;
        long indexed = 0;
        List<Long> page;
        while (!(page = loadPage.apply(afterId)).isEmpty()) {
            for (Long id : page) {
                syncPost(id);
                indexed++;
            }
            afterId = page.getLast();
        }
        return indexed;
    }
}
