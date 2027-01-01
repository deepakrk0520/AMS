# Design Patterns

Which patterns this project uses, which problem each one solves here, what else was possible, and what it
costs. A pattern without a problem is only decoration, so the end of this page also lists patterns that
were left out on purpose.

The names in the column "Where" are folders in `backend`. `common` is `backend/shopsphere-common`.

## Overview

**Microservices**

| Pattern | Kind | Where |
|---|---|---|
| [Decomposition by business area](#microservices-and-their-borders) | Borders | `backend/*-service` |
| [Database per service](#database-per-service) | Data | `infrastructure/docker/create-service-schemas.sh` |
| [API gateway, gateway aggregation](#api-gateway-and-aggregation) | Entry | `gateway` |
| [Service discovery, client-side load balancing](#service-discovery-and-load-balancing) | Communication | `discovery-service`, `common/client` |
| [Externalized configuration](#externalized-configuration) | Operation | `config-service` |
| [Saga](#saga) | Data | `order-service/checkout` |
| [Transactional outbox](#transactional-outbox) | Messaging | `common/events` |
| [Publish-subscribe, competing consumers, tolerant reader](#publish-subscribe) | Messaging | `common/events` |
| [Idempotent consumer (inbox), dead letter queue](#idempotent-consumer-and-dead-letter-queue) | Messaging | `common/events` |
| [Idempotency key](#idempotency-key) | Communication | `order-service`, `payment-service` |
| [CQRS with a read model](#cqrs) | Data | `catalog-service/view` |
| [Event-carried state transfer](#event-carried-state-transfer) | Data | `cart-service`, `inventory-service` |
| [Timeout, retry, circuit breaker, bulkhead](#timeout-retry-circuit-breaker-bulkhead) | Resilience | `common/client`, `gateway`, `payment-service` |
| [Graceful degradation](#graceful-degradation) | Resilience | all |
| [Rate limiting](#rate-limiting) | Resilience | `gateway` |
| [Access token, zero trust, client credentials](#tokens-and-zero-trust) | Security | Keycloak, `common/security` |
| [Federated identity, refresh token rotation, just-in-time provisioning](#federated-identity) | Security | Keycloak, `frontend/shopsphere-web`, `customer-service` |
| [Least privilege for messages](#least-privilege-for-messages) | Security | `infrastructure/rabbitmq` |
| [Tracing, log aggregation, metrics, health check](#observability-patterns) | Operation | `common/observability`, `infrastructure` |
| [Service chassis](#service-chassis) | Structure | `common` |

**Inside a program**

| Pattern | Kind | Where |
|---|---|---|
| [Adapter, Ports and Adapters](#adapter-ports-and-adapters) | Structure | `payment-service`, `ai/ams-agents` |
| [Decorator](#decorator) | Structure | `payment-service`, `ai/ams-agents` |
| [Remote proxy](#remote-proxy) | Structure | `common/client` |
| [Observer (domain events)](#observer-domain-events) | Behaviour | `ai/ams-api`, `catalog-service`, `order-service` |
| [State machine](#state-machine) | Behaviour | `order-service/order/OrderStatus`, `ai/ams-api/ams/incidents/models.py` |
| [Cache-Aside](#cache-aside) | Data | `catalog-service` |
| [Pessimistic, optimistic and atomic updates](#pessimistic-optimistic-and-atomic-updates) | Data | `cart-service`, `order-service`, `inventory-service` |
| [Repository, Unit of Work](#repository-and-unit-of-work) | Data | both backends |
| [Polling Consumer](#polling-consumer) | Messaging | `ai/ams-agents/ams_ai/watcher.py` |
| [Composition Root, Dependency Injection, Factory](#composition-root-dependency-injection-factory) | Structure | all backends |
| [Retrieval-Augmented Generation](#retrieval-augmented-generation) | AI | `ai/ams-agents/ams_ai/knowledge` |
| [Tools behind a protocol](#tools-behind-a-protocol-mcp) | AI | `ai/ams-agents/ams_mcp` |
| [Integration patterns](#integration-patterns) | AMS | `ai/ams-api/ams/integrations` |
| [Guardrails](#guardrails) | AI, AMS | `ai/ams-agents/ams_ai/guardrails`, `ai/ams-api/ams/actions/policy.py` |
| [Command, Memento, Saga](#remediation-command-memento-saga) | AMS | `ai/ams-api/ams/remediation`, `ai/ams-api/ams_executor` |
| [Agent patterns](#agent-patterns) | AI | `ai/ams-agents/ams_ai/workflow.py`, `ai/ams-agents/ams_ai/agents` |
| [Provider, custom hooks, Error Boundary](#react-patterns) | Frontend | both React apps |

## Microservices and their borders

**Problem.** Selling has parts with different loads, risks and owners. In one program, they share one fate.

**Solution.** Six services, cut by business area. The test for a border: data that must change in the same moment stays together. Stock and reservations
are one service. An order and its payment are two, because a payment can fail on its own.

**Alternatives.** One application with clear modules is the better start for a small team. Cutting by technical layer (one service for the database, one for rules)
is the classic mistake: every change then touches every service.

**Trade-off.** Method calls become network calls, and transactions become sagas. Most patterns on this page exist only to pay for this decision. [ADR-016](../adr/ADR-016-microservices.md)

## Database per service

**Problem.** If two services use the same table, neither can change it alone. They look separate, but are one program (a *distributed monolith*).

**Solution.** Each service has its own schema **and its own database user**. A rule that only stands in a document gets broken on the first stressful day. Here
PostgreSQL refuses.

**Alternatives.** An own server for each service also separates load and failures. It costs more, and is only a change of `DB_HOST`.

**Trade-offs.** No joins and no foreign keys across services. All six depend on one server.

## API gateway and aggregation

**Problem.** A browser should not know nine addresses. And each service would need its own limits, CORS rules and session checks.

**Solution.** `Routes` maps paths to services. Paths under `/internal` have no route, so from outside they do not exist. For the order page, the gateway asks
`order-service` and `payment-service` and returns one answer (`OrderDetailsHandler`). If the payment is missing, the rest still comes.

**Alternatives.** nginx can route, but does not know our tokens or the registry. GraphQL lets the pages choose their fields, which is too much for one combined page.

**Trade-offs.** One more hop for each request, and a place that everybody needs. So it has no database and no business rules, and can run several times.

## Service discovery and load balancing

**Problem.** Instances come and go, and their addresses change.

**Solution.** Each instance reports to `discovery-service` (Eureka) every five seconds. Callers fetch the list and choose an instance themselves
(*client-side load balancing*). There is no load balancer in the middle that could fail. Each caller keeps the list, so the registry may be away for a while.

**Alternatives.** DNS of Docker or Kubernetes: no extra program, but it also returns instances that have just stopped. In Kubernetes I would use its services instead.

**Trade-off.** For up to 15 seconds, the list can contain a dead instance. The retry bridges that.

## Externalized configuration

**Problem.** The same program must run on a laptop and on AWS. And nine copies of the same 80 settings drift apart.

**Solution.** `config-service` has one common file and one for each service, in Git. Differences and secrets are environment variables, filled in by the service
itself. So no secret passes through `config-service`.

**Alternatives.** Only environment variables: too many. Consul or AWS Parameter Store: good, and one more system.

**Trade-off.** Nothing starts without it. So services wait and try again at the start, and never ask again afterwards.

## Saga

**Problem.** A checkout reserves stock in one service, takes money in another and saves an order in a third. No transaction covers them.

**Solution.** `CheckoutService` leads the steps (*orchestration*):

| Step | If it fails later |
|---|---|
| Note the running checkout in the table `checkouts` | delete the note |
| Read cart, prices, address | nothing to undo |
| Reserve the stock | `checkout.failed`: inventory returns it |
| Save the order as `PENDING` | it becomes `PAYMENT_FAILED` |
| **Charge: the point of no return** | `checkout.failed`: payment returns it |
| Empty the cart, order `PAID` | not undone, but repeated until it works |

The table `checkouts` is the memory of the saga. Whoever deletes the row decides how the checkout ends, so a slow request and `CheckoutRecovery` cannot both win.

**The hard case.** The answer to the charge is lost. Has the customer paid? We do not know. We undo the checkout, and `payment-service` notes that this order was
given up. If the charge arrives after that, it is returned at once.

**Alternatives.** Choreography, two-phase commit, a workflow engine: [ADR-005](../adr/ADR-005-checkout-saga.md).

**Trade-off.** The steps are not isolated. For a moment, stock is missing for an order that may still fail.

## Transactional outbox

**Problem.** Cancelling an order changes the database and must send an event. If we save first, a crash loses the event. If we send first, the
saving may fail. This is the *dual write* problem.

**Solution.** `Outbox` writes the event into `outbox_messages`, in the transaction of the change. `OutboxRelay` sends it right after the commit, and a job every second
catches what was left. A row counts as sent only after RabbitMQ has confirmed it. `FOR UPDATE SKIP LOCKED` lets several instances work side by side.

**Alternatives.** *Change data capture* (Debezium) reads the log of the database: no polling, but one more system to run. *Spring Modulith* has a ready version.

**Trade-offs.** An event can arrive twice, and out of order.

## Publish-subscribe

**Problem.** `order-service` should not know who is interested in a cancelled order.

**Solution.** Every event goes to one *topic exchange*. Each service has one queue and chooses its events. All instances of a service share the queue, so one of them
gets the event (*competing consumers*). Each receiver declares only the fields that it needs and ignores the others (*tolerant reader*), so a sender can add fields
without asking.

**Alternatives.** Direct calls: simple, but the sender waits for everybody. Kafka keeps all events and can replay them, which is right for streams and very many
events. RabbitMQ has retries and single acknowledgement built in, which fits tasks like a refund.

**Trade-off.** "What happens after a cancellation?" has no answer in one place. The table in [Backend architecture](backend-architecture.md#calls-and-events) gives it.

## Idempotent consumer and dead letter queue

**Problem.** A repeated event must not return the money twice. And an event that always fails must not block the others.

**Solution.** `Inbox` stores the id of each event in the transaction of its effect. The second time, the id is already there. An event that fails is judged by the
reason: a temporary problem sends it to a *retry queue* and back after 30 seconds, anything else to the *dead letter queue* `shopsphere.<service>.failed`, where an
alert calls a person.

**Alternative.** Making each action naturally repeatable (`set status = X`). Used where possible, but "add 5 to the stock" is not.

**Trade-off.** One more row for each event. They are deleted after 30 days.

## Idempotency key

**Problem.** The answer to a checkout gets lost, and the browser sends it again. The customer must not pay twice.

**Solution.** The client sends an `Idempotency-Key`. The database allows it once for each customer, and a repetition returns the first order. Between the services, the id
of the order has the same role: `PUT /internal/payments/{orderId}` can be sent as often as needed. This is what makes a *retry* safe.

**Trade-off.** The client has to cooperate: a new key for each purchase, the same key for each repetition.

## CQRS

**Problem.** A product list needs product, category and stock, sorted and searchable. The stock is in another service.

**Solution.** In `catalog-service`, commands change normalized tables, and queries read `product_views`, one complete row for each product. `ProductViews` keeps it up to
date: for its own data in the same transaction, for the stock by event.

**Why only here.** In the other services, reading and writing look alike. There, two models would be more code without a use. [ADR-018](../adr/ADR-018-read-model.md)

**Trade-off.** "In stock" can be a moment old. The reservation decides.

## Event-carried state transfer

**Problem.** The cart shows names and prices. If it asked `catalog-service` each time, it would be slow, and down whenever the catalogue is.

**Solution.** `product.changed` contains the whole product. Cart and inventory keep a copy of the fields they need. A version number keeps old events from overwriting
new data.

**Trade-off.** Two truths for a moment. So the checkout uses the price of the catalogue, and the cart shows the copy.

## Timeout, retry, circuit breaker, bulkhead

**Problem.** One slow service makes its callers slow, and then their callers, until everything stands still (*cascading failure*).

**Solution.** Each call goes through four layers, from outside to inside:

| Layer | Setting | Protects against |
|---|---|---|
| Bulkhead | 50 calls at once for each service (200 in the gateway) | one slow service taking all threads |
| Circuit breaker | opens if half of the last 20 calls failed, tries again after 10 s | waiting for somebody who is away |
| Retry | 3 tries, with growing and slightly random pauses | a lost packet, an instance that has just stopped |
| Timeout | 1 s to connect, 4 s for the answer | waiting forever |

**Why the breaker is outside of the retry.** Three tries count as one failure. The other way round, retries would hammer against an open breaker.

**Retries need care.** Only calls that can be repeated are retried. The gateway repeats only reads, and only after a broken connection. A slow service is not asked
again, because more requests would make it slower.

**What a test found.** The retry filter of Spring Cloud Gateway MVC looked right in the code and did nothing: it repeats answers with certain statuses, not broken
connections. A test that counted the tries showed it, and `RetryReads` replaced it.

**What the load test found.** In the gateway, a full bulkhead counted as a failure of the service. So a short rush opened the circuit breaker of a healthy service, and everybody was
refused for ten seconds. Two protections, each of them right, did harm together.

**Trade-offs.** After a recovery, requests still fail for up to ten seconds. Each instance has its own breaker.

## Graceful degradation

**Problem.** What happens if something is missing? "Error 500" is the worst answer.

| Missing | What still works |
|---|---|
| Redis | Shopping. Slower, and without a limit for requests |
| Keycloak | Everything for people who are signed in, until their token has to be renewed (up to 5 minutes). Nobody new can sign in |
| RabbitMQ | Everything. Events wait in the database |
| `cart-service`, `payment-service` or `inventory-service` | Looking at products and orders. No checkout |
| `payment-service` on the order page | The order, with the note that the payment is not available |
| `config-service`, `discovery-service` | Everything that already runs |

**Trade-off.** Somebody has to decide for each part whether it may be missing. Without a rate limit for a while: yes. Without checking the stock: no.

## Rate limiting

**Problem.** One broken program in a loop must not use up the shop for all others.

**Solution.** The gateway counts requests for each user, or for each address without a login, and answers 429 above 600 per minute. The counter is in Redis, so all
instances share it. nginx also slows down password guessing.

**Alternative.** *Token bucket* is smoother. Counting by the minute allows twice the limit at the change of a minute, and is easy to understand.

## Tokens and zero trust

**Problem.** Who is calling? And can one hijacked service pretend to be a customer?

**Solution.** Keycloak signs tokens with a private key. Each service checks them with the public key, and trusts nobody only because of the network. Services
have their own tokens with the scope `internal`. [ADR-017](../adr/ADR-017-tokens-between-services.md)

**Trade-off.** A signed token cannot be called back. It works for up to 5 minutes after a logout or a block.

## Federated identity

**Problem.** Every application that takes passwords can lose them, and each new feature, such as a second factor, would be our own code.

**Solution.** The login is the job of a separate program, Keycloak. The web shop uses the standard OpenID Connect with **PKCE**. Two patterns belong to it:

- **Refresh token rotation.** Access tokens are short, and a refresh token gets the next one. It works only once, so a stolen copy is noticed and ends the session.
- **Just-in-time provisioning.** `customer-service` creates a customer from the signed token at the first visit. Keycloak does not need to know that this service exists.

**Alternatives.** An own login, or tokens that never reach the browser (Backend for Frontend). Compared in [ADR-019](../adr/ADR-019-keycloak.md).

**Trade-off.** One more important program with 600 MB of memory, and login pages in a foreign look.

## Least privilege for messages

**Problem.** All services shared one login at RabbitMQ. A single hijacked one could have sent "order cancelled" for every order, and got money back.

**Solution.** Each service has its own login. It reaches only its own queues, and may send and receive only the types of events in
[one short list](../tickets/P19-T04-rabbitmq-logins.md).

**Alternatives.** Signed events prove the sender even later, but need keys in each service. OAuth2 tokens for RabbitMQ would make the events depend on Keycloak.

**Trade-off.** A new event needs a line in the list. Whoever forgets it sees `ACCESS_REFUSED` in the log, and the event waits in the outbox until the right exists.

## Observability patterns

| Pattern | Problem | Solution |
|---|---|---|
| Distributed tracing | One click goes through seven programs. Where is the time lost? | One trace id travels with every call **and every event**, and Tempo shows the whole way |
| Correlation id | A customer reports an error | `X-Request-Id` is in the answer and in the log of each service |
| Log aggregation | Nine logs | Alloy collects them, Loki searches them |
| Metrics | Is it getting worse? | Each service reports to Prometheus, with the label `service` |
| Health check | Is it ready? | `/actuator/health`. Redis and RabbitMQ do not count, because a restart would not bring them back |

**Alerts need care, too.** If the payment fails, `order-service` also shows errors. Alertmanager holds such consequences back, so people see the cause
(`inhibit_rules`).

## Service chassis

**Problem.** Nine services need the same errors, security, logs and events.

**Solution.** `shopsphere-common` contains them as Spring auto-configuration. A service adds the dependency and has them.

**Trade-off.** A change there means building all services again. So it contains only technology. Product, order and price are never in it: each service has its own small
`Product` with the fields that it needs.

## Adapter, Ports and Adapters

**Problem.** Code that knows the provider's API everywhere can neither change the provider nor be tested
without it.

**Solution.** `PaymentGateway` is our own interface; today a simulation implements it. The AI backend goes
one step further: its core knows only ports: `Incidents`, `Telemetry`, and
LangChain's `BaseChatModel` for the language model. Adapters also
translate foreign errors into ours.

**Why not everywhere.** The shop's services use Spring Data directly. PostgreSQL will not be replaced, and an
extra layer around every repository would only copy method names.

## Decorator

**Problem.** Retry, breaker, metrics, a cost budget and simulated failures should not be mixed into the code
that talks to the provider.

**Solution.** Each is a class with the same interface that wraps the next one:

```
payment:  ResilientPaymentGateway( UnreliablePaymentGateway( SimulatedPaymentGateway ) )
AI:       Metered( DailyBudget( CircuitBreaker( OpenAiErrors( TraceModel( ChatOpenAI ) ) ) ) )
search:   RerankedKnowledge( PostgresKnowledge )
```

`UnreliablePaymentGateway` exists only in the profile `fault-simulation`. Because it sits inside, simulated
outages test the real breaker.

**Trade-off.** The order matters and is visible only where the parts are put together
(`PaymentGatewayConfig`, `agent.py` and `app.py`). In the AI backend, LangChain calls these classes as *middleware* around each question.

## Remote proxy

**Problem.** HTTP code between the lines hides what a checkout does.

**Solution.** `PaymentClient` is only an interface. Spring creates the class behind it, and `ServiceClients` adds discovery, token, timeouts and the other layers. The saga reads
like normal code: `payments.charge(orderId, ...)`.

**Trade-off.** It looks like a local call, and is not. So each caller must think about failure, as `CheckoutService` does.

## Observer (domain events)

**Problem.** When an incident opens, the audit log and the notifications need to know. If the incident code
calls both, it changes again with every new listener, such as ServiceNow in Phase 11.

**Solution.** In AMS, services call `publish(session, Event(...))`. The audit log subscribes to everything,
the notifications to some events. In the shop, Spring's event mechanism does the same inside
one service: a changed product leaves the cache, and the metrics count orders after the commit.

**Difference to the outbox.** These subscribers run *inside* the same transaction: either all is saved or
nothing. The outbox is for listeners *outside* of the application.

**Trade-off.** "What happens when an incident opens?" is no longer answered in one place. Search for the name
of the event.

## State machine

**Problem.** An order must not go from `SHIPPED` to `CANCELLED`, no matter which API asks.

**Solution.** One table of allowed changes, in `OrderStatus.canBecome` and `ALLOWED_CHANGES`. The entity itself
refuses everything else.

**Alternative.** The classic *State* pattern with one class per status pays off when each status behaves
differently. Here only the allowed changes differ, so a `switch` is clearer.

## Cache-Aside

**Problem.** Product pages are read far more often than products change.

**Solution.** `ShopProductService.get` asks Redis first and the database second. `ProductCache` removes a changed
product, but only after the database change is saved. Prices in a checkout always come from the database.

**Alternatives.** *Write-through* would also fill the cache with products nobody looks at. A cache inside the
application is faster, but each instance would have different contents.

**Trade-offs.** A request that reads just before a change can store the old value just after it. The time limit
of ten minutes ends that. Product searches are not cached: there are too many combinations.

## Pessimistic, optimistic and atomic updates

Three answers to "two people at the same time", each where it fits:

| Technique | Where | Why there |
|---|---|---|
| Row lock (`FOR NO KEY UPDATE`) | The customer, for each change of the cart | A double click is likely; the second one shall wait |
| Version number (`@Version`) | Order status | Conflicts are rare; the slower one gets a 409 |
| Condition in the `UPDATE` | Stock | Many buyers, one row: check and change in one statement |

Stock is always changed in the order of the product ids, so two orders cannot block each other forever.

**What I got wrong first.** The checkout locked every item of the cart. The load test then showed deadlocks, because
requests came to the same rows in different ways. Locking the one row they all have in common, the customer, solved it
([P15-T03](../tickets/P15-T03-load-testing.md)).

## Repository and Unit of Work

The shop uses Spring Data repositories. In AMS, the SQLAlchemy `Session` already is a unit of work: it
collects changes and saves them together. `get_session` gives every request one transaction. An own
repository layer on top would only pass calls on.

## Polling Consumer

The AI backend asks AMS every 15 seconds for incidents without an analysis. The list in AMS **is** the queue: it
cannot lose anything, and needs no second system. Price: up to 15 seconds of delay. See
[P7-T07](../tickets/P7-T07-ams-integration.md).

## Composition Root, Dependency Injection, Factory

Classes receive their partners in the constructor and never create them. One place connects them: Spring in
the services of the shop, `app.py` in the AI backend. `create_app` is a *factory*, so tests can build the same application
with simulated connections.

## Agent patterns

**Problem.** A language model can search and reason, but it can also invent facts, run in circles, cost a lot, or follow
instructions that somebody has hidden in a log line.

| Pattern | Solution here |
|---|---|
| Orchestrator with a fixed graph | Python code decides who works next, not a model |
| Orchestrator and workers, fan-out and fan-in | Specialists for logs, metrics and the database work at the same time. A lead puts their findings together ([ADR-020](../adr/ADR-020-parallel-specialists.md)) |
| Specialised agents, least privilege | Each specialist has only the tools of its own subject. The agent that reads logs cannot propose actions, and the other way round |
| Grounding | The diagnosis points to numbered findings instead of repeating facts from memory |
| Feedback loop with a limit | Not sure? The lead asks the right specialist once more, then it ends |
| Fallback with a complete way for each model | If one model is away, another goes on, with its own prices and circuit breaker ([P20-T05](../tickets/P20-T05-model-fallback.md)) |
| Checkpoint | The state is saved after each step, so a restart does not cost the work again |
| Human in the loop | A person decides about each action |
| Evaluation with known cases | Quality is measured, not felt |

**Alternatives.** A supervisor model, handoffs between agents, or one agent for everything:
[P8-T07](../tickets/P8-T07-orchestration.md) compares them.

**Trade-offs.** More questions, so more cost and time than one big prompt. The fixed graph cannot handle a task it was not
drawn for.

## Retrieval-Augmented Generation

**Problem.** A language model does not know this shop, and its general advice can do harm here.

**Solution.** Search for fitting passages in runbooks and earlier incidents, and give them to the agents. The search combines meaning and keywords
(*hybrid search*). The agents have to name the passages they used. A second stage can sort the hits again (*reranking*,
[P20-T04](../tickets/P20-T04-reranking.md)).

**Alternatives.** *Fine-tuning* teaches a model a style more than facts, and each change of a runbook would need a new training. *Putting all documents into
each prompt* is simple and works with a few runbooks, but cost and distraction grow with each incident.

**Trade-offs.** The answer can only be as good as the search, so the search is measured on its own. Old or wrong runbooks lead to wrong advice.

**A trap worth naming in an interview:** an AI that learns from its own answers confirms its own mistakes. Here, only incidents that a person has worked on
become knowledge.

## Tools behind a protocol (MCP)

**Problem.** An agent reads texts from outside, such as log lines. If one of them tricks the model, everything the agent may do is at risk.

**Solution.** The tools run in another process with few rights (*Least Privilege*). The agent can only ask fixed questions, and its client only knows tools from a list
(*Allowlist*). Several layers protect the same thing, so one mistake is not enough (*Defense in Depth*).

**Alternatives.** Tools as functions in the AI backend are simpler and were right for Phases 7 to 9, with two systems. An own REST API would separate the rights as
well, but no other AI application could use it without extra work.

**Trade-offs.** One more process that can fail, and a few more milliseconds for each call. Free SQL would answer more questions.

**A trap worth naming in an interview:** an MCP server is trusted code. Its descriptions of tools go into the prompt, so a foreign server can influence the model
even if none of its tools is ever called.

## Integration patterns

**Problem.** AMS must tell ServiceNow, a chat and other programs about incidents. Each of them can be slow, down or different tomorrow.

**Solution.**

- *Transactional Outbox*: the message is saved together with the change, and sent later.
- *Strategy*: each system is a class with `message()` and `send()`.
- *Anti-Corruption Layer*: only `servicenow.py` knows the numbers of ServiceNow.
- *Retry with exponential backoff and jitter*: only for errors that can go away.
- *Idempotency key*: a repeated message can be recognized.

**Trade-offs.** Messages arrive seconds later and sometimes twice. In return, none is lost.

**A trap worth naming in an interview:** a timeout does not mean that nothing has happened. The other side may have done the work, and only the answer was lost. Whoever simply repeats the request
creates a second ticket.

## Guardrails

**Problem.** A language model can be wrong or be controlled by a text that it reads.

**Solution.**

- *Defence in depth*: five layers with different weaknesses.
- *Policy as code*: `policy.py` is a pure function that decides about risk and approver.
- *Taint tracking*: a suspicious text marks everything that was made from it.
- *Chain of Responsibility*: the guardrails are middleware around every agent, and the factory adds them.
- *Human in the loop*: without a decision in time, nothing happens.

**Trade-offs.** Harmless proposals are sometimes blocked. In return, no text can switch the rules off.

**A trap worth naming in an interview:** "We filter prompt injection" is not a security concept. Ask instead: if the model does everything that the attacker wants, what can happen?

## Remediation: Command, Memento, Saga

**Problem.** AMS shall repair a running system. Requests can get lost, programs can stop in the middle, and a repair can be useless.

| Pattern | Where | What it solves |
|---|---|---|
| Command | `ams/remediation/catalog.py` | Each action describes itself, runs, and goes back. The language model only chooses one |
| Memento | column `before` of `remediations` | The old state, for going back |
| Saga | `ams/remediation/runner.py` | Saved steps instead of one transaction over two systems |
| Privilege separation | `ams_executor` | Only a very small program has dangerous rights |

**At most once or at least once?** Messages are sent at least once (Outbox), because a second message does no harm. A restart runs at most once, because a second one does. The question is always: what is worse, twice or never?

**Trade-off.** After a crash, a restart may not have happened. The check notices it, and a person decides again.

More: [ADR-013](../adr/ADR-013-remediation.md)

## React patterns

| Pattern | Where | Problem |
|---|---|---|
| Provider | `context/` | Login and cart are needed everywhere, without passing them through each component |
| Custom hook | `useFetch`, `useAction` | Loading, errors and outdated answers are solved once |
| Error Boundary | `ErrorBoundary.jsx` | A bug in one page does not turn the whole app white |
| Code splitting | `App.jsx` of the shop | Customers do not download the admin pages |
| Protected routes | `routes/` | One place decides who sees which page. The real check is always in the API |

*Redux* or *TanStack Query* would replace much of this in a bigger app. Here, about 100 lines of our own are
easier to follow.

## Left out on purpose

| Pattern | Why not, and when I would use it |
|---|---|
| Event sourcing | Nobody needs to know every earlier state of a product or an order, and replaying events makes each change of their form difficult. For bank accounts, yes |
| Service mesh, sidecar (Istio, Envoy) | It moves retries, mTLS and metrics out of the code. For nine services in one language, the library does that with far less to operate. For fifty services in five languages, yes |
| Strangler fig | A way to replace an old system step by step while customers use it. There were no customers, so there was nothing to protect |
| Kafka | Strong for streams, replays and very many events. Here, single tasks with retries matter more |
| Backend for frontend | One gateway for each kind of client. There is only one client. A second reason for it would be to keep tokens out of the browser ([ADR-019](../adr/ADR-019-keycloak.md)) |
| Choreographed saga, two-phase commit | Compared in [ADR-005](../adr/ADR-005-checkout-saga.md) |
| Consumer-driven contract tests (Pact) | They protect teams from each other. Here the system test starts the real services together |
| Abstract factory, singleton, builder | Spring, Python modules and records already do this |

## What is still missing for production

| Gap | Planned |
|---|---|
| Secrets in a vault, TLS and several instances exist as Terraform code, but were never deployed ([P14-T01](../tickets/P14-T01-aws-architecture.md)) | when you deploy |
| Penetration test by somebody else, second factor for admins (a setting in Keycloak) | not planned |
| A real payment provider with webhooks | not planned |
| Recognising names in ordinary sentences before they reach OpenAI | not planned |
| Orders to the executor that are signed by the approval. A stolen worker could only restart or resize the two listed services | not planned |
| Two people for the highest risks (four-eyes principle) | not planned |
