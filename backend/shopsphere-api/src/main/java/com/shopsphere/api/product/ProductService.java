package com.shopsphere.api.product;

import java.util.UUID;

import org.springframework.cache.annotation.CacheEvict;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.cache.CacheNames;
import com.shopsphere.api.exception.ResourceNotFoundException;

@Service
@Transactional
public class ProductService {

    private final ProductRepository products;
    private final CategoryService categoryService;
    private final ApplicationEventPublisher events;

    public ProductService(ProductRepository products, CategoryService categoryService,
            ApplicationEventPublisher events) {
        this.products = products;
        this.categoryService = categoryService;
        this.events = events;
    }

    @Transactional(readOnly = true)
    public Page<ProductResponse> search(String search, UUID categoryId, Pageable pageable) {
        Page<Product> found = search.isBlank()
                ? products.findActive(categoryId, pageable)
                : products.searchActive(search, categoryId, pageable);
        return found.map(ProductResponse::from);
    }

    /** Cache-Aside: Redis first, then the database. The methods that change a product remove it again. */
    @Cacheable(CacheNames.PRODUCTS)
    @Transactional(readOnly = true)
    public ProductResponse get(UUID id) {
        return ProductResponse.from(getActive(id));
    }

    /** Admin view: includes deactivated products. */
    @Transactional(readOnly = true)
    public Page<ProductResponse> listAll(Pageable pageable) {
        return products.findAll(pageable).map(ProductResponse::from);
    }

    public ProductResponse create(ProductRequest request) {
        Product product = products.save(new Product(request.sku(), request.name(), request.description(),
                request.price(), categoryService.find(request.categoryId())));
        events.publishEvent(new ProductCreated(product));
        return ProductResponse.from(product);
    }

    @CacheEvict(cacheNames = CacheNames.PRODUCTS, key = "#id")
    public ProductResponse update(UUID id, ProductRequest request) {
        Product product = find(id);
        product.update(request.sku(), request.name(), request.description(), request.price(),
                categoryService.find(request.categoryId()));
        return ProductResponse.from(product);
    }

    @CacheEvict(cacheNames = CacheNames.PRODUCTS, key = "#id")
    public ProductResponse setActive(UUID id, boolean active) {
        Product product = find(id);
        product.setActive(active);
        return ProductResponse.from(product);
    }

    @Transactional(readOnly = true)
    public Product getActive(UUID id) {
        return products.findByIdAndActiveTrue(id).orElseThrow(() -> new ResourceNotFoundException("Product", id));
    }

    /** Also finds deactivated products. */
    public Product find(UUID id) {
        return products.findById(id).orElseThrow(() -> new ResourceNotFoundException("Product", id));
    }
}
