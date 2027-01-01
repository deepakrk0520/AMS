package com.shopsphere.order.order;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

import com.shopsphere.common.events.IntegrationEvent;

/** Published when an order has been paid. cart-service removes the items from the cart. */
public record OrderPlaced(UUID orderId, UUID customerId, BigDecimal total, List<Item> items)
        implements IntegrationEvent {

    public record Item(UUID productId, int quantity) {
    }

    public static OrderPlaced from(Order order) {
        return new OrderPlaced(order.getId(), order.getCustomerId(), order.getTotal(), order.getItems().stream()
                .map(item -> new Item(item.productId(), item.quantity())).toList());
    }

    @Override
    public String type() {
        return "order.placed";
    }
}
