package com.shopsphere.cart;

import java.math.BigDecimal;
import java.util.UUID;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/**
 * What the cart has to know about a product. A copy from catalog-service, kept up to date by {@link ProductCopies}.
 * So customers can use their cart even while catalog-service is down.
 */
@Entity
@Table(name = "products")
public class Product {

    @Id
    private UUID id;
    private String sku;
    private String name;
    private BigDecimal price;
    private boolean active;

    protected Product() {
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

    public BigDecimal getPrice() {
        return price;
    }

    public boolean isActive() {
        return active;
    }
}
