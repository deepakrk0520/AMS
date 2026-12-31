package com.shopsphere.api.cache;

/** Central list of cache names. Add new names here and give them a TTL in application.properties if needed. */
public final class CacheNames {

    /** Products as customers see them, by id. */
    public static final String PRODUCTS = "products";

    private CacheNames() {
    }
}
