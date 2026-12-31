package com.shopsphere.api.inventory;

import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.event.EventListener;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.exception.ConflictException;
import com.shopsphere.api.exception.ResourceNotFoundException;
import com.shopsphere.api.product.ProductCreated;

@Service
@Transactional
public class InventoryService {

    private static final Logger log = LoggerFactory.getLogger(InventoryService.class);

    private final InventoryRepository inventories;

    public InventoryService(InventoryRepository inventories) {
        this.inventories = inventories;
    }

    /** Every new product starts with an empty stock record. */
    @EventListener
    public void onProductCreated(ProductCreated event) {
        inventories.save(new Inventory(event.product()));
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
        changeStock(productId, change);
        return get(productId);
    }

    /** Adds ({@code change > 0}) or takes ({@code change < 0}) stock. */
    public void changeStock(UUID productId, int change) {
        if (inventories.changeStock(productId, change) == 0) {
            Inventory inventory = find(productId);
            throw new ConflictException("Only %d of %s in stock"
                    .formatted(inventory.getQuantity(), inventory.getProduct().getName()));
        }
        log.info("Stock changed: productId={}, change={}", productId, change);
    }

    private Inventory find(UUID productId) {
        return inventories.findById(productId)
                .orElseThrow(() -> new ResourceNotFoundException("Product", productId));
    }
}
