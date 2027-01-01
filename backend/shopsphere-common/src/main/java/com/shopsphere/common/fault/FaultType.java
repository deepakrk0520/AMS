package com.shopsphere.common.fault;

/** Problems that can be switched on to produce realistic telemetry. */
public enum FaultType {
    /** Half of all requests fail with 500. */
    ERRORS,
    /** Every request waits two seconds. */
    LATENCY,
    /** Every request runs a one-second SQL statement first. */
    SLOW_DATABASE,
    /** The payment provider cannot be reached, so every checkout fails. Only payment-service knows it. */
    PAYMENT_OUTAGE
}
