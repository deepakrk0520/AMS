# PaymentProviderFailing: payments fail for technical reasons

## Symptoms

The alert `PaymentProviderFailing` fires. Customers get "Payments are not possible right now" (503) in the checkout, and nothing is
charged. `HighErrorRate` can follow. A declined card (402) does not cause this alert.

## Checks

1. What goes wrong? Search the logs of `payment-service` for `payment`. Timeouts and 5xx answers mean that the provider has the problem.
2. Is the circuit breaker open? `resilience4j_circuitbreaker_state{state="open"}` is 1. The shop then does not ask the
   provider for ten seconds and tries again after that.
3. Is a failure being simulated? In the profile `fault-simulation`, `PAYMENT_OUTAGE` causes exactly this picture.
4. Look at the status page of the provider.

## Solutions

- Outage of the provider: wait, and inform the customers. The shop recovers by itself, about ten seconds after the provider.
  There is nothing to restart.
- A simulated failure: end it with `node --env-file=.env scripts/simulate.mjs stop PAYMENT_OUTAGE`, or wait for its end.

Restarting `payment-service` or `order-service` does not help. Refunds are not lost: they are tried again every two seconds.
