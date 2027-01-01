package com.shopsphere.common.test;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;
import java.util.function.Predicate;
import java.util.stream.Stream;

import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpMethod;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;

/** Who may call what. Every service has a test that extends this, so a new endpoint is never open by mistake. */
public abstract class EndpointRules extends ServiceTest {

    private static final String SOME_ID = "00000000-0000-0000-0000-000000000000";

    private final Set<String> publicEndpoints;

    @Autowired
    @Qualifier("requestMappingHandlerMapping")
    private RequestMappingHandlerMapping mappings;

    protected EndpointRules(String... publicEndpoints) {
        this.publicEndpoints = Set.of(publicEndpoints);
    }

    private record Endpoint(String method, String path) {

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
                .filter(endpoint -> endpoint.path().startsWith("/api/") || endpoint.path().startsWith("/internal/"))
                .toList();
    }

    private Stream<DynamicTest> everyEndpoint(Predicate<Endpoint> filter, Caller caller, int expectedStatus) {
        return endpoints().stream().filter(filter).map(endpoint -> DynamicTest.dynamicTest(endpoint.toString(), () -> {
            var request = mvc.method(HttpMethod.valueOf(endpoint.method()))
                    .uri(endpoint.path().replaceAll("\\{\\w+}", SOME_ID));
            assertThat(caller == null ? request : request.header("Authorization", "Bearer " + caller.token()))
                    .hasStatus(expectedStatus);
        }));
    }

    @TestFactory
    Stream<DynamicTest> everyEndpointNeedsATokenUnlessItIsPublicOnPurpose() {
        return everyEndpoint(endpoint -> !publicEndpoints.contains(endpoint.toString()), null, 401);
    }

    @TestFactory
    Stream<DynamicTest> customersReachNoAdminEndpoint() {
        return everyEndpoint(endpoint -> endpoint.path().contains("/admin/"), Caller.customer(), 403);
    }

    @TestFactory
    Stream<DynamicTest> peopleReachNoInternalEndpoint() {
        return everyEndpoint(endpoint -> endpoint.path().startsWith("/internal/"), Caller.admin(), 403);
    }

    @TestFactory
    Stream<DynamicTest> servicesReachOnlyInternalEndpoints() {
        return everyEndpoint(endpoint -> endpoint.path().startsWith("/api/")
                && !publicEndpoints.contains(endpoint.toString()), Caller.service(), 403);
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
}
