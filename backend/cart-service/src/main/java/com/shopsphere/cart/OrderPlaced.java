package com.shopsphere.cart;

import java.util.List;
import java.util.UUID;

/** What was bought. Arrives as a request from the checkout, and again as the event {@code order.placed}. */
record OrderPlaced(UUID orderId, UUID customerId, List<Item> items) {

    record Item(UUID productId, int quantity) {
    }
}
