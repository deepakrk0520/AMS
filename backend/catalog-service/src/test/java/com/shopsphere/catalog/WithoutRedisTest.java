package com.shopsphere.catalog;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.test.context.TestPropertySource;

/** Nothing listens on port 1. The shop works without its cache, only slower. */
@TestPropertySource(properties = { "spring.data.redis.host=localhost", "spring.data.redis.port=1",
        "spring.data.redis.connect-timeout=500ms", "app.messaging.queue=shopsphere.without-redis",
        "spring.rabbitmq.username=guest", "spring.rabbitmq.password=guest" })
class WithoutRedisTest extends CatalogTest {

    @Test
    void productsCanBeReadAndChanged() {
        String id = newProduct("Lamp", "10");
        assertThat(getPublic("/api/v1/products/" + id)).hasStatusOk();
        assertThat(patch(ADMIN, "/api/v1/admin/products/" + id + "/status", "{\"active\": false}")).hasStatusOk();
        assertThat(getPublic("/api/v1/products/" + id)).hasStatus(404);
    }
}
