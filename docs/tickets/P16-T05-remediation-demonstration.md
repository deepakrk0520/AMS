# P16-T05 - Automated Remediation Demonstration

## Where to look

After the approval in failure 1 of the [demo](P16-T02-incident-simulation.md), nobody does anything any more:

1. The worker gives the order to the executor.
2. The executor restarts the container of the API.
3. AMS waits 30 seconds, then checks two things: is the container healthy, and have the alerts ended?
4. The incident is resolved. The page "Remediation" shows the result.

![The report about repairs](../images/remediation.png)

Between the approval and the check that said SUCCEEDED were **66 to 89 seconds** in three runs.

## Questions of an audience

| Question | Answer |
|---|---|
| Why does Docker not restart it? | Docker restarts a process that has *ended*. This one still exists, but it is frozen |
| What if the restart does not help? | The alerts do not end. After 10 minutes, AMS says FAILED, and a person has to look |
| What if AMS crashes in the middle? | The step was saved before. AMS only checks the result, and never restarts twice |
| Could the AI stop the database? | No. The executor knows two operations, and the database is not on its list |

More: [P13-T04](P13-T04-workflow.md), [P13-T05](P13-T05-remediation-tools.md)

## See the way back

A restart has none. A higher CPU limit (SCALE) does: if it does not help, AMS sets the old value again. The demo does not show this, because it takes more than ten minutes. It is tested with a simulated Docker in `tests/test_remediation.py`.
