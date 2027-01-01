package com.shopsphere.identity;

import com.shopsphere.common.test.EndpointRules;

class EndpointRulesTest extends EndpointRules {

    EndpointRulesTest() {
        super("POST /api/v1/auth/login", "POST /api/v1/auth/register");
    }
}
