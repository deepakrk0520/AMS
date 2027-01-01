package com.shopsphere.catalog.view;

import java.util.UUID;

import org.springframework.cache.annotation.Cacheable;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.catalog.cache.CacheNames;
import com.shopsphere.common.error.ResourceNotFoundException;

/** The query side of CQRS: what customers read. ProductService is the command side. */
@Service
@Transactional(readOnly = true)
public class ShopProductService {

    private final ProductViewRepository views;

    ShopProductService(ProductViewRepository views) {
        this.views = views;
    }

    public Page<ShopProductResponse> search(String search, UUID categoryId, Pageable pageable) {
        Page<ProductView> found = search.isBlank()
                ? views.findActive(categoryId, pageable)
                : views.searchActive(search, categoryId, pageable);
        return found.map(ShopProductResponse::from);
    }

    /** Cache-Aside: Redis first, then the database. {@link ProductCache} removes what has changed. */
    @Cacheable(CacheNames.PRODUCTS)
    public ShopProductResponse get(UUID id) {
        return views.findByIdAndActiveTrue(id).map(ShopProductResponse::from)
                .orElseThrow(() -> new ResourceNotFoundException("Product", id));
    }
}
