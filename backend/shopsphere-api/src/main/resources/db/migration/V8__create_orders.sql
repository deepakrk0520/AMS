-- V8: Orders (P2-T05). Address, names and prices are copied, so later edits never change a past order.
CREATE TABLE orders (
    id              UUID           PRIMARY KEY,
    customer_id     UUID           NOT NULL REFERENCES users (id),
    idempotency_key VARCHAR(64)    NOT NULL,
    status          VARCHAR(20)    NOT NULL,
    total           NUMERIC(14, 2) NOT NULL,
    line1           VARCHAR(200)   NOT NULL,
    line2           VARCHAR(200),
    city            VARCHAR(100)   NOT NULL,
    state           VARCHAR(100)   NOT NULL,
    postal_code     VARCHAR(20)    NOT NULL,
    country         VARCHAR(100)   NOT NULL,
    created_at      TIMESTAMPTZ    NOT NULL,
    updated_at      TIMESTAMPTZ    NOT NULL,
    version         BIGINT         NOT NULL,
    CONSTRAINT uq_orders_idempotency_key UNIQUE (customer_id, idempotency_key),
    CONSTRAINT ck_orders_status CHECK (status IN ('PAID', 'SHIPPED', 'DELIVERED', 'CANCELLED'))
);

CREATE TABLE order_items (
    order_id     UUID           NOT NULL REFERENCES orders (id),
    product_id   UUID           NOT NULL REFERENCES products (id),
    sku          VARCHAR(50)    NOT NULL,
    product_name VARCHAR(200)   NOT NULL,
    unit_price   NUMERIC(12, 2) NOT NULL,
    quantity     INTEGER        NOT NULL,
    PRIMARY KEY (order_id, product_id)
);

CREATE INDEX ix_orders_status ON orders (status);
