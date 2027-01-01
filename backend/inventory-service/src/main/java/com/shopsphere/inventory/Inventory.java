package com.shopsphere.inventory;

import java.util.UUID;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

/**
 * Stock of one product. SKU and name are a copy from catalog-service, kept up to date by {@link ProductCopies}.
 * Only the reorder level is changed through this class. Stock changes through {@link Stock}, which cannot oversell.
 */
@Entity
@Table(name = "inventory")
public class Inventory {

    @Id
    private UUID productId;
    @Column(updatable = false)
    private String sku;
    @Column(updatable = false)
    private String productName;
    @Column(updatable = false)
    private int quantity;
    private int reorderLevel;

    protected Inventory() {
    }

    public void setReorderLevel(int reorderLevel) {
        this.reorderLevel = reorderLevel;
    }

    public UUID getProductId() {
        return productId;
    }

    public String getSku() {
        return sku;
    }

    public String getProductName() {
        return productName;
    }

    public int getQuantity() {
        return quantity;
    }

    public int getReorderLevel() {
        return reorderLevel;
    }
}
