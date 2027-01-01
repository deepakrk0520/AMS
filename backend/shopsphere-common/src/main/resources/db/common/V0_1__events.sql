-- The same two tables in the schema of every service that works with events.

-- Outbox: events that still have to be sent, saved together with the change they report.
CREATE TABLE outbox_messages (
    id           UUID         PRIMARY KEY,
    type         VARCHAR(100) NOT NULL,
    payload      TEXT         NOT NULL,
    trace_parent VARCHAR(55),
    created_at   TIMESTAMPTZ  NOT NULL,
    published_at TIMESTAMPTZ
);
CREATE INDEX ix_outbox_messages_waiting ON outbox_messages (created_at) WHERE published_at IS NULL;

-- Inbox: the ids of the events that have taken effect here.
CREATE TABLE processed_messages (
    id           UUID        PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL
);

-- What the MCP server of AMS may read. Views are a contract: the tables behind them can change.
CREATE VIEW diagnostic_events AS SELECT type, created_at, published_at FROM outbox_messages;
GRANT USAGE ON SCHEMA "${flyway:defaultSchema}" TO shop_diagnostics;
GRANT SELECT ON diagnostic_events TO shop_diagnostics;
