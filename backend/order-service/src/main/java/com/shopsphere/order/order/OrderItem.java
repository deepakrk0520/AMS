package com.shopsphere.order.order;

import java.math.BigDecimal;
import java.util.UUID;

import jakarta.persistence.Embeddable;

/** Snapshot of a product at the moment it was ordered. */
@Embeddable
public record OrderItem(UUID productId, String sku, String productName, BigDecimal unitPrice, int quantity) {

    public BigDecimal lineTotal() {
        return unitPrice.multiply(BigDecimal.valueOf(quantity));
    }
}
