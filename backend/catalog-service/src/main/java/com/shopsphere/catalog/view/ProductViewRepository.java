package com.shopsphere.catalog.view;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.Repository;

/** Only for reading. */
interface ProductViewRepository extends Repository<ProductView, UUID> {

    Optional<ProductView> findByIdAndActiveTrue(UUID id);

    /** Without a search word, so that PostgreSQL can use the indexes for sorting. */
    @Query("select p from ProductView p where p.active = true and (:categoryId is null or p.categoryId = :categoryId)")
    Page<ProductView> findActive(UUID categoryId, Pageable pageable);

    @Query("""
            select p from ProductView p
            where p.active = true
              and (lower(p.name) like lower(concat('%', :search, '%'))
                   or lower(p.sku) like lower(concat('%', :search, '%')))
              and (:categoryId is null or p.categoryId = :categoryId)
            """)
    Page<ProductView> searchActive(String search, UUID categoryId, Pageable pageable);
}
