package com.shopsphere.order.client;

import java.util.List;
import java.util.UUID;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.service.annotation.PutExchange;

import com.shopsphere.order.order.OrderPlaced.Item;

public interface InventoryClient {

    record Reservation(List<Item> items) {
    }

    @PutExchange("/internal/reservations/{orderId}")
    void reserve(@PathVariable UUID orderId, @RequestBody Reservation reservation);
}
