package com.shopsphere.inventory;

import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ResourceNotFoundException;

@Service
@Transactional
public class InventoryService {

    private final InventoryRepository inventories;
    private final Stock stock;

    public InventoryService(InventoryRepository inventories, Stock stock) {
        this.inventories = inventories;
        this.stock = stock;
    }

    @Transactional(readOnly = true)
    public Page<InventoryResponse> list(boolean lowStock, Pageable pageable) {
        return inventories.search(lowStock, pageable).map(InventoryResponse::from);
    }

    @Transactional(readOnly = true)
    public InventoryResponse get(UUID productId) {
        return InventoryResponse.from(find(productId));
    }

    @Transactional(readOnly = true)
    public AvailabilityResponse availability(UUID productId) {
        int quantity = find(productId).getQuantity();
        return new AvailabilityResponse(productId, quantity, quantity > 0);
    }

    public InventoryResponse setReorderLevel(UUID productId, int reorderLevel) {
        Inventory inventory = find(productId);
        inventory.setReorderLevel(reorderLevel);
        return InventoryResponse.from(inventory);
    }

    public InventoryResponse adjust(UUID productId, int change) {
        stock.change(productId, change);
        return get(productId);
    }

    private Inventory find(UUID productId) {
        return inventories.findById(productId)
                .orElseThrow(() -> new ResourceNotFoundException("Product", productId));
    }
}
