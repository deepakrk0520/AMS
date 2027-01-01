package com.shopsphere.common.error;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import org.junit.jupiter.api.Test;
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
    }

    @Test
    void anUnexpectedErrorDoesNotShowItsReason() {
        MvcTestResult result = MockMvcTester.of(List.of(new ThrowingController()),
                builder -> builder.setControllerAdvice(new GlobalExceptionHandler()).build())
                .withHttpMessageConverters(List.of(
                        new MappingJackson2HttpMessageConverter(Jackson2ObjectMapperBuilder.json().build())))
                .get().uri("/boom").exchange();

        assertThat(result).hasStatus(500);
        assertThat(result).bodyJson().extractingPath("$.message").isEqualTo("An unexpected error occurred");
        assertThat(result).bodyJson().extractingPath("$.path").isEqualTo("/boom");
    }
}
