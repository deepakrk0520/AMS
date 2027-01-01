package com.shopsphere.customer;

import static org.assertj.core.api.Assertions.assertThat;

import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;
import com.shopsphere.common.test.ServiceTest;

/** Helpers for the tests of this service. Keycloak is simulated. */
abstract class CustomerTest extends ServiceTest {

    static final String ADDRESS = """
            {"line1": "1 Main Street", "city": "Pune", "state": "MH", "postalCode": "411001", "country": "India"}""";

    @MockitoBean
    AccountClient accounts;

    /** Somebody who has just signed up and opens the shop. */
    Caller newCustomer() {
        Caller customer = Caller.customer();
        assertThat(get(customer, "/api/v1/customers/me")).hasStatusOk();
        return customer;
    }

    static String emailOf(Caller caller) {
        return caller.id() + "@example.com";
    }

    String newAddress(Caller customer) {
        MvcTestResult result = post(customer, "/api/v1/customers/me/addresses", ADDRESS);
        assertThat(result).hasStatus(201);
        return read(result, "$.id");
    }
}
