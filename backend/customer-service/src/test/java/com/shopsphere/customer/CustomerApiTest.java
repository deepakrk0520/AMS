package com.shopsphere.customer;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.verify;

import java.util.Collections;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.error.ServiceUnavailableException;
import com.shopsphere.common.test.Caller;

class CustomerApiTest extends CustomerTest {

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
        Caller admin = Caller.admin();
        Caller customer = newCustomer();

        List<String> found = read(get(admin, "/api/v1/admin/customers?search=" + emailOf(customer)),
                "$.content[*].id");
        assertThat(found).containsExactly(customer.id().toString());

        assertThat(patch(admin, "/api/v1/admin/customers/" + customer.id() + "/status", "{\"enabled\": false}"))
                .hasStatusOk().bodyJson().extractingPath("$.enabled").isEqualTo(false);
        verify(accounts).update(customer.id(), new AccountClient.Status(false));
    }

    @Test
    void aCustomerIsBlockedInKeycloakFirst() {
        Caller customer = newCustomer();
        willThrow(new ServiceUnavailableException("Not now", null)).given(accounts).update(eq(customer.id()), any());

        String path = "/api/v1/admin/customers/" + customer.id();
        assertThat(patch(Caller.admin(), path + "/status", "{\"enabled\": false}")).hasStatus(503);
        assertThat(get(Caller.admin(), path)).bodyJson().extractingPath("$.enabled").isEqualTo(true);
    }

    @Test
    void theFirstVisitCreatesTheCustomerOnlyOnce() throws Exception {
        Caller customer = Caller.customer();
        try (var visitors = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Callable<Integer>> visits = Collections.nCopies(10,
                    () -> get(customer, "/api/v1/customers/me").getResponse().getStatus());
            assertThat(visitors.invokeAll(visits)).extracting(Future::resultNow).containsOnly(200);
        }
    }

    @Test
    void aNewEmailAddressIsTakenOverButNotTheName() {
        Caller customer = newCustomer();
        put(customer, "/api/v1/customers/me", "{\"firstName\": \"Ada\", \"lastName\": \"Lovelace\"}");
        Caller later = new Caller(customer.id(), Caller.sign(Caller.claims(customer.id().toString())
                .claim("roles", List.of("CUSTOMER")).claim("email", "new-" + emailOf(customer))
                .claim("given_name", "Test").claim("family_name", "User")));

        MvcTestResult profile = get(later, "/api/v1/customers/me");
        assertThat(profile).bodyJson().extractingPath("$.email").isEqualTo("new-" + emailOf(customer));
        assertThat(profile).bodyJson().extractingPath("$.firstName").isEqualTo("Ada");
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
        assertThat(get(Caller.admin(), path)).hasStatus(403);
    }
}
