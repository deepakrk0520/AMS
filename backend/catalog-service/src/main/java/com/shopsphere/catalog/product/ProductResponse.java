package com.shopsphere.catalog.product;

import java.math.BigDecimal;
import java.util.UUID;

import com.shopsphere.catalog.category.CategoryResponse;

public record ProductResponse(UUID id, String sku, String name, String description, BigDecimal price,
        CategoryResponse category, boolean active) {

    public static ProductResponse from(Product product) {
        return new ProductResponse(product.getId(), product.getSku(), product.getName(), product.getDescription(),
                product.getPrice(), CategoryResponse.from(product.getCategory()), product.isActive());
    }
}
