package com.shopsphere.identity.customer;

import java.time.Instant;
import java.util.UUID;

import com.shopsphere.identity.user.User;

public record CustomerResponse(UUID id, String firstName, String lastName, String email, String phone,
        boolean enabled, Instant createdAt) {

    public static CustomerResponse from(User user) {
        return new CustomerResponse(user.getId(), user.getFirstName(), user.getLastName(), user.getEmail(),
                user.getPhone(), user.isEnabled(), user.getCreatedAt());
    }
}
