package com.shopsphere.api.order;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface OrderRepository extends JpaRepository<Order, UUID> {

    Page<Order> findByCustomerId(UUID customerId, Pageable pageable);

    Optional<Order> findByIdAndCustomerId(UUID id, UUID customerId);

    Optional<Order> findByCustomerIdAndIdempotencyKey(UUID customerId, String idempotencyKey);

    /** Orders whose checkout never finished, for example because the API was stopped. */
    @Query("select o.id from Order o where o.status = PENDING and o.createdAt < :time")
    List<UUID> findPendingSince(Instant time);

    @Query("select o from Order o where :status is null or o.status = :status")
    Page<Order> search(OrderStatus status, Pageable pageable);
}
