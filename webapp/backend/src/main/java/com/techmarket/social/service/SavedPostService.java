package com.techmarket.social.service;

import com.techmarket.common.db.Jdbc;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.post.repository.PostRepository;
import com.techmarket.post.service.PostInteractionEvent;
import com.techmarket.post.service.PostService;
import com.techmarket.post.service.ViewerContext;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** SOC-05, SOC-06. */
@Service
@RequiredArgsConstructor
public class SavedPostService {

    private final NamedParameterJdbcTemplate jdbc;
    private final PostService postService;
    private final PostRepository postRepository;
    private final TimeProvider time;
    private final ApplicationEventPublisher events;

    @Transactional
    public void save(ViewerContext v, long postId) {
        postService.requireViewable(postId, v);
        int n = jdbc.update("""
                INSERT INTO saved_posts (user_id, post_id, created_at) VALUES (:u, :p, :now)
                ON CONFLICT DO NOTHING""",
                new MapSqlParameterSource("u", v.viewerId()).addValue("p", postId)
                        .addValue("now", Jdbc.ts(time.now())));
        if (n == 0) {
            throw new BusinessException(ErrorCode.ALREADY_SAVED);
        }
        postRepository.addSaveCount(postId, 1);
        events.publishEvent(new PostInteractionEvent(v.viewerId(), postId, PostInteractionEvent.Type.SAVE));
    }

    /** Idempotent; có xóa thì giảm save_count. */
    @Transactional
    public void unsave(long userId, long postId) {
        int n = jdbc.update("DELETE FROM saved_posts WHERE user_id = :u AND post_id = :p",
                new MapSqlParameterSource("u", userId).addValue("p", postId));
        if (n > 0) {
            postRepository.addSaveCount(postId, -1);
            events.publishEvent(new PostInteractionEvent(userId, postId, PostInteractionEvent.Type.UNSAVE));
        }
    }
}
