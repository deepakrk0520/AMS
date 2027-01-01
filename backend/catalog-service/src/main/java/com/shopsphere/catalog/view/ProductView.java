package com.shopsphere.catalog.view;

import java.math.BigDecimal;
import java.util.UUID;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/**
 * A product as customers see it: everything for the product list in one row, without joins (read model of CQRS).
 * Nobody edits it. {@link ProductViews} derives it from the products, the categories and the stock.
 */
@Entity
@Table(name = "product_views")
public class ProductView {

    @Id
    private UUID id;
    private String sku;
    private String name;
    private String description;
    private BigDecimal price;
    private UUID categoryId;
    private String categoryName;
    private String categoryDescription;
    private boolean active;
    private boolean inStock;

    protected ProductView() {
    }

    public UUID getId() {
        return id;
    }

    public String getSku() {
        return sku;
    }

    public String getName() {
        return name;
    }

    public String getDescription() {
        return description;
    }

    public BigDecimal getPrice() {
        return price;
    }

    public UUID getCategoryId() {
        return categoryId;
    }

    public String getCategoryName() {
        return categoryName;
    }

    public String getCategoryDescription() {
        return categoryDescription;
    }

    public boolean isActive() {
        return active;
    }

    public boolean isInStock() {
        return inStock;
    }
}
