package com.shopsphere.inventory;

import java.util.UUID;

import com.shopsphere.common.events.IntegrationEvent;

/**
 * Published when a product is sold out, or can be bought again. Not for every change of the quantity: nobody needs
 * it, and every purchase would empty the cache of catalog-service.
 */
record AvailabilityChanged(UUID productId, boolean inStock, long version) implements IntegrationEvent {

    @Override
    public String type() {
        return "availability.changed";
    }
}
