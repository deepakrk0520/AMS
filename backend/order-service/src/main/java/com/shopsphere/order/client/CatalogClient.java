package com.shopsphere.order.client;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.service.annotation.GetExchange;

public interface CatalogClient {

    /** The part of the answer that matters here. */
    record Product(UUID id, String sku, String name, BigDecimal price, boolean active) {
    }

    @GetExchange("/internal/products")
    List<Product> products(@RequestParam List<UUID> ids);
}
