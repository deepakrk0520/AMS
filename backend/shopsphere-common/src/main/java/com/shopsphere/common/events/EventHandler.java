package com.shopsphere.common.events;

import java.util.function.Consumer;

/**
 * A bean of this type subscribes the service to one kind of event. Each service declares its own small record with
 * only the fields that it needs, and ignores the others. So a publisher can add fields without asking anybody.
 *
 * @param type the routing key, for example {@code order.cancelled}
 * @param action runs in a transaction, exactly once per event
 */
public record EventHandler<T>(String type, Class<T> payload, Consumer<T> action) {
}
