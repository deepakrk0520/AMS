package com.shopsphere.catalog.category;

import java.util.List;
import java.util.UUID;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.catalog.product.ProductRepository;
import com.shopsphere.catalog.view.ProductViews;
import com.shopsphere.common.error.ConflictException;
import com.shopsphere.common.error.ResourceNotFoundException;

@Service
@Transactional
public class CategoryService {

    private final CategoryRepository categories;
    private final ProductRepository products;
    private final ProductViews views;

    public CategoryService(CategoryRepository categories, ProductRepository products, ProductViews views) {
        this.categories = categories;
        this.products = products;
        this.views = views;
    }

    @Transactional(readOnly = true)
    public List<CategoryResponse> list() {
        return categories.findAllByOrderByName().stream().map(CategoryResponse::from).toList();
    }

    public CategoryResponse create(CategoryRequest request) {
        return CategoryResponse.from(categories.save(new Category(request.name(), request.description())));
    }

    public CategoryResponse update(UUID id, CategoryRequest request) {
        Category category = find(id);
        category.update(request.name(), request.description());
        categories.flush();
        views.refreshCategory(id);
        return CategoryResponse.from(category);
    }

    public void delete(UUID id) {
        Category category = find(id);
        if (products.existsByCategoryId(id)) {
            throw new ConflictException("Category %s still has products".formatted(category.getName()));
        }
        categories.delete(category);
    }

    public Category find(UUID id) {
        return categories.findById(id).orElseThrow(() -> new ResourceNotFoundException("Category", id));
    }
}
