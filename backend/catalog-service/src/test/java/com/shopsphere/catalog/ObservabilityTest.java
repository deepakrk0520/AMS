package com.shopsphere.catalog;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.httpBasic;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.actuate.observability.AutoConfigureObservability;
import org.springframework.test.context.TestPropertySource;

import com.shopsphere.common.test.Caller;

/** What Prometheus and the people who look at the logs rely on. */
@AutoConfigureObservability
@TestPropertySource(properties = "management.otlp.tracing.export.enabled=false")
class ObservabilityTest extends CatalogTest {

    @Test
    void prometheusGetsTheMetricsThatTheDashboardsUse() {
        getPublic("/api/v1/products/" + newProduct("Lamp", "10"));
        get(Caller.customer(), "/api/v1/admin/products");

        String metrics = new String(mvc.get().uri("/actuator/prometheus").with(httpBasic("prometheus",
                "test-password")).exchange().getResponse().getContentAsByteArray());

        assertThat(metrics).contains("jvm_memory_used_bytes", "jvm_threads_live_threads",
                "hikaricp_connections_active", "hikaricp_connections_acquire_seconds",
                "http_server_requests_seconds_count", "status=\"403\"", "lettuce_command_completion_seconds",
                "cache_gets_total", "shopsphere_outbox_waiting", "application=\"catalog-service\"");
    }

    @Test
    void everythingElseIsClosed() {
        assertThat(getPublic("/actuator/prometheus")).hasStatus(401);
        assertThat(mvc.get().uri("/actuator/prometheus").with(httpBasic("prometheus", "wrong"))).hasStatus(401);
        assertThat(get(ADMIN, "/actuator/prometheus")).hasStatus(401);
        assertThat(getPublic("/actuator/info")).hasStatusOk();
        for (String path : new String[] { "env", "beans", "heapdump", "configprops", "loggers" }) {
            assertThat(get(ADMIN, "/actuator/" + path)).as(path).hasStatus(404);
        }
    }

    @Test
    void healthShowsTheDatabaseWithoutDetails() {
        assertThat(getPublic("/actuator/health")).hasStatusOk().bodyJson()
                .extractingPath("$.components.db").asMap().containsOnlyKeys("status");
    }

    @Test
    void everyAnswerHasARequestId() {
        assertThat(requestId("trace-me-123")).isEqualTo("trace-me-123");
        assertThat(requestId("bad id\twith junk")).matches("[0-9a-f-]{36}");
        assertThat(getPublic("/api/v1/admin/products").getResponse().getHeader("X-Request-Id")).isNotBlank();
    }

    private String requestId(String sent) {
        return mvc.get().uri("/api/v1/categories").header("X-Request-Id", sent).exchange().getResponse()
                .getHeader("X-Request-Id");
    }
}
