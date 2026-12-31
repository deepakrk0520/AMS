package com.shopsphere.api.order;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import com.shopsphere.api.customer.PostalAddress;

public record OrderResponse(UUID id, UUID customerId, OrderStatus status, List<OrderItem> items, BigDecimal total,
        PostalAddress shippingAddress, Instant createdAt) {

    public static OrderResponse from(Order order) {
        return new OrderResponse(order.getId(), order.getCustomerId(), order.getStatus(),
                List.copyOf(order.getItems()), order.getTotal(), order.getShippingAddress(), order.getCreatedAt());
    }
}
