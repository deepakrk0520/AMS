# P14-T05 - RDS PostgreSQL

## One server, three databases

| Database | Owner | Who else |
|---|---|---|
| `shopsphere`, with six schemas | one user for each service | `ams_mcp`, only reading the views for diagnosis |
| `ams` | `ams` | nobody |
| `ams_ai` | `ams_ai`, with pgvector | nobody |

Three servers would separate better but cost three times as much. PostgreSQL refuses connections to a foreign database, so the borders stay, and each database can move to its own server later. **The trade-off:** a slow query of AMS can slow
down the shop.

## The setup task

RDS creates an empty server. `files/database-setup.sh` creates the databases, the users and their rights. It runs as a container inside the network, because the database cannot be reached from outside. It can run as often as you like.

The schemas of the shop are made by the same script as on a laptop (`infrastructure/docker/create-service-schemas.sh`). The tables come from the programs themselves, as on the laptop: Flyway for the shop, Alembic for AMS.

## Safety

| Topic | Setting |
|---|---|
| Encryption | Storage and connections |
| Backup | Every day, kept for 7 days. Any moment in between can be restored |
| Main password | Created and changed by RDS. Only the setup task may read it |
| `production = true` | A standby in the other zone, no deletion by mistake, a last backup before removal |

## Checked

The setup script ran twice on a local PostgreSQL 16, with a user who, like on RDS, is not a superuser. The databases, the passwords and the refused connections were tested.

## Known limits

- With `production = false`, **`terraform destroy` deletes all data without a last backup.** That is right for a demo and wrong for a real shop.
- The connection is encrypted, but the programs do not check the certificate of the server yet.
- All passwords are changed together, with a short break.
