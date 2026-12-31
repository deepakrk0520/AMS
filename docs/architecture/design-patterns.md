# Design Patterns

Which patterns this project uses, which problem each one solves here, what else was possible, and what it
costs. A pattern without a problem is only decoration, so the end of this page also lists patterns that
were left out on purpose.

`SHOP` stands for `backend/shopsphere-api/src/main/java/com/shopsphere/api`.

## Overview

| Pattern | Kind | Where |
|---|---|---|
| [Saga](#saga) | Distributed systems | `SHOP/checkout` |
| [Idempotency key](#idempotency-key) | Distributed systems | `SHOP/checkout`, `SHOP/payment` |
| [Transactional Outbox](#transactional-outbox) | Messaging | `SHOP/messaging` |
| [Publish-Subscribe, Idempotent Consumer, Dead Letter Queue](#publish-subscribe-idempotent-consumer-dead-letter-queue) | Messaging | `SHOP/messaging`, `SHOP/payment` |
| [Circuit Breaker and Retry](#circuit-breaker-and-retry) | Resilience | `SHOP/payment`, `ai/ams-agents` |
| [Adapter, Ports and Adapters](#adapter-ports-and-adapters) | Structure | `SHOP/payment`, `ai/ams-agents` |
| [Decorator](#decorator) | Structure | `SHOP/payment`, `SHOP/fault`, `ai/ams-agents` |
| [Observer (domain events)](#observer-domain-events) | Behaviour | `ai/ams-api`, `SHOP/product`, `SHOP/observability` |
| [State machine](#state-machine) | Behaviour | `SHOP/order/OrderStatus`, `ai/ams-api/ams/incidents/models.py` |
| [Cache-Aside](#cache-aside) | Data | `SHOP/product`, `SHOP/cache` |
| [Pessimistic, optimistic and atomic updates](#pessimistic-optimistic-and-atomic-updates) | Data | `SHOP/cart`, `SHOP/order`, `SHOP/inventory` |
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

## Saga

**Problem.** A checkout changes our database and takes money at a payment provider. A database rollback
cannot undo a charge. In the first version, the payment ran inside the transaction: if saving failed after
the charge, the customer had paid for an order that did not exist. A slow provider also kept a database
connection and row locks busy.

**Solution.** Three separate steps, led by `CheckoutService` (orchestration):

```
1. database   order PENDING, take stock, empty cart
2. provider   charge
3. database   order PAID, store payment
              or, after a failure: order PAYMENT_FAILED, return stock, refill cart, cancel the charge
```

The second form of step 3 is the *compensation*. If the API stops in between, `CheckoutRecovery` finds
orders that are `PENDING` for more than five minutes and compensates them.

**Alternatives**

- *One transaction around everything:* simplest, but wrong as soon as a real provider is involved.
- *Two-phase commit (XA):* payment providers do not support it.
- *Choreography* (each module reacts to events, nobody leads): less coupling, but nobody can read the
  whole process in one place. With three steps, a leader is easier to understand.

**Trade-offs.** For a moment, others can see a `PENDING` order and reduced stock: the steps are not
isolated from each other. Every step needs a compensation that must itself be safe to repeat.

## Idempotency key

**Problem.** The answer to a checkout gets lost, and the browser sends it again. The customer must not
pay twice.

**Solution.** The client sends an `Idempotency-Key`. The database allows it once per customer; a
repetition returns the first order. Towards the provider, the order id has the same role, which is
what makes *Retry* safe there. After a failed payment, the order gives the key back, so the customer can
try another card.

**Trade-off.** The client has to cooperate: a new key for each purchase, the same key for each repetition.

## Transactional Outbox

**Problem.** Cancelling an order changes the database and must lead to a refund. Two systems again:
if we save first and then send a message, a crash in between loses the refund. If we send first, the save
may fail afterwards. This is the *dual write* problem.

**Solution.** `Outbox` writes the event into the table `outbox_messages`, in the same transaction as the
change. `OutboxRelay` sends waiting events to RabbitMQ every second and marks them only after RabbitMQ has
confirmed. If RabbitMQ is down, events wait, the shop keeps working, and an alert fires after five minutes.
Several instances of the API can run: `FOR UPDATE SKIP LOCKED` gives each one different rows.

**Alternatives**

- *Change data capture (Debezium)* reads the database log: no polling, but one more system to run.
- *Spring Modulith* contains a ready-made version. 100 lines of our own show how it works.

**Trade-offs.** An event can arrive twice (*at least once*), so consumers must cope with that. Events are
up to a second late. The order of events is not guaranteed when several instances send.

## Publish-Subscribe, Idempotent Consumer, Dead Letter Queue

**Problem.** The order module should not know who reacts to an event, repeated messages must do no harm,
and a message that always fails must not block the others.

**Solution**

- All events go to one *topic exchange*. A consumer has its own queue and picks its event types. The
  payment module takes `order.cancelled` and `order.payment-failed`. `order.placed` has no consumer yet;
  it is the connection point for AI AMS that ADR-002 describes.
- `PaymentService.refund` acts only while the payment is `REFUND_PENDING`. The second message finds
  `REFUNDED` and does nothing.
- A message that fails is judged by the reason. A temporary problem, such as an outage of the provider, sends it
  to a *retry queue*, which returns it after 30 seconds, for as long as the outage lasts. Anything else, such as an
  unknown order, goes to the *dead letter queue* `shopsphere.payments.failed`, where a person looks at it.

**Trade-off.** A cancelled order is refunded a moment later, not at once. The API shows this honestly as
`REFUND_PENDING`. *(Eventual consistency.)*

## Circuit Breaker and Retry

**Problem.** When a provider is down, every request waits for it. Requests pile up until the whole shop
stands still, and the provider gets no peace to recover.

**Solution.** *Retry* bridges short disturbances: three tries with growing, slightly random pauses. The
*Circuit Breaker* handles long ones: when half of the last 20 calls failed, it opens for ten seconds, and
requests fail at once. Then three test calls decide whether it closes. The shop uses Resilience4j; the AI
backend has 40 readable lines of its own.

**Why the breaker is outside of the retry.** Three tries of one purchase count as one failure. The other way
round, retries would hammer against an open breaker.

**Trade-offs.** After the provider has recovered, purchases still fail for up to ten seconds. Retry is only
allowed because the calls are idempotent. Each instance of the API has its own breaker.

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
AI:       Metered( DailyBudget( CircuitBreaker( OpenAiErrors( ChatOpenAI ) ) ) )
```

`UnreliablePaymentGateway` exists only in the profile `fault-simulation`. Because it sits inside, simulated
outages test the real breaker.

**Trade-off.** The order matters and is visible only where the parts are put together
(`PaymentGatewayConfig`, `app.py`). In the AI backend, LangChain calls these classes as *middleware* around each question.

## Observer (domain events)

**Problem.** When an incident opens, the audit log and the notifications need to know. If the incident code
calls both, it changes again with every new listener, such as ServiceNow in Phase 11.

**Solution.** In AMS, services call `publish(session, Event(...))`. The audit log subscribes to everything,
the notifications to some events. In the shop, Spring's event mechanism does the same: a new product gets
its stock record, and the metrics count orders after the commit.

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

**Solution.** `ProductService.get` asks Redis first and the database second. Methods that change a product or its
category remove the entry, but only after the database change is saved. Prices in a checkout always come from
the database.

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
the shop, `app.py` in the AI backend. `create_app` is a *factory*, so tests can build the same application
with simulated connections.

## Agent patterns

**Problem.** A language model can search and reason, but it can also invent facts, run in circles, cost a lot, or follow
instructions that somebody has hidden in a log line.

| Pattern | Solution here |
|---|---|
| Orchestrator with a fixed graph | Python code decides who works next, not a model |
| Specialised agents, least privilege | The agent that reads logs cannot propose actions, and the other way round |
| Grounding | The diagnosis points to numbered findings instead of repeating facts from memory |
| Feedback loop with a limit | Not sure? One more round of evidence, then it ends |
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
(*hybrid search*). The agents have to name the passages they used.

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

| Pattern | Why not |
|---|---|
| Microservices for the shop | One team and one database. The modules have clear borders and could be split later. The checkout already uses a saga and events |
| CQRS, Event Sourcing | Reading and writing need no different models here. The audit log answers "who did what" |
| Abstract Factory, Singleton, Builder | Spring, Python modules and records already do this |
| API Gateway | nginx passes requests on. On AWS, the load balancer does it |

## What is still missing for production

| Gap | Planned |
|---|---|
| Secrets in a vault, TLS and several instances exist as Terraform code, but were never deployed ([P14-T01](../tickets/P14-T01-aws-architecture.md)) | when you deploy |
| Penetration test by somebody else, second factor for admins | not planned |
| A real payment provider with webhooks | not planned |
| Recognising names in ordinary sentences before they reach OpenAI | not planned |
| Orders to the executor that are signed by the approval. A stolen worker could only restart or resize the two listed services | not planned |
| Two people for the highest risks (four-eyes principle) | not planned |
