package com.shopsphere.api.inventory;

import java.util.UUID;

import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.MapsId;
import jakarta.persistence.OneToOne;
import jakarta.persistence.Table;

import com.shopsphere.api.product.Product;

/** Stock of one product. Shares its primary key with the product. */
@Entity
@Table(name = "inventory")
public class Inventory {

    @Id
    private UUID productId;

    @OneToOne(fetch = FetchType.LAZY)
    @MapsId
    @JoinColumn(name = "product_id")
    private Product product;

    /** Changed only through {@link InventoryRepository#changeStock}. */
    private int quantity;

    private int reorderLevel;

    protected Inventory() {
    }

    public Inventory(Product product) {
        this.product = product;
    }

    public void setReorderLevel(int reorderLevel) {
        this.reorderLevel = reorderLevel;
    }

    public UUID getProductId() {
        return productId;
    }

    public Product getProduct() {
        return product;
    }

    public int getQuantity() {
        return quantity;
    }

    public int getReorderLevel() {
        return reorderLevel;
    }
}
