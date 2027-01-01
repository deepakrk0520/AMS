-- One payment for each order.
CREATE TABLE payments (
    order_id    UUID        PRIMARY KEY,
    -- Empty when the order was given up before it was paid.
    customer_id UUID,
    amount      NUMERIC(14, 2),
    reference   VARCHAR(100),
    status      VARCHAR(20) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_payments_status
        CHECK (status IN ('CAPTURED', 'REFUND_PENDING', 'REFUNDED', 'CANCEL_PENDING', 'CANCELLED'))
);
-- For the job that returns money. Only the few open rows are in this index.
CREATE INDEX ix_payments_open ON payments (created_at) WHERE status IN ('REFUND_PENDING', 'CANCEL_PENDING');

-- What the MCP server of AMS may read: no customers and no amounts.
CREATE VIEW diagnostic_payments AS SELECT status, created_at FROM payments;
GRANT SELECT ON diagnostic_payments TO shop_diagnostics;
