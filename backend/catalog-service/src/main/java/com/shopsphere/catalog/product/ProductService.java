package com.shopsphere.catalog.product;

import java.util.List;
import java.util.UUID;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.catalog.category.CategoryService;
import com.shopsphere.catalog.view.ProductViews;
import com.shopsphere.common.error.ResourceNotFoundException;

/** The command side of CQRS: changes products. Customers read from ProductView. */
@Service
@Transactional
public class ProductService {

    private final ProductRepository products;
    private final CategoryService categoryService;
    private final ProductViews views;
    private final ApplicationEventPublisher events;

    public ProductService(ProductRepository products, CategoryService categoryService, ProductViews views,
            ApplicationEventPublisher events) {
        this.products = products;
        this.categoryService = categoryService;
        this.views = views;
        this.events = events;
    }

    /** Includes deactivated products. */
    @Transactional(readOnly = true)
    public Page<ProductResponse> listAll(Pageable pageable) {
        return products.findAll(pageable).map(ProductResponse::from);
    }

    @Transactional(readOnly = true)
    public List<ProductResponse> find(List<UUID> ids) {
        return products.findByIdIn(ids).stream().map(ProductResponse::from).toList();
    }

    public ProductResponse create(ProductRequest request) {
        return save(new Product(request.sku(), request.name(), request.description(), request.price(),
                categoryService.find(request.categoryId())));
    }

    public ProductResponse update(UUID id, ProductRequest request) {
        Product product = find(id);
        product.update(request.sku(), request.name(), request.description(), request.price(),
                categoryService.find(request.categoryId()));
        return save(product);
    }

    public ProductResponse setActive(UUID id, boolean active) {
        Product product = find(id);
        product.setActive(active);
        return save(product);
    }

    /** One transaction for the product, the read model and the event. The flush raises the version before both. */
    private ProductResponse save(Product product) {
        Product saved = products.saveAndFlush(product);
        views.refreshProduct(saved.getId());
        events.publishEvent(ProductChanged.from(saved));
        return ProductResponse.from(saved);
    }

    private Product find(UUID id) {
        return products.findById(id).orElseThrow(() -> new ResourceNotFoundException("Product", id));
    }
}
