-- V12: Production hardening (P15).

-- Every token contains this number. Logging out raises it, and all earlier tokens stop working.
ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0;

-- The trace of the request that caused the event, so that it goes on behind RabbitMQ.
ALTER TABLE outbox_messages ADD COLUMN trace_parent VARCHAR(55);
