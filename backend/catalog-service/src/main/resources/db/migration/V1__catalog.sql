-- The write model: categories and products without repeated data.
CREATE TABLE categories (
    id          UUID         PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    CONSTRAINT uq_categories_name UNIQUE (name)
);

CREATE TABLE products (
    id          UUID           PRIMARY KEY,
    sku         VARCHAR(50)    NOT NULL,
    name        VARCHAR(200)   NOT NULL,
    description VARCHAR(2000),
    price       NUMERIC(12, 2) NOT NULL,
    category_id UUID           NOT NULL REFERENCES categories (id),
    active      BOOLEAN        NOT NULL,
    created_at  TIMESTAMPTZ    NOT NULL,
    updated_at  TIMESTAMPTZ    NOT NULL,
    version     BIGINT         NOT NULL,
    CONSTRAINT uq_products_sku UNIQUE (sku),
    CONSTRAINT ck_products_price CHECK (price > 0)
);
CREATE INDEX ix_products_category ON products (category_id);
CREATE INDEX ix_products_name ON products (name, id);

-- The read model: one complete row for each product in the shop. It can be built again from the tables above.
CREATE TABLE product_views (
    id                   UUID           PRIMARY KEY REFERENCES products (id),
    sku                  VARCHAR(50)    NOT NULL,
    name                 VARCHAR(200)   NOT NULL,
    description          VARCHAR(2000),
    price                NUMERIC(12, 2) NOT NULL,
    category_id          UUID           NOT NULL,
    category_name        VARCHAR(100)   NOT NULL,
    category_description VARCHAR(500),
    active               BOOLEAN        NOT NULL,
    -- From inventory-service, by event. A new product has no stock.
    in_stock             BOOLEAN        NOT NULL DEFAULT FALSE,
    availability_version BIGINT         NOT NULL DEFAULT -1
);
-- Browsing: the database reads the first 20 products in the wanted order, instead of sorting all of them.
CREATE INDEX ix_product_views_name ON product_views (name, id) WHERE active;
CREATE INDEX ix_product_views_price ON product_views (price) WHERE active;
CREATE INDEX ix_product_views_category ON product_views (category_id, name, id) WHERE active;
-- Searching: finds text in the middle of a word. A normal index only knows how a word begins.
CREATE INDEX ix_product_views_name_search ON product_views USING gin (lower(name) public.gin_trgm_ops);
CREATE INDEX ix_product_views_sku_search ON product_views USING gin (lower(sku) public.gin_trgm_ops);
