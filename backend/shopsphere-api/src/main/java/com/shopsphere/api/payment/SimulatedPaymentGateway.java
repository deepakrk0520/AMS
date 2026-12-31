package com.shopsphere.api.payment;

import java.math.BigDecimal;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

/** Moves no money. The token decides the outcome, so every result can be reproduced on demand. */
@Component
public class SimulatedPaymentGateway implements PaymentGateway {

    private static final Logger log = LoggerFactory.getLogger(SimulatedPaymentGateway.class);

    @Override
    public ChargeResult charge(BigDecimal amount, String paymentToken) {
        return switch (paymentToken) {
            case "tok_declined" -> new ChargeResult.Declined("card was declined");
            case "tok_insufficient_funds" -> new ChargeResult.Declined("insufficient funds");
            default -> new ChargeResult.Approved("sim_" + UUID.randomUUID());
        };
    }

    @Override
    public void refund(String reference, BigDecimal amount) {
        log.info("Simulated refund: reference={}, amount={}", reference, amount);
    }
}
