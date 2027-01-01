package com.shopsphere.order.checkout;

import java.util.UUID;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

/** The payment token stands in for card details, which never reach this API. */
public record CheckoutRequest(@NotNull UUID addressId, @NotBlank @Size(max = 100) String paymentToken) {
}
