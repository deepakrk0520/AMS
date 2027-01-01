package com.shopsphere.inventory;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;

/** The part of inventory-service in the checkout saga. */
class ReservationTest extends InventoryTest {

    private final UUID orderId = UUID.randomUUID();

    private MvcTestResult reserve(UUID orderId, String... quantitiesAndProducts) {
        String items = IntStream.range(0, quantitiesAndProducts.length / 2).mapToObj(i -> """
                {"quantity": %s, "productId": "%s"}""".formatted(quantitiesAndProducts[2 * i],
                quantitiesAndProducts[2 * i + 1])).collect(Collectors.joining(","));
        return put(Caller.service(), "/internal/reservations/" + orderId, "{\"items\": [" + items + "]}");
    }

    @Test
    void anOrderTakesItsStockOnceEvenIfTheRequestIsRepeated() {
        String lamp = newProduct("Lamp", 10);
        assertThat(reserve(orderId, "2", lamp)).hasStatus(204);
        assertThat(reserve(orderId, "2", lamp)).hasStatus(204);
        assertThat(stockOf(lamp)).isEqualTo(8);
    }

    @Test
    void allItemsOrNone() {
        String plenty = newProduct("Plenty", 10);
        String scarce = newProduct("Scarce", 1);
        assertError(reserve(orderId, "2", plenty, "2", scarce), 409, "Only 1 of Scarce in stock");
        assertThat(stockOf(plenty)).isEqualTo(10);

        // The failed attempt has left nothing behind.
        assertThat(reserve(orderId, "2", plenty, "1", scarce)).hasStatus(204);
    }

    @Test
    void aFailedCheckoutAndACancelledOrderGiveTheStockBackOnce() {
        String lamp = newProduct("Lamp", 10);
        UUID cancelled = UUID.randomUUID();
        reserve(orderId, "2", lamp);
        reserve(cancelled, "3", lamp);

        UUID messageId = UUID.randomUUID();
        receive("checkout.failed", "{\"orderId\": \"%s\"}".formatted(orderId), messageId);
        receive("checkout.failed", "{\"orderId\": \"%s\"}".formatted(orderId), messageId);
        receive("checkout.failed", "{\"orderId\": \"%s\"}".formatted(orderId));
        receive("order.cancelled", "{\"orderId\": \"%s\"}".formatted(cancelled));

        eventually(() -> assertThat(stockOf(lamp)).isEqualTo(10));
    }

    @Test
    void aReservationThatArrivesAfterItsReleaseIsRefused() {
        String lamp = newProduct("Lamp", 10);
        receive("checkout.failed", "{\"orderId\": \"%s\"}".formatted(orderId));
        eventually(() -> assertThat(jdbc.sql("select status from reservations where order_id = ?").param(orderId)
                .query(String.class).list()).containsExactly("RELEASED"));

        assertThat(reserve(orderId, "1", lamp)).hasStatus(409);
        assertThat(stockOf(lamp)).isEqualTo(10);
    }

    @Test
    void stockIsNeverOversold() throws Exception {
        String last = newProduct("Last ones", 3);
        List<Callable<Integer>> orders = IntStream.range(0, 8).<Callable<Integer>>mapToObj(
                i -> () -> reserve(UUID.randomUUID(), "1", last).getResponse().getStatus()).toList();
        assertThat(runTogether(orders)).containsOnly(204, 409).filteredOn(status -> status == 204).hasSize(3);
        assertThat(stockOf(last)).isZero();
    }

    @Test
    void ordersOfTheSameProductsInDifferentOrderDoNotDeadlock() throws Exception {
        String a = newProduct("A", 100);
        String b = newProduct("B", 100);
        List<Callable<Integer>> orders = IntStream.range(0, 20).<Callable<Integer>>mapToObj(i -> () -> (i % 2 == 0
                ? reserve(UUID.randomUUID(), "1", a, "1", b)
                : reserve(UUID.randomUUID(), "1", b, "1", a)).getResponse().getStatus()).toList();
        assertThat(runTogether(orders)).containsOnly(204);
        assertThat(stockOf(a)).isEqualTo(80);
    }
}
