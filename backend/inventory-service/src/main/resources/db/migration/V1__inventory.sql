-- Stock for each product. The check constraint makes overselling impossible.
CREATE TABLE inventory (
    product_id      UUID         PRIMARY KEY,
    -- A copy from catalog-service. product_version tells which state of the product it is.
    sku             VARCHAR(50)  NOT NULL,
    product_name    VARCHAR(200) NOT NULL,
    product_version BIGINT       NOT NULL,
    quantity        INTEGER      NOT NULL DEFAULT 0,
    reorder_level   INTEGER      NOT NULL DEFAULT 0,
    -- Rises with every change of the quantity.
    version         BIGINT       NOT NULL DEFAULT 0,
    CONSTRAINT ck_inventory_quantity CHECK (quantity >= 0),
    CONSTRAINT ck_inventory_reorder_level CHECK (reorder_level >= 0)
);
CREATE INDEX ix_inventory_name ON inventory (product_name, product_id);

-- The stock that was taken for each order, so that it can be given back.
CREATE TABLE reservations (
    order_id   UUID        PRIMARY KEY,
    status     VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_reservations_status CHECK (status IN ('RESERVED', 'RELEASED'))
);

CREATE TABLE reservation_items (
    order_id   UUID    NOT NULL REFERENCES reservations (order_id),
    product_id UUID    NOT NULL REFERENCES inventory (product_id),
    quantity   INTEGER NOT NULL,
    PRIMARY KEY (order_id, product_id),
    CONSTRAINT ck_reservation_items_quantity CHECK (quantity > 0)
);
