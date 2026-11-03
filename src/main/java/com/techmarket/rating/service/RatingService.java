package com.techmarket.rating.service;

import com.techmarket.common.api.PageQuery;
import com.techmarket.common.api.PageResponse;
import com.techmarket.common.db.Jdbc;
import com.techmarket.common.db.SqlArrays;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.ratelimit.RateLimited;
import com.techmarket.common.util.TimeProvider;
import com.techmarket.notification.event.NotificationEvent;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.rating.dto.RatingDtos;
import com.techmarket.social.service.BlockService;
import com.techmarket.user.dto.UserSummary;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserRepository;
import com.techmarket.user.service.UserService;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** RATE-01..04. rating_avg/rating_count luôn tính lại từ DB bằng một câu UPDATE. */
@Service
public class RatingService {

    private static final RowMapper<RatingDtos.Rating> MAPPER = (rs, i) -> new RatingDtos.Rating(rs.getLong("id"),
            UserSummary.map(rs, "u_"), rs.getInt("stars"), rs.getString("comment"), Jdbc.instant(rs, "created_at"),
            Jdbc.instant(rs, "updated_at"));

    private final NamedParameterJdbcTemplate jdbc;
    private final UserRepository userRepository;
    private final UserService userService;
    private final BlockService blockService;
    private final RatingEligibilityService eligibility;
    private final ApplicationEventPublisher events;
    private final TimeProvider time;

    public RatingService(NamedParameterJdbcTemplate jdbc, UserRepository userRepository, UserService userService,
                         BlockService blockService, RatingEligibilityService eligibility,
                         ApplicationEventPublisher events, TimeProvider time) {
        this.jdbc = jdbc;
        this.userRepository = userRepository;
        this.userService = userService;
        this.blockService = blockService;
        this.eligibility = eligibility;
        this.events = events;
        this.time = time;
    }

    /** RATE-01: summary tính trên toàn bộ dữ liệu; danh sách ẩn rater bị khóa/xóa/có quan hệ chặn. */
    @Transactional(readOnly = true)
    public RatingDtos.RatingList list(ViewerContext v, long userId, Integer stars, PageQuery page) {
        User u = userService.requireViewable(userId, v);
        if (stars != null && (stars < 1 || stars > 5)) {
            throw BusinessException.validation("stars", "stars phải từ 1 đến 5");
        }
        Map<String, Long> dist = new LinkedHashMap<>();
        for (int s = 5; s >= 1; s--) {
            dist.put(String.valueOf(s), 0L);
        }
        jdbc.query("SELECT stars, count(*) AS n FROM user_ratings WHERE ratee_id = :u GROUP BY stars",
                new MapSqlParameterSource("u", userId),
                rs -> {
                    dist.put(String.valueOf(rs.getInt("stars")), rs.getLong("n"));
                });
        MapSqlParameterSource p = new MapSqlParameterSource("u", userId).addValue("stars", stars)
                .addValue("blocked", SqlArrays.bigint(v.blockedIds()), SqlArrays.arrayType())
                .addValue("limit", page.size()).addValue("offset", page.offset());
        String from = """
                 FROM user_ratings r JOIN users u ON u.id = r.rater_id
                 WHERE r.ratee_id = :u AND u.deleted_at IS NULL AND u.status = 'ACTIVE'
                   AND r.rater_id <> ALL(:blocked)""" + (stars == null ? "" : " AND r.stars = :stars");
        List<RatingDtos.Rating> items = jdbc.query("SELECT r.*, " + UserSummary.columns("u", "u_") + from
                + " ORDER BY r.created_at DESC, r.id DESC LIMIT :limit OFFSET :offset", p, MAPPER);
        Long total = jdbc.queryForObject("SELECT count(*) " + from, p, Long.class);
        return new RatingDtos.RatingList(new RatingDtos.Summary(u.getRatingAvg(), u.getRatingCount(), dist),
                PageResponse.of(items, page, total == null ? 0 : total));
    }

    /** RATE-02: upsert. */
    @RateLimited(action = "rating-write", user = "raterId")
    @Transactional
    public RatingDtos.RateResult rate(long raterId, long rateeId, RatingDtos.RateRequest req) {
        if (raterId == rateeId) {
            throw new BusinessException(ErrorCode.CANNOT_RATE_SELF);
        }
        if (req.stars() < 1 || req.stars() > 5) {
            throw new BusinessException(ErrorCode.INVALID_STARS);
        }
        requireActive(rateeId);
        blockService.assertNotBlocked(raterId, rateeId);
        if (!eligibility.canRate(raterId, rateeId)) {
            throw new BusinessException(ErrorCode.RATING_NOT_ALLOWED);
        }
        List<Integer> previous = jdbc.queryForList(
                "SELECT stars FROM user_ratings WHERE rater_id = :a AND ratee_id = :b",
                new MapSqlParameterSource("a", raterId).addValue("b", rateeId), Integer.class);
        jdbc.update("""
                INSERT INTO user_ratings (rater_id, ratee_id, stars, comment, created_at, updated_at)
                VALUES (:a, :b, :stars, :comment, :now, :now)
                ON CONFLICT (rater_id, ratee_id) DO UPDATE
                  SET stars = EXCLUDED.stars, comment = EXCLUDED.comment, updated_at = EXCLUDED.updated_at""",
                new MapSqlParameterSource("a", raterId).addValue("b", rateeId).addValue("stars", req.stars())
                        .addValue("comment", req.comment()).addValue("now", Jdbc.ts(time.now())));
        userRepository.recalcRating(rateeId);
        if (previous.isEmpty() || previous.get(0) != req.stars().intValue()) {
            events.publishEvent(new NotificationEvent(rateeId, NotificationEvent.RATING_RECEIVED, raterId, "RATING",
                    raterId, Map.of("stars", req.stars())));
        }
        return result(raterId, rateeId);
    }

    /** RATE-03. */
    @RateLimited(action = "rating-write", user = "raterId")
    @Transactional
    public void delete(long raterId, long rateeId) {
        int n = jdbc.update("DELETE FROM user_ratings WHERE rater_id = :a AND ratee_id = :b",
                new MapSqlParameterSource("a", raterId).addValue("b", rateeId));
        if (n == 0) {
            throw new BusinessException(ErrorCode.RATING_NOT_FOUND);
        }
        userRepository.recalcRating(rateeId);
    }

    /** RATE-04. */
    @Transactional(readOnly = true)
    public RatingDtos.Rating mine(long raterId, long rateeId) {
        return find(raterId, rateeId).orElseThrow(() -> new BusinessException(ErrorCode.RATING_NOT_FOUND));
    }

    private java.util.Optional<RatingDtos.Rating> find(long raterId, long rateeId) {
        return jdbc.query("SELECT r.*, " + UserSummary.columns("u", "u_") + """
                 FROM user_ratings r JOIN users u ON u.id = r.rater_id
                 WHERE r.rater_id = :a AND r.ratee_id = :b""",
                new MapSqlParameterSource("a", raterId).addValue("b", rateeId), MAPPER).stream().findFirst();
    }

    private RatingDtos.RateResult result(long raterId, long rateeId) {
        Map<String, Object> agg = jdbc.queryForMap("SELECT rating_avg, rating_count FROM users WHERE id = :id",
                new MapSqlParameterSource("id", rateeId));
        return new RatingDtos.RateResult(find(raterId, rateeId).orElseThrow(), (BigDecimal) agg.get("rating_avg"),
                ((Number) agg.get("rating_count")).intValue());
    }

    private void requireActive(long userId) {
        userRepository.findById(userId).filter(u -> !u.isDeleted() && u.getStatus() == UserStatus.ACTIVE)
                .orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));
    }
}
