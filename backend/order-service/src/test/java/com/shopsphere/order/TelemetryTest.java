package com.shopsphere.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;

import java.util.List;
import java.util.concurrent.TimeUnit;

import io.micrometer.core.instrument.DistributionSummary;
import io.micrometer.core.instrument.MeterRegistry;
import io.opentelemetry.sdk.testing.exporter.InMemorySpanExporter;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.data.SpanData;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.actuate.observability.AutoConfigureObservability;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.TestPropertySource;

import com.shopsphere.common.client.DownstreamRefusalException;
import com.shopsphere.common.test.Caller;

/** One checkout must leave the right numbers and one connected trace. */
@AutoConfigureObservability
@TestPropertySource(properties = "management.otlp.tracing.export.enabled=false")
@Import(TelemetryTest.InMemoryExport.class)
class TelemetryTest extends OrderServiceTest {

    @Autowired
    private MeterRegistry metrics;
    @Autowired
    private InMemorySpanExporter exporter;
    @Autowired
    private SdkTracerProvider tracerProvider;

    @Test
    void onlySuccessfulCheckoutsCountAsOrders() {
        DistributionSummary orders = metrics.get("shopsphere.order.value").summary();
        long countBefore = orders.count();
        double totalBefore = orders.totalAmount();
        Caller customer = newCustomer(product("Lamp", "20"));

        given(payments.charge(any(), any()))
                .willThrow(new DownstreamRefusalException(HttpStatus.PAYMENT_REQUIRED, "Payment declined"))
                .willReturn(null);
        assertThat(checkout(customer, unique("key"))).hasStatus(402);
        assertThat(orders.count()).isEqualTo(countBefore);

        newOrder(customer);
        assertThat(orders.count()).isEqualTo(countBefore + 1);
        assertThat(orders.totalAmount()).isEqualTo(totalBefore + 20);
    }

    @Test
    void theTraceOfACheckoutGoesOnInTheEvent() {
        String orderId = newOrder(newCustomer(product("Lamp", "10")));

        String traceParent = jdbc.sql("""
                select trace_parent from outbox_messages where type = 'order.placed' and payload like '%' || ? || '%'
                """).param(orderId).query(String.class).single();

        String traceId = traceParent.split("-")[1];
        assertThat(finishedSpans()).filteredOn(span -> span.getTraceId().equals(traceId))
                .extracting(SpanData::getName).contains("http post /api/v1/checkout", "query");
    }

    @Test
    void healthChecksAndBackgroundJobsAreNotTraced() throws InterruptedException {
        finishedSpans();
        exporter.reset();
        assertThat(mvc.get().uri("/actuator/health")).hasStatusOk();
        Thread.sleep(2_500); // the outbox relay runs every second
        assertThat(finishedSpans()).extracting(SpanData::getName).isEmpty();
    }

    private List<SpanData> finishedSpans() {
        tracerProvider.forceFlush().join(10, TimeUnit.SECONDS);
        return exporter.getFinishedSpanItems();
    }

    /** Replaces the export to Tempo. */
    @TestConfiguration
    static class InMemoryExport {

        @Bean
        InMemorySpanExporter spanExporter() {
            return InMemorySpanExporter.create();
        }
    }
}
