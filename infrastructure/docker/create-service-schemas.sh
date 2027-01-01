#!/bin/sh
# Database per service: gives every service its own schema and its own database user. No user can see the tables of
# another service. Can run as often as you like; a changed password is taken over. Also used by the tests.
set -eu

sql() {
  psql -q -v ON_ERROR_STOP=1 -U "${PGUSER:-$POSTGRES_USER}" -d "${PGDATABASE:-$POSTGRES_DB}" "$@"
}

create_service() {
  sql -v service="$1" -v schema="$2" -v password="$3" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN', :'service')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'service') \gexec
ALTER ROLE :"service" PASSWORD :'password';
-- Two rights that matter on AWS: there, the admin is no superuser, and databases are closed by default.
GRANT :"service" TO CURRENT_USER;
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'service') \gexec
CREATE SCHEMA IF NOT EXISTS :"schema" AUTHORIZATION :"service";
SQL
}

sql <<'SQL'
SET client_min_messages = warning;
-- For the product search.
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public;
-- May read the diagnostic views of all services. The MCP server of AMS belongs to it.
SELECT 'CREATE ROLE shop_diagnostics NOLOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'shop_diagnostics') \gexec
SQL

create_service keycloak keycloak "${KEYCLOAK_DB_PASSWORD:-change-me}"
create_service customer-service customer "${CUSTOMER_DB_PASSWORD:-change-me}"
create_service catalog-service catalog "${CATALOG_DB_PASSWORD:-change-me}"
create_service inventory-service inventory "${INVENTORY_DB_PASSWORD:-change-me}"
create_service cart-service cart "${CART_DB_PASSWORD:-change-me}"
create_service order-service orders "${ORDER_DB_PASSWORD:-change-me}"
create_service payment-service payment "${PAYMENT_DB_PASSWORD:-change-me}"
echo "All schemas and database users exist."
