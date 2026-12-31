package com.shopsphere.api.fault;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;

import com.shopsphere.api.support.ApiIntegrationTest;

class FaultSimulationOffByDefaultTest extends ApiIntegrationTest {

    @Test
    void theEndpointDoesNotExistWithoutTheProfile() {
        assertThat(put(newAdmin(), "/admin/faults/ERRORS", "")).hasStatus(404);
    }
}
