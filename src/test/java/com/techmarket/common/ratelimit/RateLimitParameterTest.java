package com.techmarket.common.ratelimit;

import com.techmarket.common.security.AuthUser;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class RateLimitParameterTest {

    @SuppressWarnings("unused")
    static class Sample {
        void byId(String note, long me) {
        }

        void byUser(AuthUser user) {
        }

        void wrongType(String me) {
        }
    }

    @Test
    void resolvesUserParameterByName() throws Exception {
        assertThat(RateLimitAspect.userParameterIndex(
                Sample.class.getDeclaredMethod("byId", String.class, long.class), "me")).isEqualTo(1);
        assertThat(RateLimitAspect.userParameterIndex(
                Sample.class.getDeclaredMethod("byUser", AuthUser.class), "user")).isZero();
    }

    @Test
    void rejectsMissingOrWrongTypedParameter() throws Exception {
        assertThatThrownBy(() -> RateLimitAspect.userParameterIndex(
                Sample.class.getDeclaredMethod("byId", String.class, long.class), "userId"))
                .isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> RateLimitAspect.userParameterIndex(
                Sample.class.getDeclaredMethod("wrongType", String.class), "me"))
                .isInstanceOf(IllegalStateException.class);
    }
}
