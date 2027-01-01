package com.shopsphere.cart;

import java.util.List;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.shopsphere.cart.OrderPlaced.Item;

/** For order-service. */
@RestController
@RequestMapping("/internal/carts/{customerId}")
class InternalCartController {

    private final CartService cartService;

    InternalCartController(CartService cartService) {
        this.cartService = cartService;
    }

    @GetMapping
    List<Item> items(@PathVariable UUID customerId) {
        return cartService.get(customerId).items().stream()
                .map(line -> new Item(line.productId(), line.quantity())).toList();
    }

    @PutMapping("/purchases/{orderId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void removePurchased(@PathVariable UUID customerId, @PathVariable UUID orderId, @RequestBody List<Item> items) {
        cartService.removePurchased(new OrderPlaced(orderId, customerId, items));
    }
}
