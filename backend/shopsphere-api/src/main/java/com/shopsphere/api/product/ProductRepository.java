package com.shopsphere.api.product;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface ProductRepository extends JpaRepository<Product, UUID> {

    /** Without a search word, so that PostgreSQL can use the indexes for sorting. */
    @EntityGraph(attributePaths = "category")
    @Query("select p from Product p where p.active = true and (:categoryId is null or p.category.id = :categoryId)")
    Page<Product> findActive(UUID categoryId, Pageable pageable);

    @EntityGraph(attributePaths = "category")
    @Query("""
            select p from Product p
            where p.active = true
              and (lower(p.name) like lower(concat('%', :search, '%'))
                   or lower(p.sku) like lower(concat('%', :search, '%')))
              and (:categoryId is null or p.category.id = :categoryId)
            """)
    Page<Product> searchActive(String search, UUID categoryId, Pageable pageable);

    @Override
    @EntityGraph(attributePaths = "category")
    Page<Product> findAll(Pageable pageable);

    Optional<Product> findByIdAndActiveTrue(UUID id);

    boolean existsByCategoryId(UUID categoryId);
}
