package com.shopsphere.payment;

import java.math.BigDecimal;
import java.util.UUID;

/** The payment token stands in for card details, which never reach the shop. */
record ChargeRequest(UUID customerId, BigDecimal amount, String paymentToken) {
}
