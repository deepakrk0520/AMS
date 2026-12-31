package com.shopsphere.api.inventory;

import java.util.UUID;

public record InventoryResponse(UUID productId, String sku, String productName, int quantity, int reorderLevel,
        boolean lowStock) {

    public static InventoryResponse from(Inventory inventory) {
        return new InventoryResponse(inventory.getProductId(), inventory.getProduct().getSku(),
                inventory.getProduct().getName(), inventory.getQuantity(), inventory.getReorderLevel(),
                inventory.getQuantity() <= inventory.getReorderLevel());
    }
}
