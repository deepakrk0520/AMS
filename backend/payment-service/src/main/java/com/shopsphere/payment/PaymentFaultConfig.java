package com.shopsphere.payment;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

import com.shopsphere.common.fault.FaultSimulator;

@Configuration
@Profile(FaultSimulator.PROFILE)
class PaymentFaultConfig {

    @Bean
    PaymentGatewayWrapper paymentOutage(FaultSimulator faults) {
        return gateway -> new UnreliablePaymentGateway(gateway, faults);
    }
}
