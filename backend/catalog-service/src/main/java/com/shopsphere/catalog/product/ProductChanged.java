package com.shopsphere.catalog.product;

import java.math.BigDecimal;
import java.util.UUID;

import com.shopsphere.common.events.IntegrationEvent;

/**
 * Published when a product is new or has changed. It carries the whole state that others need, so they keep a copy
 * and do not have to ask (Event-Carried State Transfer). The version tells them which of two events is newer.
 */
public record ProductChanged(UUID productId, String sku, String name, BigDecimal price, boolean active, long version)
        implements IntegrationEvent {

    static ProductChanged from(Product product) {
        return new ProductChanged(product.getId(), product.getSku(), product.getName(), product.getPrice(),
                product.isActive(), product.getVersion());
    }

    @Override
    public String type() {
        return "product.changed";
    }
}
