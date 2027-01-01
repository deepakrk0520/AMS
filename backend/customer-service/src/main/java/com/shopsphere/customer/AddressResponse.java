package com.shopsphere.customer;

import java.util.UUID;

public record AddressResponse(UUID id, PostalAddress address) {

    public static AddressResponse from(Address address) {
        return new AddressResponse(address.getId(), address.getPostalAddress());
    }
}
