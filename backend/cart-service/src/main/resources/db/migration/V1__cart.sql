-- One row for each customer who has used a cart. It is locked while the cart changes.
CREATE TABLE carts (
    customer_id UUID PRIMARY KEY
);

-- A copy from catalog-service. version tells which state of the product it is.
CREATE TABLE products (
    id      UUID           PRIMARY KEY,
    sku     VARCHAR(50)    NOT NULL,
    name    VARCHAR(200)   NOT NULL,
    price   NUMERIC(12, 2) NOT NULL,
    active  BOOLEAN        NOT NULL,
    version BIGINT         NOT NULL
);

CREATE TABLE cart_items (
    id          UUID    PRIMARY KEY,
    customer_id UUID    NOT NULL REFERENCES carts (customer_id),
    product_id  UUID    NOT NULL REFERENCES products (id),
    quantity    INTEGER NOT NULL,
    CONSTRAINT uq_cart_items_customer_product UNIQUE (customer_id, product_id),
    CONSTRAINT ck_cart_items_quantity CHECK (quantity > 0)
);

-- The orders whose items have been removed from the cart, so that no order is removed twice.
CREATE TABLE purchases (
    order_id   UUID        PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL
);
