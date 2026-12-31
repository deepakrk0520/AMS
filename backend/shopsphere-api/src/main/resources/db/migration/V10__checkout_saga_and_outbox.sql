-- V10: Payment outside the database transaction, and reliable events.

-- A new order waits for its payment. If the payment fails, the order gives its key back,
-- so that the customer can try again with the same key.
ALTER TABLE orders ALTER COLUMN idempotency_key DROP NOT NULL;
ALTER TABLE orders DROP CONSTRAINT ck_orders_status;
ALTER TABLE orders ADD CONSTRAINT ck_orders_status
    CHECK (status IN ('PENDING', 'PAID', 'PAYMENT_FAILED', 'SHIPPED', 'DELIVERED', 'CANCELLED'));

ALTER TABLE payments DROP CONSTRAINT ck_payments_status;
ALTER TABLE payments ADD CONSTRAINT ck_payments_status
    CHECK (status IN ('CAPTURED', 'REFUND_PENDING', 'REFUNDED'));

-- Events that still have to be sent to RabbitMQ, saved together with the change they report.
CREATE TABLE outbox_messages (
    id           UUID         PRIMARY KEY,
    type         VARCHAR(100) NOT NULL,
    payload      TEXT         NOT NULL,
    created_at   TIMESTAMPTZ  NOT NULL,
    published_at TIMESTAMPTZ
);
CREATE INDEX ix_outbox_messages_waiting ON outbox_messages (created_at) WHERE published_at IS NULL;
