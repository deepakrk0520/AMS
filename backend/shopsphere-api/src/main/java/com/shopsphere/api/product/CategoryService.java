package com.shopsphere.api.product;

import java.util.List;
import java.util.UUID;

import org.springframework.cache.annotation.CacheEvict;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.cache.CacheNames;
import com.shopsphere.api.exception.ConflictException;
import com.shopsphere.api.exception.ResourceNotFoundException;

@Service
@Transactional
public class CategoryService {

    private final CategoryRepository categories;
    private final ProductRepository products;

    public CategoryService(CategoryRepository categories, ProductRepository products) {
        this.categories = categories;
        this.products = products;
    }

    @Transactional(readOnly = true)
    public List<CategoryResponse> list() {
        return categories.findAllByOrderByName().stream().map(CategoryResponse::from).toList();
    }

    public CategoryResponse create(CategoryRequest request) {
        return CategoryResponse.from(categories.save(new Category(request.name(), request.description())));
    }

    /** Every cached product contains its category. */
    @CacheEvict(cacheNames = CacheNames.PRODUCTS, allEntries = true)
    public CategoryResponse update(UUID id, CategoryRequest request) {
        Category category = find(id);
        category.update(request.name(), request.description());
        return CategoryResponse.from(category);
    }

    public void delete(UUID id) {
        Category category = find(id);
        if (products.existsByCategoryId(id)) {
            throw new ConflictException("Category %s still has products".formatted(category.getName()));
        }
        categories.delete(category);
    }

    Category find(UUID id) {
        return categories.findById(id).orElseThrow(() -> new ResourceNotFoundException("Category", id));
    }
}
