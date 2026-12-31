package com.shopsphere.api.order;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;
import jakarta.persistence.Version;

import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;

import com.shopsphere.api.customer.PostalAddress;
import com.shopsphere.api.exception.ConflictException;

@Entity
@Table(name = "orders")
public class Order {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    private UUID customerId;

    /** Chosen by the client; repeating a checkout with the same key returns this order. Empty after a failure. */
    private String idempotencyKey;

    @Enumerated(EnumType.STRING)
    private OrderStatus status = OrderStatus.PENDING;

    private BigDecimal total;

    @Embedded
    private PostalAddress shippingAddress;

    @ElementCollection
    @CollectionTable(name = "order_items", joinColumns = @JoinColumn(name = "order_id"))
    @OrderBy("productId") // stock is always changed in this order, which prevents deadlocks
    private List<OrderItem> items;

    @CreationTimestamp
    private Instant createdAt;

    @UpdateTimestamp
    private Instant updatedAt;

    /** Rejects the slower of two simultaneous status changes, such as ship and cancel. */
    @Version
    private long version;

    protected Order() {
    }

    public Order(UUID customerId, String idempotencyKey, PostalAddress shippingAddress, List<OrderItem> items) {
        this.customerId = customerId;
        this.idempotencyKey = idempotencyKey;
        this.shippingAddress = shippingAddress;
        this.items = items;
        this.total = items.stream().map(OrderItem::lineTotal).reduce(BigDecimal.ZERO, BigDecimal::add);
    }

    public void changeStatus(OrderStatus next) {
        if (!status.canBecome(next)) {
            throw new ConflictException("Order is %s and cannot become %s".formatted(status, next));
        }
        status = next;
    }

    /** Gives the idempotency key back, so that the customer can try again with it. */
    public void failPayment() {
        changeStatus(OrderStatus.PAYMENT_FAILED);
        idempotencyKey = null;
    }

    public UUID getId() {
        return id;
    }

    public UUID getCustomerId() {
        return customerId;
    }

    public OrderStatus getStatus() {
        return status;
    }

    public BigDecimal getTotal() {
        return total;
    }

    public PostalAddress getShippingAddress() {
        return shippingAddress;
    }

    public List<OrderItem> getItems() {
        return items;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
