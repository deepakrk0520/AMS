package com.shopsphere.catalog.view;

import java.util.UUID;

/** An event from inventory-service: a product is sold out, or can be bought again. */
public record AvailabilityChanged(UUID productId, boolean inStock, long version) {
}
