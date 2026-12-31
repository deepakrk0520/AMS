package com.shopsphere.api.cart;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import jakarta.persistence.LockModeType;

import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

public interface CartItemRepository extends JpaRepository<CartItem, UUID> {

    @EntityGraph(attributePaths = "product")
    List<CartItem> findByCustomerIdOrderByProductName(UUID customerId);

    Optional<CartItem> findByCustomerIdAndProductId(UUID customerId, UUID productId);

    /** Row locks make a second, simultaneous checkout wait and then find the cart empty. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from CartItem c where c.customerId = :customerId order by c.product.id")
    List<CartItem> lockByCustomerId(UUID customerId);

    void deleteByCustomerIdAndProductId(UUID customerId, UUID productId);

    void deleteByCustomerId(UUID customerId);
}
