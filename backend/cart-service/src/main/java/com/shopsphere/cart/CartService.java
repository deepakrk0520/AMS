package com.shopsphere.cart;

import java.util.UUID;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.shopsphere.common.error.ResourceNotFoundException;

/**
 * Every change locks the cart first, so that all changes of one cart happen one after another. Locking the items
 * themselves led to deadlocks: requests came to the same rows in a different order (P15-T03).
 */
@Service
@Transactional
public class CartService {

    private final CartItemRepository cartItems;
    private final ProductRepository products;
    private final JdbcClient jdbc;

    CartService(CartItemRepository cartItems, ProductRepository products, JdbcClient jdbc) {
        this.cartItems = cartItems;
        this.products = products;
        this.jdbc = jdbc;
    }

    @Transactional(readOnly = true)
    public CartResponse get(UUID customerId) {
        return CartResponse.from(cartItems.findByCustomerIdOrderByProductName(customerId));
    }

    /** Adding a product that is already in the cart increases its quantity. */
    public CartResponse add(UUID customerId, AddCartItemRequest request) {
        lock(customerId);
        Product product = products.findByIdAndActiveTrue(request.productId())
                .orElseThrow(() -> new ResourceNotFoundException("Product", request.productId()));
        cartItems.findByCustomerIdAndProductId(customerId, product.getId()).ifPresentOrElse(
                item -> item.setQuantity(item.getQuantity() + request.quantity()),
                () -> cartItems.save(new CartItem(customerId, product, request.quantity())));
        return get(customerId);
    }

    public CartResponse setQuantity(UUID customerId, UUID productId, int quantity) {
        lock(customerId);
        cartItems.findByCustomerIdAndProductId(customerId, productId)
                .orElseThrow(() -> new ResourceNotFoundException("Cart item", productId))
                .setQuantity(quantity);
        return get(customerId);
    }

    public CartResponse remove(UUID customerId, UUID productId) {
        lock(customerId);
        cartItems.deleteByCustomerIdAndProductId(customerId, productId);
        return get(customerId);
    }

    public void clear(UUID customerId) {
        lock(customerId);
        cartItems.deleteByCustomerId(customerId);
    }

    /**
     * Removes what was bought, and nothing that was added in the meantime. The checkout calls this directly, and the
     * event {@code order.placed} repeats it in case the call did not get through. Each order counts once.
     */
    void removePurchased(OrderPlaced order) {
        lock(order.customerId());
        boolean isNew = jdbc.sql("""
                insert into purchases (order_id, created_at) values (:orderId, now()) on conflict do nothing
                """).param("orderId", order.orderId()).update() == 1;
        if (isNew) {
            order.items().forEach(item -> removeQuantity(order.customerId(), item));
        }
    }

    private void removeQuantity(UUID customerId, OrderPlaced.Item bought) {
        cartItems.findByCustomerIdAndProductId(customerId, bought.productId()).ifPresent(item -> {
            if (item.getQuantity() > bought.quantity()) {
                item.setQuantity(item.getQuantity() - bought.quantity());
            } else {
                cartItems.delete(item);
            }
        });
    }

    /** Until the transaction ends, nobody else can change this cart. Reading goes on. */
    private void lock(UUID customerId) {
        jdbc.sql("insert into carts (customer_id) values (:id) on conflict do nothing")
                .param("id", customerId).update();
        jdbc.sql("select customer_id from carts where customer_id = :id for update")
                .param("id", customerId).query(UUID.class).single();
    }
}
