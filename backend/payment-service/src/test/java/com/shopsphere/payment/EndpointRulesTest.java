package com.shopsphere.payment;

import org.springframework.test.context.TestPropertySource;

import com.shopsphere.common.test.EndpointRules;

@TestPropertySource(properties = "app.payment.refund-interval=1h") // see PaymentTest
class EndpointRulesTest extends EndpointRules {

    EndpointRulesTest() {
        super();
    }
}
