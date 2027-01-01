package com.shopsphere.catalog.product;

import java.util.List;
import java.util.UUID;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** For order-service: the prices of a checkout come from the write model, never from a copy that may be older. */
@RestController
class InternalProductController {

    private final ProductService productService;

    InternalProductController(ProductService productService) {
        this.productService = productService;
    }

    @GetMapping("/internal/products")
    List<ProductResponse> find(@RequestParam List<UUID> ids) {
        return productService.find(ids);
    }
}
