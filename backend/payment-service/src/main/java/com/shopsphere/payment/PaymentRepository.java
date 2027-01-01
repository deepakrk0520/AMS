package com.shopsphere.payment;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.NativeQuery;
import org.springframework.data.jpa.repository.Query;

interface PaymentRepository extends JpaRepository<Payment, UUID> {

    Optional<Payment> findByOrderIdAndCustomerId(UUID orderId, UUID customerId);

    @Query("select p.orderId from Payment p where p.status in (REFUND_PENDING, CANCEL_PENDING) order by p.createdAt")
    List<UUID> findOpen();

    /** Empty if another instance of this service works on the payment at this moment. */
    @NativeQuery("""
            select * from payments where order_id = :orderId and status in ('REFUND_PENDING', 'CANCEL_PENDING')
            for update skip locked
            """)
    Optional<Payment> lockOpen(UUID orderId);
}
