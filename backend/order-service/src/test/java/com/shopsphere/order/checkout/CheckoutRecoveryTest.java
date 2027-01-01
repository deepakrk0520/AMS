package com.shopsphere.order.checkout;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.BDDMockito.given;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;

import com.shopsphere.common.client.DownstreamRefusalException;
import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.common.test.Caller;
import com.shopsphere.order.OrderServiceTest;
import com.shopsphere.order.client.PaymentClient.Payment;
import com.shopsphere.order.order.Order;
import com.shopsphere.order.order.OrderItem;
import com.shopsphere.order.order.PostalAddress;

/** order-service was stopped in the middle of a checkout. */
class CheckoutRecoveryTest extends OrderServiceTest {

    @Autowired
    private CheckoutSteps steps;
    @Autowired
    private CheckoutRecovery recovery;

    private final Caller customer = Caller.customer();
    private UUID orderId;

    @BeforeEach
    void interruptedCheckout() {
        orderId = steps.begin(customer.id());
    }

    private void placeOrder() {
        steps.place(new Order(orderId, customer.id(), "key",
                new PostalAddress("1 Main Road", null, "Pune", "Maharashtra", "411001", "India"),
                List.of(new OrderItem(UUID.randomUUID(), "sku", "Lamp", BigDecimal.TEN, 2))));
    }

    private void recover() {
        recovery.finishOlderThan(Instant.now().plusSeconds(1));
    }

    @Test
    void aPaidCheckoutIsCompleted() {
        placeOrder();
        given(payments.get(orderId)).willReturn(new Payment("CAPTURED"));
        recover();
        assertThat(statusesOf(customer)).containsExactly("PAID");
        eventually(() -> assertThat(sentEvents("order.placed", orderId)).hasSize(1));
    }

    @Test
    void anUnpaidCheckoutIsUndone() {
        placeOrder();
        given(payments.get(orderId)).willThrow(new DownstreamRefusalException(HttpStatus.NOT_FOUND, "No payment"));
        recover();
        assertThat(statusesOf(customer)).containsExactly("PAYMENT_FAILED");
        eventually(() -> assertThat(sentEvents("checkout.failed", orderId)).hasSize(1));
    }

    @Test
    void aCheckoutWithoutAnOrderIsUndone() {
        given(payments.get(orderId)).willThrow(new DownstreamRefusalException(HttpStatus.NOT_FOUND, "No payment"));
        recover();
        assertThat(steps.findStartedBefore(Instant.now())).doesNotContain(orderId);
        eventually(() -> assertThat(sentEvents("checkout.failed", orderId)).hasSize(1));
    }

    /** Nobody knows whether the customer has paid, so nothing is decided. */
    @Test
    void withoutPaymentServiceTheCheckoutWaits() {
        placeOrder();
        given(payments.get(orderId)).willThrow(new ServiceUnavailableException("down", null))
                .willReturn(new Payment("CAPTURED"));
        recover();
        assertThat(statusesOf(customer)).containsExactly("PENDING");
        recover();
        assertThat(statusesOf(customer)).containsExactly("PAID");
    }

    @Test
    void aYoungCheckoutIsLeftAlone() {
        recovery.finishOlderThan(Instant.now().minusSeconds(60));
        assertThat(steps.findStartedBefore(Instant.now().plusSeconds(1))).contains(orderId);
        steps.undo(orderId);
    }
}
