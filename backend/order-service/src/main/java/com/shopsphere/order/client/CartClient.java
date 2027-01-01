package com.shopsphere.order.client;

import java.util.List;
import java.util.UUID;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.service.annotation.GetExchange;
import org.springframework.web.service.annotation.PutExchange;

import com.shopsphere.order.order.OrderPlaced.Item;

public interface CartClient {

    @GetExchange("/internal/carts/{customerId}")
    List<Item> items(@PathVariable UUID customerId);

    @PutExchange("/internal/carts/{customerId}/purchases/{orderId}")
    void removePurchased(@PathVariable UUID customerId, @PathVariable UUID orderId, @RequestBody List<Item> items);
}
