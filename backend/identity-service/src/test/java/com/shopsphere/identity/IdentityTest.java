package com.shopsphere.identity;

import static org.assertj.core.api.Assertions.assertThat;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.ServiceTest;
import com.shopsphere.identity.user.Role;
import com.shopsphere.identity.user.User;
import com.shopsphere.identity.user.UserRepository;

/** Helpers for the tests of this service. */
abstract class IdentityTest extends ServiceTest {

    static final String ADDRESS = """
            {"line1": "1 Main Street", "city": "Pune", "state": "MH", "postalCode": "411001", "country": "India"}""";

    @Autowired
    UserRepository users;

    Caller newCustomer() {
        return newUser(Role.CUSTOMER);
    }

    Caller newAdmin() {
        return newUser(Role.ADMIN);
    }

    private Caller newUser(Role role) {
        User user = users.save(new User("Test", "User", unique("user") + "@example.com", "unused", role));
        return Caller.person(user.getId(), role.name());
    }

    String emailOf(Caller caller) {
        return users.findById(caller.id()).orElseThrow().getEmail();
    }

    String newAddress(Caller customer) {
        MvcTestResult result = post(customer, "/api/v1/customers/me/addresses", ADDRESS);
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }

    MvcTestResult postPublic(String path, String json) {
        return mvc.post().uri(path).contentType(MediaType.APPLICATION_JSON).content(json).exchange();
    }

    MvcTestResult register(String email, String password) {
        return postPublic("/api/v1/auth/register", """
                {"firstName": "Ada", "lastName": "Lovelace", "email": "%s", "password": "%s"}"""
                .formatted(email, password));
    }

    MvcTestResult login(String email, String password) {
        return postPublic("/api/v1/auth/login", """
                {"email": "%s", "password": "%s"}""".formatted(email, password));
    }
}
