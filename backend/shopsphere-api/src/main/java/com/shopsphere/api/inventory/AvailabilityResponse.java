package com.shopsphere.api.inventory;

import java.util.UUID;

/** What shoppers may see about stock. */
public record AvailabilityResponse(UUID productId, int quantity, boolean inStock) {
}
