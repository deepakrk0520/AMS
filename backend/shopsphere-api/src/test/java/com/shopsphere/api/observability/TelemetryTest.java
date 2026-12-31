package com.shopsphere.api.observability;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;

import java.time.Duration;
import java.util.List;
import java.util.concurrent.TimeUnit;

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
import org.springframework.test.context.TestPropertySource;

import com.shopsphere.api.support.ApiIntegrationTest;

/** One checkout must leave the right numbers and one connected trace. */
@AutoConfigureObservability
@TestPropertySource(properties = "management.otlp.tracing.export.enabled=false")
@Import(TelemetryTest.InMemoryExport.class)
class TelemetryTest extends ApiIntegrationTest {

    @Autowired
    private MeterRegistry metrics;
    @Autowired
    private InMemorySpanExporter exporter;
    @Autowired
    private SdkTracerProvider tracerProvider;

    @Test
    void onlySuccessfulCheckoutsCountAsOrders() {
        String product = newProduct(newAdmin(), "Lamp", "10.00", 5);
        Caller customer = newCustomer();
        double orders = metrics.get("shopsphere.order.value").summary().count();
        double revenue = metrics.get("shopsphere.order.value").summary().totalAmount();
        double cancelled = metrics.get("shopsphere.orders.cancelled").counter().count();

        addToCart(customer, product, 1);
        assertThat(checkout(customer, "declined", newAddress(customer), "tok_declined")).hasStatus(402);
        assertThat(metrics.get("shopsphere.order.value").summary().count()).isEqualTo((long) orders);
        assertThat(metrics.get("shopsphere.payment.charge").tag("error", "PaymentDeclinedException").timer().count())
                .isPositive();

        String order = newOrder(customer, product, 1);
        assertThat(metrics.get("shopsphere.order.value").summary().count()).isEqualTo((long) orders + 1);
        assertThat(metrics.get("shopsphere.order.value").summary().totalAmount()).isEqualTo(revenue + 20);

        assertThat(post(customer, "/orders/" + order + "/cancel", "")).hasStatusOk();
        assertThat(metrics.get("shopsphere.orders.cancelled").counter().count()).isEqualTo(cancelled + 1);
    }

    @Test
    void oneCheckoutIsOneTraceFromRequestToSql() {
        String product = newProduct(newAdmin(), "Lamp", "10.00", 5);
        newOrder(newCustomer(), product, 1);

        String traceId = finishedSpans().stream()
                .filter(span -> span.getName().equals("checkout-service#checkout"))
                .findFirst().orElseThrow().getTraceId();
        assertThat(finishedSpans()).filteredOn(span -> span.getTraceId().equals(traceId))
                .extracting(SpanData::getName)
                .contains("http post /api/v1/checkout", "payment-service#charge", "query");
    }

    @Test
    void theTraceOfACancellationGoesOnBehindRabbitMq() {
        String product = newProduct(newAdmin(), "Lamp", "10.00", 5);
        Caller customer = newCustomer();
        post(customer, "/orders/" + newOrder(customer, product, 1) + "/cancel", "");

        await().atMost(Duration.ofSeconds(20)).untilAsserted(() -> {
            List<SpanData> spans = finishedSpans();
            String traceId = spans.stream().filter(span -> span.getName().equals("http post /api/v1/orders/{id}/cancel"))
                    .findFirst().orElseThrow().getTraceId();
            assertThat(spans).filteredOn(span -> span.getTraceId().equals(traceId))
                    .extracting(SpanData::getName).contains("api-test.payments receive");
        });
    }

    @Test
    void actuatorRequestsAreNotTraced() {
        assertThat(mvc.get().uri("/actuator/info")).hasStatusOk();
        assertThat(finishedSpans()).extracting(SpanData::getName).noneMatch(name -> name.contains("actuator"));
    }

    @Test
    void backgroundJobsAreNotTraced() throws InterruptedException {
        finishedSpans();
        exporter.reset();
        Thread.sleep(3_000); // the outbox relay runs every second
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
