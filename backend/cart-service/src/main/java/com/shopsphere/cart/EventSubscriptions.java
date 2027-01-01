package com.shopsphere.cart;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.shopsphere.cart.ProductCopies.ProductChanged;
import com.shopsphere.common.events.EventHandler;

@Configuration
class EventSubscriptions {

    @Bean
    EventHandler<ProductChanged> productChanged(ProductCopies copies) {
        return new EventHandler<>("product.changed", ProductChanged.class, copies::update);
    }

    @Bean
    EventHandler<OrderPlaced> orderPlaced(CartService carts) {
        return new EventHandler<>("order.placed", OrderPlaced.class, carts::removePurchased);
    }
}
