# P18-T11 - Monitoring and Repair of Many Services

## Goal

AMS finds out **which** service is the cause, and repairs only that one.

## What changed

| Part | Now |
|---|---|
| Metrics | One job `shop` with the label `service` |
| Alerts | Each one names the service. New: `EventsFailed`, when an event needs a person |
| Dashboards | A list to choose services from. Totals come from the gateway only, because otherwise each click counts several times |
| Health, incidents | AMS checks and reports each service on its own |
| Repair | The executor may restart or resize the gateway and the six business services, one at a time |
| Agents | Views from five schemas through one read-only user. Runbooks say which service to look at |
| Failures on demand | `simulate.mjs fault <service> <type>` |

## Consequences are not causes

If payments fail, `order-service` and the gateway show errors, too. Without a rule, one outage would open three incidents. `inhibit_rules` in Alertmanager hide the
error rates of others while a known cause is active. `ServiceDown` and `DatabaseDown` stay active for two minutes after
their end, because the error rates need that long to go down.

**The trade-off:** a second problem that has nothing to do with the first is seen later.

## Evaluation of the agents

The [test incidents](P17-T02-golden-dataset.md) are recordings and keep the names that they were recorded with. Their results are comparable only if they do not change. **The agents have
not been evaluated again with incidents of the new services.**

The search for runbooks was measured again. Words and meaning together are as good as before (91 % in first place). The search by words alone got worse, because all
runbooks now name services ([P17-T04](P17-T04-rag-retrieval.md)).

## Known limits

- The executor cannot add a second instance, only CPU.
