package com.shopsphere.api.product;

import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.data.web.PagedModel;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

/** Browsing is public. The {@code /admin} routes need the ADMIN role (see SecurityConfig). */
@RestController
@RequestMapping("/api/v1")
public class ProductController {

    private final ProductService productService;

    public ProductController(ProductService productService) {
        this.productService = productService;
    }

    @GetMapping("/products")
    public PagedModel<ProductResponse> search(@RequestParam(defaultValue = "") String search,
            @RequestParam(required = false) UUID categoryId,
            @PageableDefault(size = 20, sort = { "name", "id" }) Pageable pageable) {
        return new PagedModel<>(productService.search(search, categoryId, pageable));
    }

    @GetMapping("/products/{id}")
    public ProductResponse get(@PathVariable UUID id) {
        return productService.get(id);
    }

    @GetMapping("/admin/products")
    public PagedModel<ProductResponse> listAll(
            @PageableDefault(size = 20, sort = { "name", "id" }) Pageable pageable) {
        return new PagedModel<>(productService.listAll(pageable));
    }

    @PostMapping("/admin/products")
    @ResponseStatus(HttpStatus.CREATED)
    public ProductResponse create(@Valid @RequestBody ProductRequest request) {
        return productService.create(request);
    }

    @PutMapping("/admin/products/{id}")
    public ProductResponse update(@PathVariable UUID id, @Valid @RequestBody ProductRequest request) {
        return productService.update(id, request);
    }

    @PatchMapping("/admin/products/{id}/status")
    public ProductResponse setActive(@PathVariable UUID id, @Valid @RequestBody ProductStatusRequest request) {
        return productService.setActive(id, request.active());
    }
}
