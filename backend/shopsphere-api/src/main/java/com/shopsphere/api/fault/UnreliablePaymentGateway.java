package com.shopsphere.api.fault;

import java.math.BigDecimal;

import org.springframework.context.annotation.Primary;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

import com.shopsphere.api.payment.ChargeResult;
import com.shopsphere.api.payment.PaymentGateway;
import com.shopsphere.api.payment.SimulatedPaymentGateway;

/** Stands in front of the normal gateway and fails while the payment outage is active. */
@Component
@Primary
@Profile(FaultSimulator.PROFILE)
class UnreliablePaymentGateway implements PaymentGateway {

    private final SimulatedPaymentGateway gateway;
    private final FaultSimulator faults;

    UnreliablePaymentGateway(SimulatedPaymentGateway gateway, FaultSimulator faults) {
        this.gateway = gateway;
        this.faults = faults;
    }

    @Override
    public ChargeResult charge(BigDecimal amount, String paymentToken) {
        if (faults.isActive(FaultType.PAYMENT_OUTAGE)) {
            throw new IllegalStateException("Payment provider is unavailable (simulated)");
        }
        return gateway.charge(amount, paymentToken);
    }

    @Override
    public void refund(String reference, BigDecimal amount) {
        gateway.refund(reference, amount);
    }
}
