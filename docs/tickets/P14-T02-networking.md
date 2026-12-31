# P14-T02 - VPC and Networking

## Three kinds of subnets, each in two zones

| Subnet | Contains | From the internet | To the internet |
|---|---|---|---|
| public | Load balancer, NAT gateway | yes | yes |
| private | Containers | no | through the NAT gateway |
| data | PostgreSQL, Valkey, RabbitMQ | no | no |

A zone is a separate data centre. If one fails, the other goes on.

## Security groups

They name other groups instead of addresses, so nothing has to change when a container gets a new address.

```
internet --80, 443--> load balancer --> containers --5432, 6379, 5671--> data
```

## Trade-off: one NAT gateway

A NAT gateway costs 41 USD per month. The default is one for both zones. If its zone fails, the containers in the other zone cannot reach OpenAI or load images. With `production = true`, each zone has its own.

Images from ECR come mostly from S3. A free gateway endpoint keeps this traffic away from the NAT gateway, which costs money per gigabyte.

## Code

`infrastructure/terraform/app/network.tf`

## Known limits

- All containers share one security group, so each one can reach each database. Passwords and database rights still separate them. One group per service would be stricter.
- Containers may open connections to any address. A firewall with a list of names (OpenAI, AWS) would be the next step.
- No VPC flow logs, to save money.
