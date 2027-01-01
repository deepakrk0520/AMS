package com.shopsphere.order.client;

import java.util.UUID;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.service.annotation.GetExchange;

import com.shopsphere.order.order.PostalAddress;

public interface IdentityClient {

    @GetExchange("/internal/customers/{customerId}/addresses/{addressId}")
    PostalAddress address(@PathVariable UUID customerId, @PathVariable UUID addressId);
}
