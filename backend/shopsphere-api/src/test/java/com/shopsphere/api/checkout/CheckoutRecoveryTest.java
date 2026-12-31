package com.shopsphere.api.checkout;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import com.shopsphere.api.order.Order;
import com.shopsphere.api.support.ApiIntegrationTest;

class CheckoutRecoveryTest extends ApiIntegrationTest {

    @Autowired
    private CheckoutSteps steps;
    @Autowired
    private CheckoutRecovery recovery;

    @Test
    void aCheckoutThatNeverFinishedIsUndone() {
        String productId = newProduct(newAdmin(), "Lamp", "10", 5);
        Caller customer = newCustomer();
        addToCart(customer, productId, 2);
        // The first step only, as if the API had been stopped during the payment.
        Order order = steps.begin(customer.id(), unique("key"), UUID.fromString(newAddress(customer)));
        assertThat(stockOf(productId)).isEqualTo(3);
        addToCart(customer, productId, 1);

        recovery.undoOlderThan(Instant.now().plusSeconds(1));

        assertThat(get(customer, "/orders/" + order.getId()))
                .bodyJson().extractingPath("$.status").isEqualTo("PAYMENT_FAILED");
        assertThat(stockOf(productId)).isEqualTo(5);
        List<Integer> quantities = read(get(customer, "/cart"), "$.items[*].quantity");
        assertThat(quantities).containsExactly(3);
    }
}
