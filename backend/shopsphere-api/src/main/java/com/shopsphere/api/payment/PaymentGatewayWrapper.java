package com.shopsphere.api.payment;

import java.util.function.UnaryOperator;

/** A bean of this type is put around the payment provider, for example to simulate an outage. */
@FunctionalInterface
public interface PaymentGatewayWrapper extends UnaryOperator<PaymentGateway> {
}
