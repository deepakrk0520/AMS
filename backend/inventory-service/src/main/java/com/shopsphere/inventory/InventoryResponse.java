package com.shopsphere.inventory;

import java.util.UUID;

public record InventoryResponse(UUID productId, String sku, String productName, int quantity, int reorderLevel,
        boolean lowStock) {

    public static InventoryResponse from(Inventory inventory) {
        return new InventoryResponse(inventory.getProductId(), inventory.getSku(), inventory.getProductName(),
                inventory.getQuantity(), inventory.getReorderLevel(),
                inventory.getQuantity() <= inventory.getReorderLevel());
    }
}
