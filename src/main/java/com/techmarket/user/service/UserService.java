package com.techmarket.user.service;

import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.post.service.PostQueryService;
import com.techmarket.post.service.ViewerContext;
import com.techmarket.rating.service.RatingEligibilityService;
import com.techmarket.social.service.FollowService;
import com.techmarket.upload.entity.UploadPurpose;
import com.techmarket.upload.service.UploadService;
import com.techmarket.user.dto.UserDtos;
import com.techmarket.user.dto.UserProfileResponse;
import com.techmarket.user.entity.User;
import com.techmarket.user.entity.UserStatus;
import com.techmarket.user.repository.UserRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class UserService {

    private final UserRepository userRepository;
    private final UploadService uploadService;
    private final FollowService followService;
    private final PostQueryService postQueryService;
    private final RatingEligibilityService ratingEligibility;

    public UserService(UserRepository userRepository, UploadService uploadService, FollowService followService,
                       PostQueryService postQueryService, RatingEligibilityService ratingEligibility) {
        this.userRepository = userRepository;
        this.uploadService = uploadService;
        this.followService = followService;
        this.postQueryService = postQueryService;
        this.ratingEligibility = ratingEligibility;
    }

    /** USER-01. */
    @Transactional
    public UserProfileResponse updateProfile(long userId, UserDtos.UpdateProfile req) {
        User u = userRepository.findById(userId).orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED));
        u.setFullName(req.fullName().trim());
        u.setBio(blankToNull(req.bio()));
        u.setPhone(blankToNull(req.phone()));
        u.setLocation(blankToNull(req.location()));
        userRepository.flush();
        return UserProfileResponse.from(u);
    }

    /** USER-02. */
    @Transactional
    public UserDtos.Images updateImages(long userId, UserDtos.UpdateImages req) {
        if (req.avatarUrl() == null && req.coverUrl() == null) {
            throw BusinessException.validation("avatarUrl", "Cần ít nhất avatarUrl hoặc coverUrl");
        }
        User u = userRepository.findById(userId).orElseThrow(() -> new BusinessException(ErrorCode.UNAUTHORIZED));
        if (req.avatarUrl() != null) {
            uploadService.assertOwnedUrls(userId, List.of(req.avatarUrl()), UploadPurpose.AVATAR);
            u.setAvatarUrl(req.avatarUrl());
        }
        if (req.coverUrl() != null) {
            uploadService.assertOwnedUrls(userId, List.of(req.coverUrl()), UploadPurpose.COVER);
            u.setCoverUrl(req.coverUrl());
        }
        return new UserDtos.Images(u.getAvatarUrl(), u.getCoverUrl());
    }

    /**
     * User xem được: tồn tại, chưa xóa, ACTIVE (kể cả với Admin — Q13) và không có quan hệ chặn hai chiều (Q3).
     * Không xem được → 404 USER_NOT_FOUND.
     */
    @Transactional(readOnly = true)
    public User requireViewable(long userId, ViewerContext v) {
        User u = userRepository.findById(userId)
                .filter(x -> !x.isDeleted() && x.getStatus() == UserStatus.ACTIVE)
                .orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));
        if (v.blockedIds().contains(userId)) {
            throw new BusinessException(ErrorCode.USER_NOT_FOUND);
        }
        return u;
    }

    /** USER-03. */
    @Transactional(readOnly = true)
    public UserDtos.PublicProfile profile(long userId, ViewerContext v) {
        User u = requireViewable(userId, v);
        UserDtos.Relationship rel = null;
        if (!v.isGuest() && v.viewerId() != userId) {
            boolean following = followService.isFollowing(v.viewerId(), userId);
            boolean followedBy = followService.isFollowing(userId, v.viewerId());
            rel = new UserDtos.Relationship(following, followedBy, following && followedBy,
                    ratingEligibility.canRate(v.viewerId(), userId));
        }
        return new UserDtos.PublicProfile(u.getId(), u.getFullName(), u.getAvatarUrl(), u.getCoverUrl(), u.getBio(),
                u.getLocation(), u.getRatingAvg(), u.getRatingCount(), followService.count("following_id", userId),
                followService.count("follower_id", userId), postQueryService.countUserPosts(v, userId), rel);
    }

    private static String blankToNull(String s) {
        return s == null || s.isBlank() ? null : s.trim();
    }
}
