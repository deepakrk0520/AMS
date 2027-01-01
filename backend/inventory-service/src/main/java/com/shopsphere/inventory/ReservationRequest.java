package com.shopsphere.inventory;

import java.util.List;
import java.util.UUID;

/** What one order needs. */
record ReservationRequest(List<Item> items) {

    record Item(UUID productId, int quantity) {
    }
}
