package com.shopsphere.api.payment;

import java.math.BigDecimal;
import java.util.UUID;

/**
 * Boundary to the payment provider (Adapter). Every method may be repeated: the provider recognises the
 * order id or the reference and does nothing the second time. A provider that does not answer is
 * reported as {@link com.shopsphere.api.exception.PaymentUnavailableException}.
 */
public interface PaymentGateway {

    ChargeResult charge(UUID orderId, BigDecimal amount, String paymentToken);

    void refund(String reference, BigDecimal amount);

    /** Undoes the charge for this order, if there is one. Used when the outcome of the charge is unknown. */
    void cancelCharge(UUID orderId);
}
