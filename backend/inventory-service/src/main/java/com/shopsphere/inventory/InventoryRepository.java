package com.shopsphere.inventory;

import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

interface InventoryRepository extends JpaRepository<Inventory, UUID> {

    @Query("select i from Inventory i where :lowStock = false or i.quantity <= i.reorderLevel")
    Page<Inventory> search(boolean lowStock, Pageable pageable);
}
