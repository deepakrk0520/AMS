package com.shopsphere.order.order;

import jakarta.persistence.Embeddable;

/** The address as it was when the order was placed. */
@Embeddable
public record PostalAddress(String line1, String line2, String city, String state, String postalCode,
        String country) {
}
