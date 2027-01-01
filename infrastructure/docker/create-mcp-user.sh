#!/bin/sh
# Creates the database user of the MCP server, or changes its password (P10-T05). Can run as often as you like.
# The user can read the views diagnostic_* of each service and the statistics of PostgreSQL, and nothing else.
psql -v ON_ERROR_STOP=1 -v password="$MCP_DB_PASSWORD" <<'SQL'
SELECT 'CREATE ROLE shop_diagnostics NOLOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'shop_diagnostics') \gexec
SELECT 'CREATE ROLE ams_mcp LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ams_mcp') \gexec
ALTER ROLE ams_mcp CONNECTION LIMIT 5 PASSWORD :'password';
ALTER ROLE ams_mcp SET default_transaction_read_only = on;
ALTER ROLE ams_mcp SET statement_timeout = '5s';
GRANT shop_diagnostics, pg_read_all_stats TO ams_mcp;
SQL
