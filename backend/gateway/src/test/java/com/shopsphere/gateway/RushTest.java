package com.shopsphere.gateway;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;

/** Found by the load test: the gateway switched a healthy service off, only because many people came at once. */
class RushTest extends GatewayTest {

    @Test
    void tooManyRequestsAtOnceAreRefusedButTheServiceStaysAvailable() throws Exception {
        SERVICES.answers.put("catalog-service", StubServices.SLOW);
        List<HttpStatusCode> answers = simultaneously(300);
        assertThat(answers).filteredOn(HttpStatus.OK::equals).hasSizeGreaterThanOrEqualTo(200);
        assertThat(answers).contains(HttpStatus.SERVICE_UNAVAILABLE); // otherwise this test proves nothing

        assertThat(get("/api/v1/products").getStatusCode()).isEqualTo(HttpStatus.OK);
    }

    private List<HttpStatusCode> simultaneously(int count) throws Exception {
        try (ExecutorService people = Executors.newVirtualThreadPerTaskExecutor()) {
            return people.invokeAll(IntStream.range(0, count).<Callable<HttpStatusCode>>mapToObj(
                    i -> () -> get("/api/v1/products").getStatusCode()).toList())
                    .stream().map(Future::resultNow).toList();
        }
    }
}
