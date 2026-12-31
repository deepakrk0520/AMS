package com.shopsphere.api.messaging;

import java.time.Instant;
import java.util.UUID;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import org.hibernate.annotations.CreationTimestamp;

/** One event as JSON, waiting to be sent. */
@Entity
@Table(name = "outbox_messages")
class OutboxMessage {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    private String type;

    private String payload;

    @CreationTimestamp
    private Instant createdAt;

    private Instant publishedAt;

    protected OutboxMessage() {
    }

    OutboxMessage(String type, String payload) {
        this.type = type;
        this.payload = payload;
    }

    void markPublished() {
        publishedAt = Instant.now();
    }

    UUID getId() {
        return id;
    }

    String getType() {
        return type;
    }

    String getPayload() {
        return payload;
    }
}
