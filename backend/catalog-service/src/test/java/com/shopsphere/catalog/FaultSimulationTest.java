package com.shopsphere.catalog;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.util.stream.IntStream;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

import com.shopsphere.common.fault.FaultSimulator;
import com.shopsphere.common.test.Caller;

/** The faults that AMS has to find. Every service has the same ones. */
@ActiveProfiles(FaultSimulator.PROFILE)
class FaultSimulationTest extends CatalogTest {

    private static final String FAULTS = "/api/v1/admin/faults";

    private MvcTestResult start(String type, String seconds) {
        return put(ADMIN, FAULTS + "/" + type + "?seconds=" + seconds, "");
    }

    @AfterEach
    void stopFaults() {
        for (String type : new String[] { "ERRORS", "LATENCY", "SLOW_DATABASE" }) {
            delete(ADMIN, FAULTS + "/" + type);
        }
    }

    @Test
    void errorsMakeSomeRequestsFailUntilStopped() {
        assertThat(start("ERRORS", "60")).hasStatusOk().bodyJson().hasPath("$.ERRORS");
        assertThat(failuresIn(40)).isBetween(1L, 39L);
        assertThat(delete(ADMIN, FAULTS + "/ERRORS")).hasStatusOk();
        assertThat(failuresIn(40)).isZero();
    }

    @Test
    void latencyAndSlowDatabaseDelayRequests() {
        start("LATENCY", "60");
        start("SLOW_DATABASE", "60");
        long start = System.nanoTime();
        assertThat(getPublic("/api/v1/categories")).hasStatusOk();
        assertThat(Duration.ofNanos(System.nanoTime() - start)).isGreaterThan(Duration.ofSeconds(3));
    }

    @Test
    void faultsEndByThemselves() throws InterruptedException {
        start("ERRORS", "1");
        Thread.sleep(1_100);
        assertThat(get(ADMIN, FAULTS)).hasStatusOk().bodyJson().isStrictlyEqualTo("{}");
    }

    @Test
    void onlyAdminsMayStartFaults() {
        assertThat(put(Caller.customer(), FAULTS + "/ERRORS", "")).hasStatus(403);
        assertThat(start("ERRORS", "0")).hasStatus(400);
        assertThat(start("UNKNOWN", "60")).hasStatus(400);
    }

    private long failuresIn(int requests) {
        return IntStream.range(0, requests)
                .filter(i -> getPublic("/api/v1/categories").getResponse().getStatus() == 500).count();
    }
}
