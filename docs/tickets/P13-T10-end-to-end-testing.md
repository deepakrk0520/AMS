# P13-T10 - End-to-End Remediation Testing

## Levels

| Level | Real | Simulated |
|---|---|---|
| `tests/test_remediation.py` | AMS, its database, the executor | Docker |
| `tests/infrastructure` | Everything, also Docker | The language model |

## The full story

The infrastructure test runs in a Compose project of its own, `shopsphere-test`. Your containers are not touched.

1. The process of the shop API is frozen with SIGSTOP. It still exists, so Docker's own restart policy does not help.
2. Prometheus raises `ApiDown`, and AMS opens an incident.
3. The agents propose a restart. Nothing happens yet, and the test checks that.
4. An admin approves.
5. The executor restarts the container, and the alert ends.
6. AMS checks the result: SUCCEEDED. A purchase works again.

A second test changes the CPU limit of a real container, and checks that the executor refuses a database, refuses too many CPUs, and cannot be reached from the API of AMS.

## Verify

```bash
node --test tests/infrastructure/infrastructure.test.mjs      # about 10 minutes
```

## Known limits

- The simulated model always proposes the right thing. Whether a real model does has not been measured yet.
- Going back after 10 minutes is tested only with a simulated Docker, because the real test would take too long.
