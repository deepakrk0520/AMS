# P19-T02 - customer-service, and One Check for All Tokens

## Goal

`identity-service` loses the login and keeps what belongs to the shop. It is now called `customer-service`, because that is what is left.

## Who owns what

| Keycloak | `customer-service` |
|---|---|
| email, password, role, blocked or not | name, phone number, addresses |

Both use the same id: the subject (`sub`) of the token.

## The first visit

Nobody tells `customer-service` about a new account. When a person comes for the first time, it creates the customer **from the token** (*just-in-time provisioning*). The token is signed, so its name and email can be trusted.

It is one SQL statement with `ON CONFLICT`. After the login, the browser sends several requests at once, and with "look first, then insert" two of them would create the same customer.

*Alternative:* Keycloak could send an event for each new account. That needs a plugin in Keycloak, and something must repeat lost events.

## Blocking a customer

An admin of the shop blocks a customer on the same path as before. `customer-service` first tells Keycloak, and then notes it in its own table. If Keycloak does not answer, nothing changes, and the admin sees an error.

The call uses the same protections as the calls between services: timeout, retry and circuit breaker.

## Checking a token

`TokenConfig` in the shared library does it for all services. A token is accepted only if all of this is true:

1. It is signed with the key of Keycloak (RS256 and nothing else).
2. The issuer is our realm.
3. It is meant for our services (`aud` contains `shopsphere-api`). So a token for Keycloak's own administration does not open the shop.
4. It has not expired.

The public keys are kept for a day. If Keycloak is down, services go on checking tokens.

## What is gone

Password hashes, the login and registration endpoints, the counter for wrong passwords, the private key, Spring Authorization Server, and the check of ended sessions in the gateway. Redis is no longer needed for security, only for speed and for the limit of requests.

## Verify

```bash
cd backend && ./mvnw test -pl customer-service -am
```

`CustomerTest` covers the first visit, two first requests at the same moment, blocking, and a Keycloak that does not answer. `EndpointRulesTest` checks each endpoint without a token, with the wrong role, and with a token of a service.

## Known limits

- The role is in the token. Who loses the role `ADMIN` keeps it for up to 5 minutes.
- A customer who has signed up but never opened the account page or added an address is not yet in the list of the admin.
- Accounts from before are not copied. Their password hashes are still in the old schema `identity`, which nothing uses and nothing deletes.
