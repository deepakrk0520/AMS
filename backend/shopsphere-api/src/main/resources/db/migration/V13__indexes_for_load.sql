-- V13: Indexes that the load test has asked for (P15-T05). The measurements are in docs/tickets/P15-T05-*.md.

-- Browsing: the database reads the first 20 products in the wanted order, instead of sorting all of them.
CREATE INDEX ix_products_active_name ON products (name, id) WHERE active;
CREATE INDEX ix_products_active_price ON products (price) WHERE active;

-- Searching: finds text in the middle of a word. A normal index only knows how a word begins.
CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public;
CREATE INDEX ix_products_name_search ON products USING gin (lower(name) public.gin_trgm_ops);
CREATE INDEX ix_products_sku_search ON products USING gin (lower(sku) public.gin_trgm_ops);

-- The list of orders for admins, newest first, for all or for one status.
CREATE INDEX ix_orders_created_at ON orders (created_at);
CREATE INDEX ix_orders_status_created_at ON orders (status, created_at);
DROP INDEX ix_orders_status; -- the new index begins with the same column
