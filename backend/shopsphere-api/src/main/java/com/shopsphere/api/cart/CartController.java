package com.shopsphere.api.cart;

import java.util.UUID;

import jakarta.validation.Valid;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

/** The signed-in customer's own cart. */
@RestController
@RequestMapping("/api/v1/cart")
public class CartController {

    private final CartService cartService;

    public CartController(CartService cartService) {
        this.cartService = cartService;
    }

    @GetMapping
    public CartResponse get(Authentication authentication) {
        return cartService.get(authentication.getName());
    }

    @PostMapping("/items")
    public CartResponse add(Authentication authentication, @Valid @RequestBody AddCartItemRequest request) {
        return cartService.add(authentication.getName(), request);
    }

    @PutMapping("/items/{productId}")
    public CartResponse setQuantity(Authentication authentication, @PathVariable UUID productId,
            @Valid @RequestBody UpdateCartItemRequest request) {
        return cartService.setQuantity(authentication.getName(), productId, request.quantity());
    }

    @DeleteMapping("/items/{productId}")
    public CartResponse remove(Authentication authentication, @PathVariable UUID productId) {
        return cartService.remove(authentication.getName(), productId);
    }

    @DeleteMapping
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void clear(Authentication authentication) {
        cartService.clear(authentication.getName());
    }
}
