package com.shopsphere.order.checkout;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.client.DownstreamRefusalException;
import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.common.test.Caller;
import com.shopsphere.order.OrderServiceTest;
import com.shopsphere.order.client.CatalogClient.Product;
import com.shopsphere.order.client.PaymentClient.Payment;

/** The checkout saga: what happens when each step works, and when it fails. */
class CheckoutApiTest extends OrderServiceTest {

    @Test
    void checkoutReservesChargesAndReportsTheOrder() {
        Caller customer = newCustomer(product("Shirt", "20.00"), product("Socks", "4.50"));

        MvcTestResult order = checkout(customer, unique("key"));

        assertThat(order).hasStatus(201);
        assertThat(order).bodyJson().extractingPath("$.status").isEqualTo("PAID");
        assertThat(order).bodyJson().extractingPath("$.total").isEqualTo(24.5);
        assertThat(order).bodyJson().extractingPath("$.shippingAddress.city").isEqualTo("Pune");
        assertThat(order).bodyJson().extractingPath("$.items[0].productName").isEqualTo("Shirt");
        UUID id = UUID.fromString(read(order, "$.id"));
        verify(inventory).reserve(eq(id), any());
        verify(payments).charge(eq(id), any());
        verify(carts).removePurchased(eq(customer.id()), eq(id), any());
        eventually(() -> assertThat(sentEvents("order.placed", id)).singleElement().asString()
                .contains(customer.id().toString(), "24.50"));
    }

    @Test
    void repeatingACheckoutReturnsTheSameOrder() {
        Caller customer = newCustomer(product("Shirt", "20"));
        String first = read(checkout(customer, "same-key"), "$.id");
        String second = read(checkout(customer, "same-key"), "$.id");
        assertThat(second).isEqualTo(first);
        verify(payments, times(1)).charge(any(), any());
    }

    @Test
    void aDeclinedPaymentIsUndoneAndCanBeRetriedWithTheSameKey() {
        Caller customer = newCustomer(product("Shirt", "20"));
        given(payments.charge(any(), any()))
                .willThrow(new DownstreamRefusalException(HttpStatus.PAYMENT_REQUIRED, "Payment declined: no money"))
                .willReturn(new Payment("CAPTURED"));

        assertError(checkout(customer, "my-key"), 402, "Payment declined: no money");
        assertThat(statusesOf(customer)).containsExactly("PAYMENT_FAILED");
        verify(carts, never()).removePurchased(any(), any(), any());
        String failedOrder = read(get(customer, "/api/v1/orders"), "$.content[0].id");
        eventually(() -> assertThat(sentEvents("checkout.failed", failedOrder)).hasSize(1));

        assertThat(checkout(customer, "my-key")).hasStatus(201);
        assertThat(statusesOf(customer)).containsExactly("PAID", "PAYMENT_FAILED");
    }

    /** The answer of inventory-service can get lost, so the event is sent although perhaps nothing was reserved. */
    @Test
    void withoutStockNothingIsChargedAndEverythingIsUndone() {
        Caller customer = newCustomer(product("Scarce", "1"));
        willThrow(new DownstreamRefusalException(HttpStatus.CONFLICT, "Only 1 of Scarce in stock"))
                .given(inventory).reserve(any(), any());

        assertError(checkout(customer, unique("key")), 409, "Only 1 of Scarce in stock");

        verify(payments, never()).charge(any(), any());
        assertThat(statusesOf(customer)).isEmpty();
        assertThat(jdbc.sql("select count(*) from checkouts where customer_id = ?").param(customer.id())
                .query(Integer.class).single()).isZero();
    }

    @Test
    void ifAnotherServiceIsDownTheCustomerMayTryAgain() {
        Caller customer = newCustomer(product("Shirt", "20"));
        given(payments.charge(any(), any()))
                .willThrow(new ServiceUnavailableException("This is not possible right now", null));
        assertError(checkout(customer, unique("key")), 503, "This is not possible right now");
        assertThat(statusesOf(customer)).containsExactly("PAYMENT_FAILED");
    }

    /** The customer has paid. The event order.placed empties the cart later. */
    @Test
    void aMissingCartServiceDoesNotStopAPaidOrder() {
        Caller customer = newCustomer(product("Shirt", "20"));
        willThrow(new ServiceUnavailableException("down", null)).given(carts).removePurchased(any(), any(), any());
        assertThat(checkout(customer, unique("key"))).hasStatus(201);
        assertThat(statusesOf(customer)).containsExactly("PAID");
    }

    @Test
    void anEmptyCartAndAnInactiveProductAreRejected() {
        assertError(checkout(newCustomer(), unique("key")), 409, "Cart is empty");

        Product recalled = new Product(UUID.randomUUID(), "sku", "Recalled toy", BigDecimal.TEN, false);
        assertError(checkout(newCustomer(recalled), unique("key")), 409, "Recalled toy is no longer available");
    }

    @Test
    void idempotencyKeyIsRequired() {
        Caller customer = Caller.customer();
        assertThat(post(customer, "/api/v1/checkout", "{}")).hasStatus(400);
        assertError(checkout(customer, " "), 400, "Validation failed: idempotencyKey must not be blank");
    }

    @Test
    void doubleClickPlacesOneOrder() throws Exception {
        Caller customer = newCustomer(product("Shirt", "10"));
        given(payments.charge(any(), any())).willAnswer(call -> {
            Thread.sleep(500); // both clicks arrive during the payment
            return new Payment("CAPTURED");
        });
        Callable<Integer> click = () -> checkout(customer, unique("key")).getResponse().getStatus();
        assertThat(runTogether(List.of(click, click, click))).containsExactlyInAnyOrder(201, 409, 409);
        assertThat(statusesOf(customer)).containsExactly("PAID");
    }
}
