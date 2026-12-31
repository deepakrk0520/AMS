package com.shopsphere.api.messaging;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.NativeQuery;
import org.springframework.data.jpa.repository.Query;

interface OutboxRepository extends JpaRepository<OutboxMessage, UUID> {

    /** Skips rows that another instance of the API is sending at this moment. */
    @NativeQuery("""
            select * from {h-schema}outbox_messages where published_at is null
            order by created_at limit 50 for update skip locked
            """)
    List<OutboxMessage> lockWaiting();

    long countByPublishedAtIsNull();

    @Modifying
    @Query("delete from OutboxMessage m where m.publishedAt < :time")
    void deletePublishedBefore(Instant time);
}
