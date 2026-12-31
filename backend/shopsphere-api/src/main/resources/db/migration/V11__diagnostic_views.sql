-- V11: What the MCP server of AMS may read about orders, payments and events (P10-T05).
-- These views are a contract: the tables behind them can change, the views keep their columns.
-- They contain no customers, addresses or amounts.
CREATE VIEW diagnostic_orders AS SELECT status, created_at FROM orders;
CREATE VIEW diagnostic_payments AS SELECT status, created_at FROM payments;
CREATE VIEW diagnostic_events AS SELECT type, created_at, published_at FROM outbox_messages;

-- Roles belong to the whole server, so this one can exist already.
DO $$
BEGIN
    CREATE ROLE shop_diagnostics NOLOGIN;
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;
GRANT SELECT ON diagnostic_orders, diagnostic_payments, diagnostic_events TO shop_diagnostics;
