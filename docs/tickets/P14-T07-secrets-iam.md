# P14-T07 - Secrets Manager and IAM

## Nobody knows the passwords

Terraform creates all passwords and keys, also the private key for the tokens, as `ephemeral` values and writes them to Secrets Manager as *write-only*. They appear neither in the plan nor in the state. Before Terraform 1.11, each password was readable in the
state file.

**Three exceptions:**

| Value | Where it is | Why |
|---|---|---|
| Password of RabbitMQ | State | The resource for Amazon MQ has no write-only field |
| Key for the alarms of AWS | State | The same for EventBridge |
| Key of OpenAI | Entered by a person in the console | Terraform cannot create it |

So the bucket with the state is private and encrypted.

## Two roles per program

| Role | Used by | May |
|---|---|---|
| Execution | ECS, before the start | Load the image, write logs, read **its own** secret |
| Task | The program | Nothing. Only the MCP server may search the logs of the shop |

If somebody takes over the web shop, they cannot read the keys of AMS.

## The pipeline cannot make itself more powerful

A pipeline that creates roles could create one with all rights. Each new role therefore needs a *permissions boundary*: a limit that no policy can exceed. Without it, AWS refuses.

## Changing all passwords

1. Increase `secrets_version` by one.
2. Run the pipeline with `prepare`, then with `deploy`.

The shop is down in between, and everybody has to log in again.

## Known limits

- The deploy role has wide rights (`PowerUserAccess`). A list of the exact rights would be better, but can only be written after the first real deployment.
- Changing passwords without a break needs two valid passwords at the same time.
