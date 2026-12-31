package com.shopsphere.api.checkout;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;

import com.shopsphere.api.support.ApiIntegrationTest;

/** Simultaneous requests, each in its own database transaction. */
class CheckoutConcurrencyTest extends ApiIntegrationTest {

    @Test
    void stockIsNeverOversold() throws Exception {
        String productId = newProduct(newAdmin(), "Last ones", "10", 3);
        List<Callable<Integer>> buyers = IntStream.range(0, 8).mapToObj(i -> {
            Caller customer = newCustomer();
            addToCart(customer, productId, 1);
            return checkoutCall(customer, newAddress(customer));
        }).toList();

        assertThat(runTogether(buyers)).containsOnly(201, 409).filteredOn(s -> s == 201).hasSize(3);
        assertThat(stockOf(productId)).isZero();
    }

    @Test
    void doubleClickPlacesOneOrder() throws Exception {
        Caller customer = newCustomer();
        String productId = newProduct(newAdmin(), "Shirt", "10", 10);
        addToCart(customer, productId, 1);
        Callable<Integer> click = checkoutCall(customer, newAddress(customer));

        assertThat(runTogether(List.of(click, click, click))).containsExactlyInAnyOrder(201, 409, 409);
        assertThat(stockOf(productId)).isEqualTo(9);
    }

    @Test
    void buyersOfTheSameProductsInDifferentOrderDoNotDeadlock() throws Exception {
        Caller admin = newAdmin();
        String a = newProduct(admin, "A", "1", 100);
        String b = newProduct(admin, "B", "1", 100);
        List<Callable<Integer>> buyers = IntStream.range(0, 8).mapToObj(i -> {
            Caller customer = newCustomer();
            addToCart(customer, i % 2 == 0 ? a : b, 1);
            addToCart(customer, i % 2 == 0 ? b : a, 1);
            return checkoutCall(customer, newAddress(customer));
        }).toList();

        assertThat(runTogether(buyers)).containsOnly(201);
        assertThat(stockOf(a)).isEqualTo(92);
    }

    @Test
    void cancellingTwiceAtOnceReturnsStockOnce() throws Exception {
        Caller customer = newCustomer();
        String productId = newProduct(newAdmin(), "Shirt", "10", 10);
        String orderId = newOrder(customer, productId, 4);
        Callable<Integer> cancel = () -> post(customer, "/orders/" + orderId + "/cancel", "").getResponse().getStatus();

        assertThat(runTogether(List.of(cancel, cancel, cancel))).containsExactlyInAnyOrder(200, 409, 409);
        assertThat(stockOf(productId)).isEqualTo(10);
    }

    private Callable<Integer> checkoutCall(Caller customer, String addressId) {
        return () -> checkout(customer, unique("key"), addressId, "tok_visa").getResponse().getStatus();
    }

    private static List<Integer> runTogether(List<Callable<Integer>> calls) throws InterruptedException {
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
            return executor.invokeAll(calls).stream().map(Future::resultNow).toList();
        }
    }
}
