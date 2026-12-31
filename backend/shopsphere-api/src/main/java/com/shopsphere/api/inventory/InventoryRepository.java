package com.shopsphere.api.inventory;

import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

public interface InventoryRepository extends JpaRepository<Inventory, UUID> {

    /** Checks and changes stock in one statement, so concurrent orders cannot oversell. Returns 0 if refused. */
    @Modifying
    @Query("""
            update Inventory i set i.quantity = i.quantity + :change
            where i.productId = :productId and i.quantity + :change >= 0
            """)
    int changeStock(UUID productId, int change);

    @EntityGraph(attributePaths = "product")
    @Query("select i from Inventory i where :lowStock = false or i.quantity <= i.reorderLevel")
    Page<Inventory> search(boolean lowStock, Pageable pageable);
}
