# P19-T04 - A RabbitMQ Login for Each Service

## Goal

A hijacked service cannot read the events of others, and cannot pretend that an order was cancelled. Before, all services used the admin of RabbitMQ.

## How it works

`broker-setup` is a container that runs `infrastructure/rabbitmq/create_service_logins.py` and ends. The script is one list:

| Service | Sends | Receives |
|---|---|---|
| `catalog-service` | `product.changed` | `availability.changed` |
| `inventory-service` | `availability.changed` | `product.changed`, `order.cancelled`, `checkout.failed` |
| `cart-service` | nothing | `product.changed`, `order.placed` |
| `order-service` | `order.placed`, `order.cancelled`, `checkout.failed` | nothing |
| `payment-service` | nothing | `order.cancelled`, `checkout.failed` |

From this list it makes two kinds of rights:

- **Permissions:** a service may create, write and read only its own queues.
- **Topic permissions:** in the common exchange it may send only its own types of events, and subscribe only to the ones it handles.

It can run again at any time. A changed password in `.env` is taken over.

## Two changes in the services

- The common exchange is created by the script. A service has no right to do that.
- Retries used the "default exchange" of RabbitMQ, which reaches every queue. Now each service has a small exchange of its own, with the name of its queue.

## Decisions

- **One list in one file**, and not a setting in each service. Somebody who changes a service should not be able to give it more rights by that.
- **Python**, because the image of RabbitMQ already contains it. No further image, no library.

*Alternatives:* **signed events** would also prove who has sent an old event from the queue. They need keys in each service, and the rights already stop the sending. **OAuth2 in RabbitMQ** could use the tokens of Keycloak. Then a broken Keycloak would also stop the events.

## Verify

```bash
cd backend && ./mvnw test -pl inventory-service -am -Dtest=RabbitRightsTest -Dsurefire.failIfNoSpecifiedTests=false
```

It uses the real script and a real RabbitMQ: a service cannot send a foreign event, subscribe to one, read a foreign queue, or create and delete one. The system test checks that no connection uses the admin.

**A test that proved nothing:** the first version used Spring's `RabbitAdmin`, which writes such errors to the log and continues. The test failed although RabbitMQ had refused. Now it talks to RabbitMQ directly.

## Known limits

- Messages are not encrypted inside Docker. On AWS, the connection to RabbitMQ is.
- Old queues of an earlier version have other settings. `docker compose logs <service>` then says `PRECONDITION_FAILED`, and the old queue has to be deleted in the administration of RabbitMQ.
