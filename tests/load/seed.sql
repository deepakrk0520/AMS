-- Every service gets its part, as if the events had brought it there.
-- A shop after a few good years: 10,000 products, 20,000 customers and 300,000 orders (P15-T03).
-- Nobody can sign in as these customers, because their password hash is not a hash.
INSERT INTO catalog.categories (id, name) SELECT gen_random_uuid(), 'Load ' || n FROM generate_series(1, 20) n;

INSERT INTO catalog.products (id, sku, name, description, price, category_id, active, created_at, updated_at, version)
SELECT gen_random_uuid(), 'LOAD-' || n,
       (ARRAY ['Lamp', 'Chair', 'Backpack', 'Headphones', 'Mug', 'Keyboard', 'Bottle', 'Notebook'])[1 + n % 8] || ' ' || n,
       repeat('A useful product. ', 20), 100 + n % 5000,
       (SELECT id FROM catalog.categories WHERE name = 'Load ' || (1 + n % 20)), true, now(), now(), 0
FROM generate_series(1, 10000) n;

INSERT INTO catalog.product_views (id, sku, name, description, price, category_id, category_name, active, in_stock)
SELECT p.id, p.sku, p.name, p.description, p.price, c.id, c.name, true, true
FROM catalog.products p JOIN catalog.categories c ON c.id = p.category_id WHERE p.sku LIKE 'LOAD-%';

INSERT INTO inventory.inventory (product_id, sku, product_name, product_version, quantity, reorder_level)
SELECT id, sku, name, 0, 1000000, 10 FROM catalog.products WHERE sku LIKE 'LOAD-%';

INSERT INTO cart.products (id, sku, name, price, active, version)
SELECT id, sku, name, price, true, 0 FROM catalog.products WHERE sku LIKE 'LOAD-%';

INSERT INTO identity.users (email, password_hash, role, first_name, last_name)
SELECT 'load-' || n || '@example.com', 'nobody', 'CUSTOMER', 'Load', 'User ' || n FROM generate_series(1, 20000) n;

CREATE TEMP TABLE numbered_users AS
SELECT id, row_number() OVER () AS n FROM identity.users WHERE email LIKE 'load-%';
CREATE TEMP TABLE numbered_products AS
SELECT id, sku, name, price, row_number() OVER () AS n FROM catalog.products WHERE sku LIKE 'LOAD-%';

INSERT INTO orders.orders (id, customer_id, idempotency_key, status, total, line1, city, state, postal_code, country,
                    created_at, updated_at, version)
SELECT gen_random_uuid(), u.id, 'load-' || o, CASE WHEN o % 50 = 0 THEN 'PAID' WHEN o % 20 = 0 THEN 'CANCELLED' ELSE 'DELIVERED' END,
       500, '1 Main Street', 'Pune', 'MH', '411001', 'India',
       now() - o * interval '5 minutes', now() - o * interval '5 minutes', 0
FROM generate_series(1, 300000) o JOIN numbered_users u ON u.n = 1 + o % 20000;

INSERT INTO orders.order_items (order_id, product_id, sku, product_name, unit_price, quantity)
SELECT o.id, p.id, p.sku, p.name, p.price, 1
FROM (SELECT id, row_number() OVER () AS n FROM orders.orders WHERE idempotency_key LIKE 'load-%') o
CROSS JOIN generate_series(0, 1) i
JOIN numbered_products p ON p.n = 1 + (o.n * 7 + i) % 10000;

INSERT INTO payment.payments (order_id, customer_id, amount, status, reference, created_at, updated_at)
SELECT id, customer_id, total, CASE status WHEN 'CANCELLED' THEN 'REFUNDED' ELSE 'CAPTURED' END, 'load', created_at, created_at
FROM orders.orders WHERE idempotency_key LIKE 'load-%';

ANALYZE;
