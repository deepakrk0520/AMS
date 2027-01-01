package com.shopsphere.inventory;

import java.util.UUID;

/** What shoppers may see about stock. */
public record AvailabilityResponse(UUID productId, int quantity, boolean inStock) {
}
