package com.shopsphere.api.order;

import static com.shopsphere.api.order.OrderStatus.CANCELLED;
import static com.shopsphere.api.order.OrderStatus.DELIVERED;
import static com.shopsphere.api.order.OrderStatus.PAID;
import static com.shopsphere.api.order.OrderStatus.SHIPPED;
import static org.assertj.core.api.Assertions.assertThat;

import java.util.Arrays;
import java.util.List;

import org.junit.jupiter.api.Test;

class OrderStatusTest {

    @Test
    void onlyTheseTransitionsAreAllowed() {
        assertThat(nextOf(PAID)).containsExactly(SHIPPED, CANCELLED);
        assertThat(nextOf(SHIPPED)).containsExactly(DELIVERED);
        assertThat(nextOf(DELIVERED)).isEmpty();
        assertThat(nextOf(CANCELLED)).isEmpty();
    }

    private static List<OrderStatus> nextOf(OrderStatus status) {
        return Arrays.stream(OrderStatus.values()).filter(status::canBecome).toList();
    }
}
