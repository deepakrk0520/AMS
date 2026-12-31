# Creates the databases and their users, or changes the passwords (P14-T05). Can run as often as you like.
set -e
psql -v ON_ERROR_STOP=1 \
  -v shopsphere="$SHOPSPHERE_PASSWORD" -v ams="$AMS_PASSWORD" -v ams_ai="$AMS_AI_PASSWORD" -v ams_mcp="$AMS_MCP_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN', name) FROM unnest(ARRAY['shopsphere', 'ams', 'ams_ai', 'ams_mcp']) name
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = name) \gexec
ALTER ROLE shopsphere PASSWORD :'shopsphere';
ALTER ROLE ams PASSWORD :'ams';
ALTER ROLE ams_ai PASSWORD :'ams_ai';
ALTER ROLE ams_mcp PASSWORD :'ams_mcp';

-- Only a member of a role may give it a database.
GRANT shopsphere, ams, ams_ai TO CURRENT_USER;
SELECT format('CREATE DATABASE %I OWNER %I', name, name) FROM unnest(ARRAY['shopsphere', 'ams', 'ams_ai']) name
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = name) \gexec
-- By default, every user may connect to every database.
REVOKE CONNECT ON DATABASE shopsphere, ams, ams_ai FROM PUBLIC;
GRANT CONNECT ON DATABASE shopsphere TO ams_mcp;

-- The user of the MCP server can only read (P10-T05).
SELECT 'CREATE ROLE shop_diagnostics NOLOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'shop_diagnostics') \gexec
ALTER ROLE ams_mcp CONNECTION LIMIT 5;
ALTER ROLE ams_mcp SET default_transaction_read_only = on;
ALTER ROLE ams_mcp SET statement_timeout = '5s';
GRANT shop_diagnostics, pg_read_all_stats TO ams_mcp;

-- The knowledge base (P9-T05). Its own user may not install extensions.
\connect ams_ai
CREATE EXTENSION IF NOT EXISTS vector;
SQL
