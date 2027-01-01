package com.shopsphere.customer;

import java.util.UUID;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.service.annotation.PutExchange;

/** The accounts in Keycloak. This service may manage people there, and nothing else. */
interface AccountClient {

    record Status(boolean enabled) {
    }

    /** A blocked person cannot sign in and gets no new tokens. The last token is valid for up to five minutes. */
    @PutExchange("/admin/realms/shopsphere/users/{id}")
    void update(@PathVariable UUID id, @RequestBody Status status);
}
