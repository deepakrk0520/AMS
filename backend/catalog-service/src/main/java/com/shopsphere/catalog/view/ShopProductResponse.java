package com.shopsphere.catalog.view;

import java.math.BigDecimal;
import java.util.UUID;

import com.shopsphere.catalog.category.CategoryResponse;

/** A product in the shop. */
public record ShopProductResponse(UUID id, String sku, String name, String description, BigDecimal price,
        CategoryResponse category, boolean active, boolean inStock) {

    static ShopProductResponse from(ProductView view) {
        return new ShopProductResponse(view.getId(), view.getSku(), view.getName(), view.getDescription(),
                view.getPrice(), new CategoryResponse(view.getCategoryId(), view.getCategoryName(),
                        view.getCategoryDescription()), view.isActive(), view.isInStock());
    }
}
