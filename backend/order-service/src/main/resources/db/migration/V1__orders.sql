-- Address, names and prices are copies, so later changes in other services never change a past order.
CREATE TABLE orders (
    id              UUID           PRIMARY KEY,
    customer_id     UUID           NOT NULL,
    -- If the payment fails, the order gives its key back, so that the customer can try again with the same key.
    idempotency_key VARCHAR(64),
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
    CONSTRAINT ck_orders_status
        CHECK (status IN ('PENDING', 'PAID', 'PAYMENT_FAILED', 'SHIPPED', 'DELIVERED', 'CANCELLED'))
);
-- The list for admins, newest first, for all or for one status.
CREATE INDEX ix_orders_created_at ON orders (created_at);
CREATE INDEX ix_orders_status_created_at ON orders (status, created_at);

CREATE TABLE order_items (
    order_id     UUID           NOT NULL REFERENCES orders (id),
    product_id   UUID           NOT NULL,
    sku          VARCHAR(50)    NOT NULL,
    product_name VARCHAR(200)   NOT NULL,
    unit_price   NUMERIC(12, 2) NOT NULL,
    quantity     INTEGER        NOT NULL,
    PRIMARY KEY (order_id, product_id)
);

-- The checkouts that are running at this moment (the log of the saga). The order does not exist at the beginning,
-- so there is no foreign key.
CREATE TABLE checkouts (
    order_id    UUID        PRIMARY KEY,
    customer_id UUID        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_checkouts_customer UNIQUE (customer_id)
);

-- What the MCP server of AMS may read: no customers, addresses or amounts.
CREATE VIEW diagnostic_orders AS SELECT status, created_at FROM orders;
GRANT SELECT ON diagnostic_orders TO shop_diagnostics;
