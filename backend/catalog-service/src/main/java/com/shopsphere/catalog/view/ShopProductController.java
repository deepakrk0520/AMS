package com.shopsphere.catalog.view;

import java.util.UUID;

import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.data.web.PagedModel;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Browsing is public. */
@RestController
@RequestMapping("/api/v1/products")
class ShopProductController {

    private final ShopProductService products;

    ShopProductController(ShopProductService products) {
        this.products = products;
    }

    @GetMapping
    PagedModel<ShopProductResponse> search(@RequestParam(defaultValue = "") String search,
            @RequestParam(required = false) UUID categoryId,
            @PageableDefault(size = 20, sort = { "name", "id" }) Pageable pageable) {
        return new PagedModel<>(products.search(search, categoryId, pageable));
    }

    @GetMapping("/{id}")
    ShopProductResponse get(@PathVariable UUID id) {
        return products.get(id);
    }
}
