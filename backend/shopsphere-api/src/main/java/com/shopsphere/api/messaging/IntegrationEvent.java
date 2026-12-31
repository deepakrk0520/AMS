package com.shopsphere.api.messaging;

/**
 * An event that leaves the application. Publish it inside a transaction like any other Spring event;
 * {@link Outbox} makes sure that it reaches RabbitMQ.
 */
public interface IntegrationEvent {

    /** The routing key, for example {@code order.cancelled}. Consumers rely on it, so it must not change. */
    String type();
}
