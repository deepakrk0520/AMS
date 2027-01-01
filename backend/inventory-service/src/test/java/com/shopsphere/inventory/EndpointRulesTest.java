package com.shopsphere.inventory;

import com.shopsphere.common.test.EndpointRules;

class EndpointRulesTest extends EndpointRules {

    EndpointRulesTest() {
        super("GET /api/v1/products/{productId}/availability");
    }
}
