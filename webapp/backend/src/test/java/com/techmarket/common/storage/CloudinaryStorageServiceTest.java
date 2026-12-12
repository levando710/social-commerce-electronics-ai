package com.techmarket.common.storage;

import com.techmarket.common.config.CloudinaryProperties;
import com.techmarket.common.exception.BusinessException;
import com.techmarket.common.exception.ErrorCode;
import com.techmarket.common.util.TimeProvider;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import java.io.IOException;
import java.time.Instant;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.hamcrest.Matchers.allOf;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withException;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

class CloudinaryStorageServiceTest {

    private static final String API = "https://api.cloudinary.com/v1_1/demo/image";
    private static final String KEY = "2026/12/abc.jpg";

    private final RestClient.Builder builder = RestClient.builder();
    private final MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
    private final LocalStorageService local = mock(LocalStorageService.class);
    private final CloudinaryStorageService storage = storage();

    @Test
    void signatureMatchesTheExampleInCloudinaryDocs() {
        assertThat(CloudinaryStorageService.sign(Map.of("timestamp", "1315060510", "public_id", "sample_image",
                "eager", "w_400,h_300,c_pad|w_260,h_200,c_crop"), "abcd"))
                .isEqualTo("bfd09f95f331f558cbd1320e67aa8d488770583e");
    }

    @Test
    void storeSendsTheBytesSignedAndNeverTheSecret() {
        String signature = CloudinaryStorageService.sign(
                Map.of("public_id", "techswap/2026/12/abc", "timestamp", "1000"), "top-secret");
        server.expect(requestTo(API + "/upload"))
                .andExpect(content().string(allOf(containsString("techswap/2026/12/abc\r\n"), containsString("image-bytes"),
                        containsString(signature), containsString("key-1"), not(containsString("top-secret")))))
                .andRespond(withSuccess("{}", MediaType.APPLICATION_JSON));

        assertThat(storage.store(KEY, "image-bytes".getBytes(), "image/jpeg"))
                .isEqualTo("https://res.cloudinary.com/demo/image/upload/v1/techswap/2026/12/abc.jpg");
        server.verify();
    }

    @Test
    void failedUploadIsReportedAsStorageUnavailable() {
        server.expect(requestTo(API + "/upload")).andRespond(withStatus(HttpStatus.UNAUTHORIZED));
        server.expect(requestTo(API + "/upload")).andRespond(withException(new IOException("offline")));
        for (int i = 0; i < 2; i++) {
            assertThatThrownBy(() -> storage.store(KEY, new byte[]{1}, "image/jpeg"))
                    .isInstanceOfSatisfying(BusinessException.class,
                            e -> assertThat(e.getCode()).isEqualTo(ErrorCode.STORAGE_UNAVAILABLE));
        }
    }

    @Test
    void deleteAlsoRemovesTheLocalCopyAndDoesNotFailWhenOffline() {
        server.expect(requestTo(API + "/destroy")).andExpect(content().string(containsString("techswap/2026/12/abc")))
                .andRespond(withSuccess("{\"result\":\"not found\"}", MediaType.APPLICATION_JSON));
        server.expect(requestTo(API + "/destroy")).andRespond(withException(new IOException("offline")));
        storage.delete(KEY);
        storage.delete("2026/12/other.png");
        verify(local).delete(KEY);
        verify(local).delete("2026/12/other.png");
        server.verify();
    }

    @Test
    void partialSettingsAreRejected() {
        assertThatThrownBy(() -> new CloudinaryProperties("demo", "", "", "techswap"))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(new CloudinaryProperties("", "", "", "techswap").configured()).isFalse();
        assertThat(new CloudinaryProperties("demo", "key-1", "top-secret", "techswap").toString())
                .doesNotContain("top-secret", "key-1");
    }

    private CloudinaryStorageService storage() {
        TimeProvider time = mock(TimeProvider.class);
        when(time.now()).thenReturn(Instant.ofEpochSecond(1000));
        return new CloudinaryStorageService(new CloudinaryProperties("demo", "key-1", "top-secret", "techswap"),
                local, time, builder);
    }
}
