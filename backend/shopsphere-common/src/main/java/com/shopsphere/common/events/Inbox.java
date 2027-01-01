package com.shopsphere.common.events;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;

/**
 * Idempotent Consumer: remembers the ids of the handled events, in the same transaction as their effect. RabbitMQ
 * delivers an event at least once; together with this table every event takes effect exactly once.
 */
class Inbox {

    private final JdbcClient jdbc;

    Inbox(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** False if the event was handled before. */
    boolean add(String messageId) {
        return jdbc.sql("""
                insert into processed_messages (id, processed_at) values (:id::uuid, now()) on conflict do nothing
                """).param("id", messageId).update() == 1;
    }

    @Scheduled(cron = "0 0 3 * * *")
    void deleteOld() {
        jdbc.sql("delete from processed_messages where processed_at < now() - interval '30 days'").update();
    }
}
