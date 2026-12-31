package com.shopsphere.api.fault;

import java.math.BigDecimal;
import java.util.UUID;

import com.shopsphere.api.exception.PaymentUnavailableException;
import com.shopsphere.api.payment.ChargeResult;
import com.shopsphere.api.payment.PaymentGateway;

/** Stands in front of the provider and fails while the payment outage is active (Decorator). */
class UnreliablePaymentGateway implements PaymentGateway {

    private final PaymentGateway gateway;
    private final FaultSimulator faults;

    UnreliablePaymentGateway(PaymentGateway gateway, FaultSimulator faults) {
        this.gateway = gateway;
        this.faults = faults;
    }

    @Override
    public ChargeResult charge(UUID orderId, BigDecimal amount, String paymentToken) {
        failDuringOutage();
        return gateway.charge(orderId, amount, paymentToken);
    }

    @Override
    public void refund(String reference, BigDecimal amount) {
        failDuringOutage();
        gateway.refund(reference, amount);
    }

    @Override
    public void cancelCharge(UUID orderId) {
        failDuringOutage();
        gateway.cancelCharge(orderId);
    }

    private void failDuringOutage() {
        if (faults.isActive(FaultType.PAYMENT_OUTAGE)) {
            throw new PaymentUnavailableException(new IllegalStateException("Simulated outage"));
        }
    }
}
