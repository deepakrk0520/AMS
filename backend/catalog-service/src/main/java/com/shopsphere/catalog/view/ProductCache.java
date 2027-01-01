package com.shopsphere.catalog.view;

import java.util.UUID;

import org.springframework.cache.annotation.CacheEvict;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionalEventListener;

import com.shopsphere.catalog.cache.CacheNames;

/**
 * Removes changed products from Redis, but only after the change is saved. Otherwise another request could read the
 * old product in between and put it back. If Redis is down, the change still succeeds (see CacheErrorLogger).
 */
@Component
class ProductCache {

    record ProductRefreshed(UUID productId) {
    }

    record CategoryRefreshed() {
    }

    @TransactionalEventListener
    @CacheEvict(cacheNames = CacheNames.PRODUCTS, key = "#event.productId()")
    public void remove(ProductRefreshed event) {
        // The annotation does the work.
    }

    @TransactionalEventListener
    @CacheEvict(cacheNames = CacheNames.PRODUCTS, allEntries = true)
    public void removeAll(CategoryRefreshed event) {
        // The annotation does the work.
    }
}
