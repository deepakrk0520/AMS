package com.shopsphere.api.payment;

/** Outcome of a charge: exactly one of these two. */
public sealed interface ChargeResult {

    record Approved(String reference) implements ChargeResult {
    }

    record Declined(String reason) implements ChargeResult {
    }
}
