-- V9: One payment per order (P2-T07).
CREATE TABLE payments (
    id         UUID           PRIMARY KEY,
    order_id   UUID           NOT NULL REFERENCES orders (id),
    amount     NUMERIC(14, 2) NOT NULL,
    status     VARCHAR(20)    NOT NULL,
    reference  VARCHAR(100)   NOT NULL,
    created_at TIMESTAMPTZ    NOT NULL,
    updated_at TIMESTAMPTZ    NOT NULL,
    CONSTRAINT uq_payments_order UNIQUE (order_id),
    CONSTRAINT ck_payments_status CHECK (status IN ('CAPTURED', 'REFUNDED'))
);
