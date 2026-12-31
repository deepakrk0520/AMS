package com.shopsphere.api.security;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;
import java.util.stream.Stream;

import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpMethod;
import org.springframework.test.web.servlet.assertj.MvcTestResult;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;

import com.shopsphere.api.support.ApiIntegrationTest;

/** Asks every endpoint that exists, so a new endpoint without protection makes this test fail. */
class ApiSecurityTest extends ApiIntegrationTest {

    private static final Set<String> PUBLIC = Set.of("GET /api/v1/health", "POST /api/v1/auth/login",
            "POST /api/v1/auth/register", "GET /api/v1/products", "GET /api/v1/products/{id}",
            "GET /api/v1/products/{productId}/availability", "GET /api/v1/categories");
    private static final String SOME_ID = "00000000-0000-0000-0000-000000000000";

    @Autowired
    @Qualifier("requestMappingHandlerMapping")
    private RequestMappingHandlerMapping mappings;

    private record Endpoint(String method, String path) {

        MvcTestResult callWith(ApiSecurityTest test, String token) {
            var request = test.mvc.method(HttpMethod.valueOf(method)).uri(path.replaceAll("\\{\\w+}", SOME_ID));
            return (token == null ? request : request.header("Authorization", "Bearer " + token)).exchange();
        }

        @Override
        public String toString() {
            return method + " " + path;
        }
    }

    private List<Endpoint> endpoints() {
        return mappings.getHandlerMethods().keySet().stream()
                .flatMap(mapping -> mapping.getMethodsCondition().getMethods().stream()
                        .flatMap(method -> mapping.getPatternValues().stream()
                                .map(path -> new Endpoint(method.name(), path))))
                .toList();
    }

    @TestFactory
    Stream<DynamicTest> everyEndpointNeedsATokenUnlessItIsPublicOnPurpose() {
        return endpoints().stream().filter(endpoint -> !PUBLIC.contains(endpoint.toString()))
                .map(endpoint -> DynamicTest.dynamicTest(endpoint.toString(),
                        () -> assertThat(endpoint.callWith(this, null)).hasStatus(401)));
    }

    @TestFactory
    Stream<DynamicTest> customersReachNoAdminEndpoint() {
        Caller customer = newCustomer();
        return endpoints().stream().filter(endpoint -> endpoint.path().contains("/admin/"))
                .map(endpoint -> DynamicTest.dynamicTest(endpoint.toString(),
                        () -> assertThat(endpoint.callWith(this, customer.token())).hasStatus(403)));
    }

    @Test
    void theDocumentationNamesEveryEndpoint() throws IOException {
        String document = withoutNames(Files.readString(Path.of("../../docs/api/shopsphere-api.md")));

        assertThat(endpoints()).extracting(endpoint -> withoutNames(endpoint.path().replace("/api/v1", "")))
                .filteredOn(path -> !document.contains("`" + path + "`") && !document.contains("`" + path + "?"))
                .isEmpty();
    }

    /** {id} and {productId} are the same for a reader. */
    private static String withoutNames(String text) {
        return text.replaceAll("\\{\\w+}", "{}");
    }

    /** 404 and not 403: strangers do not even learn that the order exists. */
    @Test
    void nobodyReachesTheDataOfAnotherCustomer() {
        Caller owner = newCustomer();
        Caller stranger = newCustomer();
        String product = newProduct(newAdmin(), "Lamp", "10.00", 5);
        String order = newOrder(owner, product, 1);
        String address = newAddress(owner);

        assertThat(get(stranger, "/orders/" + order)).hasStatus(404);
        assertThat(get(stranger, "/orders/" + order + "/payment")).hasStatus(404);
        assertThat(post(stranger, "/orders/" + order + "/cancel", "")).hasStatus(404);
        assertThat(put(stranger, "/customers/me/addresses/" + address, ADDRESS)).hasStatus(404);
        assertThat(delete(stranger, "/customers/me/addresses/" + address)).hasStatus(404);
        addToCart(stranger, product, 1);
        assertThat(checkout(stranger, unique("key"), address, "tok_visa")).hasStatus(404);
    }

    @Test
    void afterLoggingOutEveryTokenIsRefused() {
        Caller customer = newCustomer();
        assertThat(post(customer, "/auth/logout", "")).hasStatus(204);
        assertThat(get(customer, "/auth/me")).hasStatus(401);
    }

    @Test
    void aBlockedCustomerIsLockedOutAtOnce() {
        Caller customer = newCustomer();
        assertThat(patch(newAdmin(), "/admin/customers/" + customer.id() + "/status", "{\"enabled\": false}")).hasStatusOk();
        assertThat(get(customer, "/auth/me")).hasStatus(401);
    }

    @Test
    void oddInputIsAnErrorOfTheClientAndNotOfTheServer() {
        Caller customer = newCustomer();
        for (String query : List.of("sort=passwordHash", "sort=price;drop table users", "page=-1", "size=abc",
                "categoryId=1' or '1'='1", "search=%00", "search=%25%27--")) {
            MvcTestResult result = mvc.get().uri(java.net.URI.create("/api/v1/products?" + query.replace(" ", "%20")
                    .replace("'", "%27").replace(";", "%3B"))).exchange();
            assertThat(result.getResponse().getStatus()).as(query).isLessThan(500);
        }
        assertThat(get(customer, "/orders/not-an-id")).hasStatus(400);
        assertThat(post(customer, "/cart/items", "{\"productId\": ")).hasStatus(400);
        assertThat(post(customer, "/cart/items", "[]")).hasStatus(400);
    }
}
