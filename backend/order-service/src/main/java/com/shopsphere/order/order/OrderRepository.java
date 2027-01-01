package com.shopsphere.order.order;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface OrderRepository extends JpaRepository<Order, UUID> {

    Page<Order> findByCustomerId(UUID customerId, Pageable pageable);

    Optional<Order> findByIdAndCustomerId(UUID id, UUID customerId);

    Optional<Order> findByCustomerIdAndIdempotencyKeyAndStatusNot(UUID customerId, String idempotencyKey,
            OrderStatus status);

    @Query("select o from Order o where :status is null or o.status = :status")
    Page<Order> search(OrderStatus status, Pageable pageable);
}
