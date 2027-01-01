package com.shopsphere.cart;

import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.shopsphere.common.security.CustomerId;

/** The signed-in customer's own cart. */
@RestController
@RequestMapping("/api/v1/cart")
public class CartController {

    private final CartService cartService;

    public CartController(CartService cartService) {
        this.cartService = cartService;
    }

    @GetMapping
    public CartResponse get(@CustomerId UUID customerId) {
        return cartService.get(customerId);
    }

    @PostMapping("/items")
    public CartResponse add(@CustomerId UUID customerId, @Valid @RequestBody AddCartItemRequest request) {
        return cartService.add(customerId, request);
    }

    @PutMapping("/items/{productId}")
    public CartResponse setQuantity(@CustomerId UUID customerId, @PathVariable UUID productId,
            @Valid @RequestBody UpdateCartItemRequest request) {
        return cartService.setQuantity(customerId, productId, request.quantity());
    }

    @DeleteMapping("/items/{productId}")
    public CartResponse remove(@CustomerId UUID customerId, @PathVariable UUID productId) {
        return cartService.remove(customerId, productId);
    }

    @DeleteMapping
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void clear(@CustomerId UUID customerId) {
        cartService.clear(customerId);
    }
}
