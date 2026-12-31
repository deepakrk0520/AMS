package com.shopsphere.api.cart;

import java.util.List;
import java.util.UUID;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.api.customer.CustomerService;
import com.shopsphere.api.exception.ResourceNotFoundException;
import com.shopsphere.api.product.Product;
import com.shopsphere.api.product.ProductService;

@Service
@Transactional
public class CartService {

    private final CartItemRepository cartItems;
    private final CustomerService customerService;
    private final ProductService productService;

    public CartService(CartItemRepository cartItems, CustomerService customerService,
            ProductService productService) {
        this.cartItems = cartItems;
        this.customerService = customerService;
        this.productService = productService;
    }

    @Transactional(readOnly = true)
    public CartResponse get(String email) {
        return cartOf(customerService.idOf(email));
    }

    /** Adding a product that is already in the cart increases its quantity. */
    public CartResponse add(String email, AddCartItemRequest request) {
        UUID customerId = customerService.idOf(email);
        Product product = productService.getActive(request.productId());
        add(customerId, product, request.quantity());
        return cartOf(customerId);
    }

    private void add(UUID customerId, Product product, int quantity) {
        cartItems.findByCustomerIdAndProductId(customerId, product.getId()).ifPresentOrElse(
                item -> item.setQuantity(item.getQuantity() + quantity),
                () -> cartItems.save(new CartItem(customerId, product, quantity)));
    }

    public CartResponse setQuantity(String email, UUID productId, int quantity) {
        UUID customerId = customerService.idOf(email);
        cartItems.findByCustomerIdAndProductId(customerId, productId)
                .orElseThrow(() -> new ResourceNotFoundException("Cart item", productId))
                .setQuantity(quantity);
        return cartOf(customerId);
    }

    public CartResponse remove(String email, UUID productId) {
        UUID customerId = customerService.idOf(email);
        cartItems.deleteByCustomerIdAndProductId(customerId, productId);
        return cartOf(customerId);
    }

    public void clear(String email) {
        clear(customerService.idOf(email));
    }

    public void clear(UUID customerId) {
        cartItems.deleteByCustomerId(customerId);
    }

    /** Adds items again after a failed checkout. The customer may have filled the cart anew in the meantime. */
    public void putBack(UUID customerId, UUID productId, int quantity) {
        add(customerId, productService.find(productId), quantity);
    }

    /** Items for checkout, locked until the surrounding transaction ends. */
    public List<CartItem> lockItems(UUID customerId) {
        return cartItems.lockByCustomerId(customerId);
    }

    private CartResponse cartOf(UUID customerId) {
        return CartResponse.from(cartItems.findByCustomerIdOrderByProductName(customerId));
    }
}
