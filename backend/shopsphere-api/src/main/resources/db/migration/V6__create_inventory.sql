-- V6: Stock per product (P2-T03). The check constraint makes overselling impossible.
CREATE TABLE inventory (
    product_id    UUID    PRIMARY KEY REFERENCES products (id),
    quantity      INTEGER NOT NULL,
    reorder_level INTEGER NOT NULL,
    CONSTRAINT ck_inventory_quantity CHECK (quantity >= 0),
    CONSTRAINT ck_inventory_reorder_level CHECK (reorder_level >= 0)
);
