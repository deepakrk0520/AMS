package com.shopsphere.api.customer;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.api.support.ApiIntegrationTest;

class CustomerApiTest extends ApiIntegrationTest {

    @Test
    void customerUpdatesOwnProfile() {
        Caller customer = newCustomer();

        assertThat(put(customer, "/customers/me", """
                {"firstName": "Ada", "lastName": "Lovelace", "phone": "+91 98765 43210"}""")).hasStatusOk();

        MvcTestResult profile = get(customer, "/customers/me");
        assertThat(profile).bodyJson().extractingPath("$.firstName").isEqualTo("Ada");
        assertThat(profile).bodyJson().extractingPath("$.phone").isEqualTo("+91 98765 43210");
        assertThat(profile).bodyJson().extractingPath("$.email").isEqualTo(customer.email());
    }

    @Test
    void customerManagesAddressBook() {
        Caller customer = newCustomer();
        String id = newAddress(customer);

        MvcTestResult updated = put(customer, "/customers/me/addresses/" + id, ADDRESS.replace("Pune", "Mumbai"));
        assertThat(updated).hasStatusOk().bodyJson().extractingPath("$.address.city").isEqualTo("Mumbai");

        assertThat(delete(customer, "/customers/me/addresses/" + id)).hasStatus(204);
        List<String> remaining = read(get(customer, "/customers/me/addresses"), "$[*].id");
        assertThat(remaining).isEmpty();
    }

    @Test
    void anotherCustomersAddressIsNotFound() {
        String id = newAddress(newCustomer());

        assertThat(put(newCustomer(), "/customers/me/addresses/" + id, ADDRESS)).hasStatus(404);
        assertThat(delete(newCustomer(), "/customers/me/addresses/" + id)).hasStatus(404);
    }

    @Test
    void adminFindsAndDisablesCustomer() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();

        List<String> found = read(get(admin, "/admin/customers?search=" + customer.email()), "$.content[*].id");
        assertThat(found).containsExactly(customer.id().toString());

        assertThat(patch(admin, "/admin/customers/" + customer.id() + "/status", "{\"enabled\": false}"))
                .hasStatusOk().bodyJson().extractingPath("$.enabled").isEqualTo(false);
    }

    @Test
    void adminsAreNotCustomers() {
        Caller admin = newAdmin();
        assertThat(get(admin, "/admin/customers/" + admin.id())).hasStatus(404);
    }

    @Test
    void customersCannotListCustomers() {
        assertThat(get(newCustomer(), "/admin/customers")).hasStatus(403);
    }
}
