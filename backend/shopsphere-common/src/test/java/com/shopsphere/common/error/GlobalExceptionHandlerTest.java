package com.shopsphere.common.error;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.http.converter.json.Jackson2ObjectMapperBuilder;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

class GlobalExceptionHandlerTest {

    @RestController
    static class ThrowingController {

        @GetMapping("/boom")
        void boom() {
            throw new IllegalStateException("secret internal detail");
        }

        @GetMapping("/unavailable")
        void unavailable() {
            throw new ServiceUnavailableException("Please try again", new IOException("payment-service: refused"));
        }
    }

    private final MockMvcTester shop = MockMvcTester.of(List.of(new ThrowingController()),
            builder -> builder.setControllerAdvice(new GlobalExceptionHandler()).build())
            .withHttpMessageConverters(List.of(
                    new MappingJackson2HttpMessageConverter(Jackson2ObjectMapperBuilder.json().build())));

    @Test
    void anUnexpectedErrorDoesNotShowItsReason() {
        MvcTestResult result = shop.get().uri("/boom").exchange();

        assertThat(result).hasStatus(500);
        assertThat(result).bodyJson().extractingPath("$.message").isEqualTo("An unexpected error occurred");
        assertThat(result).bodyJson().extractingPath("$.path").isEqualTo("/boom");
    }

    @Test
    @ExtendWith(OutputCaptureExtension.class)
    void onlyTheLogNamesTheServiceThatDidNotAnswer(CapturedOutput log) {
        MvcTestResult result = shop.get().uri("/unavailable").exchange();

        assertThat(result).hasStatus(503);
        assertThat(result).bodyJson().extractingPath("$.message").isEqualTo("Please try again");
        assertThat(log).contains("ServiceUnavailableException: payment-service: refused");
    }
}
