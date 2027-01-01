package com.shopsphere.identity.customer;

import java.util.UUID;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

/** For order-service. The gateway has no route to {@code /internal}. */
@RestController
class InternalCustomerController {

    private final CustomerService customerService;

    InternalCustomerController(CustomerService customerService) {
        this.customerService = customerService;
    }

    @GetMapping("/internal/customers/{customerId}/addresses/{addressId}")
    PostalAddress address(@PathVariable UUID customerId, @PathVariable UUID addressId) {
        return customerService.findAddress(customerId, addressId).getPostalAddress();
    }
}
