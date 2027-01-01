package com.shopsphere.identity.auth;

import java.util.UUID;

import com.shopsphere.identity.user.Role;
import com.shopsphere.identity.user.User;

/** Public view of a user. Never includes the password or its hash. */
public record UserResponse(UUID id, String firstName, String lastName, String email, Role role) {

    public static UserResponse from(User user) {
        return new UserResponse(user.getId(), user.getFirstName(), user.getLastName(), user.getEmail(),
                user.getRole());
    }
}
