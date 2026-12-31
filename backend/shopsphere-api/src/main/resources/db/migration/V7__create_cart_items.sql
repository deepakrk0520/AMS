-- V7: Shopping cart (P2-T04). A customer's cart is simply the set of their cart_items rows.
CREATE TABLE cart_items (
    id          UUID    PRIMARY KEY,
    customer_id UUID    NOT NULL REFERENCES users (id),
    product_id  UUID    NOT NULL REFERENCES products (id),
    quantity    INTEGER NOT NULL,
    CONSTRAINT uq_cart_items_customer_product UNIQUE (customer_id, product_id),
    CONSTRAINT ck_cart_items_quantity CHECK (quantity > 0)
);
