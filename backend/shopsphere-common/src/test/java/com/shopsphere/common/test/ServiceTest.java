package com.shopsphere.common.test;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.UUID;

import com.jayway.jsonpath.JsonPath;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

/**
 * Base for the tests of one service: the whole service with its real settings, database, RabbitMQ and Redis, but
 * without the other services. Every test creates its own data, so rows left by other tests do not matter.
 */
@SpringBootTest
@TestPropertySource(properties = {
        "CONFIG_SOURCE=file:../config-service/src/main/resources/service-config/application.properties,"
                + "file:../config-service/src/main/resources/service-config/${spring.application.name}.properties",
        "spring.cloud.config.enabled=false",
        "eureka.client.enabled=false",
        "spring.datasource.hikari.maximum-pool-size=5",
        "app.messaging.retry-delay-ms=1000",
        "app.security.actuator.password=test-password" })
@AutoConfigureMockMvc
public abstract class ServiceTest {

    @Autowired
    protected MockMvcTester mvc;

    @DynamicPropertySource
    static void containers(DynamicPropertyRegistry properties) {
        TestEnvironment.register(properties);
    }

    protected static String unique(String prefix) {
        return prefix + "-" + UUID.randomUUID();
    }

    protected MvcTestResult get(Caller caller, String path) {
        return send(HttpMethod.GET, caller, path, "");
    }

    protected MvcTestResult post(Caller caller, String path, String json) {
        return send(HttpMethod.POST, caller, path, json);
    }

    protected MvcTestResult put(Caller caller, String path, String json) {
        return send(HttpMethod.PUT, caller, path, json);
    }

    protected MvcTestResult patch(Caller caller, String path, String json) {
        return send(HttpMethod.PATCH, caller, path, json);
    }

    protected MvcTestResult delete(Caller caller, String path) {
        return send(HttpMethod.DELETE, caller, path, "");
    }

    private MvcTestResult send(HttpMethod method, Caller caller, String path, String json) {
        return mvc.method(method).uri(path)
                .header("Authorization", "Bearer " + caller.token())
                .contentType(MediaType.APPLICATION_JSON).content(json)
                .exchange();
    }

    protected static <T> T read(MvcTestResult result, String path) {
        return JsonPath.read(new String(result.getResponse().getContentAsByteArray()), path);
    }

    protected static void assertError(MvcTestResult result, int status, String message) {
        assertThat(result).hasStatus(status);
        assertThat(result).bodyJson().extractingPath("$.message").isEqualTo(message);
    }
}
