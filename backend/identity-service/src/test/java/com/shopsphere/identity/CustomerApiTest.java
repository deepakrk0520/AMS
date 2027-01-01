package com.shopsphere.identity;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.test.Caller;

class CustomerApiTest extends IdentityTest {

    @Test
    void customerUpdatesOwnProfile() {
        Caller customer = newCustomer();

        assertThat(put(customer, "/api/v1/customers/me", """
                {"firstName": "Ada", "lastName": "Lovelace", "phone": "+91 98765 43210"}""")).hasStatusOk();

        MvcTestResult profile = get(customer, "/api/v1/customers/me");
        assertThat(profile).bodyJson().extractingPath("$.firstName").isEqualTo("Ada");
        assertThat(profile).bodyJson().extractingPath("$.phone").isEqualTo("+91 98765 43210");
        assertThat(profile).bodyJson().extractingPath("$.email").isEqualTo(emailOf(customer));
    }

    @Test
    void customerManagesAddressBook() {
        Caller customer = newCustomer();
        String id = newAddress(customer);

        MvcTestResult updated = put(customer, "/api/v1/customers/me/addresses/" + id,
                ADDRESS.replace("Pune", "Mumbai"));
        assertThat(updated).hasStatusOk().bodyJson().extractingPath("$.address.city").isEqualTo("Mumbai");

        assertThat(delete(customer, "/api/v1/customers/me/addresses/" + id)).hasStatus(204);
        List<String> remaining = read(get(customer, "/api/v1/customers/me/addresses"), "$[*].id");
        assertThat(remaining).isEmpty();
    }

    @Test
    void anotherCustomersAddressIsNotFound() {
        String path = "/api/v1/customers/me/addresses/" + newAddress(newCustomer());

        assertThat(put(newCustomer(), path, ADDRESS)).hasStatus(404);
        assertThat(delete(newCustomer(), path)).hasStatus(404);
    }

    @Test
    void adminFindsAndDisablesCustomer() {
        Caller admin = newAdmin();
        Caller customer = newCustomer();

        List<String> found = read(get(admin, "/api/v1/admin/customers?search=" + emailOf(customer)),
                "$.content[*].id");
        assertThat(found).containsExactly(customer.id().toString());

        assertThat(patch(admin, "/api/v1/admin/customers/" + customer.id() + "/status", "{\"enabled\": false}"))
                .hasStatusOk().bodyJson().extractingPath("$.enabled").isEqualTo(false);
    }

    @Test
    void adminsAreNotCustomers() {
        Caller admin = newAdmin();
        assertThat(get(admin, "/api/v1/admin/customers/" + admin.id())).hasStatus(404);
    }

    @Test
    void customersCannotListCustomers() {
        assertThat(get(newCustomer(), "/api/v1/admin/customers")).hasStatus(403);
    }

    @Test
    void onlyServicesCanReadTheAddressesOfOthers() {
        Caller customer = newCustomer();
        String path = "/internal/customers/%s/addresses/%s".formatted(customer.id(), newAddress(customer));

        assertThat(get(Caller.service(), path)).hasStatusOk()
                .bodyJson().extractingPath("$.city").isEqualTo("Pune");
        assertThat(get(customer, path)).hasStatus(403);
        assertThat(get(newAdmin(), path)).hasStatus(403);
    }
}
