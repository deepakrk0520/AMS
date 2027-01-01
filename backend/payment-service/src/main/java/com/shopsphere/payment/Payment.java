package com.shopsphere.payment;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;
import org.springframework.data.domain.Persistable;

/** The payment of one order. It has the id of the order, so there can never be a second one. */
@Entity
@Table(name = "payments")
public class Payment implements Persistable<UUID> {

    @Id
    private UUID orderId;
    private UUID customerId;
    private BigDecimal amount;
    @Enumerated(EnumType.STRING)
    private PaymentStatus status;
    /** The provider's id for this charge. */
    private String reference;
    @CreationTimestamp
    private Instant createdAt;
    @UpdateTimestamp
    private Instant updatedAt;

    protected Payment() {
    }

    static Payment captured(UUID orderId, UUID customerId, BigDecimal amount, String reference) {
        Payment payment = new Payment();
        payment.orderId = orderId;
        payment.customerId = customerId;
        payment.amount = amount;
        payment.reference = reference;
        payment.status = PaymentStatus.CAPTURED;
        return payment;
    }

    /** Blocks the order, so that a charge that arrives too late is refused. */
    static Payment givenUp(UUID orderId) {
        Payment payment = new Payment();
        payment.orderId = orderId;
        payment.status = PaymentStatus.CANCEL_PENDING;
        return payment;
    }

    /** Can be repeated. */
    public void requestRefund() {
        if (status == PaymentStatus.CAPTURED) {
            status = PaymentStatus.REFUND_PENDING;
        }
    }

    public void setStatus(PaymentStatus status) {
        this.status = status;
    }

    /** A new payment must be inserted. Without this, Spring Data would look for an existing row and change it. */
    @Override
    public boolean isNew() {
        return createdAt == null;
    }

    @Override
    public UUID getId() {
        return orderId;
    }

    public UUID getCustomerId() {
        return customerId;
    }

    public BigDecimal getAmount() {
        return amount;
    }

    public PaymentStatus getStatus() {
        return status;
    }

    public String getReference() {
        return reference;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
