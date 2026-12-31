package com.shopsphere.api.inventory;

import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.data.web.PagedModel;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Availability is public. The {@code /admin} routes need the ADMIN role. */
@RestController
@RequestMapping("/api/v1")
public class InventoryController {

    private final InventoryService inventoryService;

    public InventoryController(InventoryService inventoryService) {
        this.inventoryService = inventoryService;
    }

    @GetMapping("/products/{productId}/availability")
    public AvailabilityResponse availability(@PathVariable UUID productId) {
        return inventoryService.availability(productId);
    }

    @GetMapping("/admin/inventory")
    public PagedModel<InventoryResponse> list(@RequestParam(defaultValue = "false") boolean lowStock,
            @PageableDefault(size = 20, sort = { "product.name", "productId" }) Pageable pageable) {
        return new PagedModel<>(inventoryService.list(lowStock, pageable));
    }

    @GetMapping("/admin/inventory/{productId}")
    public InventoryResponse get(@PathVariable UUID productId) {
        return inventoryService.get(productId);
    }

    @PostMapping("/admin/inventory/{productId}/adjustments")
    public InventoryResponse adjust(@PathVariable UUID productId, @Valid @RequestBody StockChangeRequest request) {
        return inventoryService.adjust(productId, request.change());
    }

    @PutMapping("/admin/inventory/{productId}/reorder-level")
    public InventoryResponse setReorderLevel(@PathVariable UUID productId,
            @Valid @RequestBody ReorderLevelRequest request) {
        return inventoryService.setReorderLevel(productId, request.reorderLevel());
    }
}
