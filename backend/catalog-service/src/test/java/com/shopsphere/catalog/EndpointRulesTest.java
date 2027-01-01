package com.shopsphere.catalog;

import com.shopsphere.common.test.EndpointRules;

class EndpointRulesTest extends EndpointRules {

    EndpointRulesTest() {
        super("GET /api/v1/products", "GET /api/v1/products/{id}", "GET /api/v1/categories");
    }
}
