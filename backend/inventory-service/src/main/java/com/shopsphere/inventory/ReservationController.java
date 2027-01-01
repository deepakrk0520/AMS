package com.shopsphere.inventory;

import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

/** For order-service. PUT with the id of the order, so the request can be repeated after a lost answer. */
@RestController
class ReservationController {

    private final Reservations reservations;

    ReservationController(Reservations reservations) {
        this.reservations = reservations;
    }

    @PutMapping("/internal/reservations/{orderId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void reserve(@PathVariable UUID orderId, @RequestBody ReservationRequest request) {
        reservations.reserve(orderId, request.items());
    }
}
