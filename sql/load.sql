-- Loads the sample data into a Fabric Warehouse. Same rows as the three CSVs.
-- Fabric Warehouse does not enforce keys, so the integrity queries at the bottom
-- stand in for them: every one must return zero rows before the agent is tested.
-- Types are limited to what Warehouse tables allow (varchar, date, int).

CREATE TABLE customers (
    customer_id   VARCHAR(10)  NOT NULL,
    customer_name VARCHAR(100) NOT NULL
);

CREATE TABLE orders (
    order_id    VARCHAR(10) NOT NULL,
    customer_id VARCHAR(10) NOT NULL,
    order_date  DATE        NOT NULL,
    gross_cents INT         NOT NULL,
    status      VARCHAR(20) NOT NULL
);

CREATE TABLE refunds (
    refund_id    VARCHAR(10) NOT NULL,
    order_id     VARCHAR(10) NOT NULL,
    refund_date  DATE        NOT NULL,
    refund_cents INT         NOT NULL
);

INSERT INTO customers (customer_id, customer_name) VALUES
    ('A', 'Alder Supply'),
    ('B', 'Birch Outfitters'),
    ('C', 'Cedar Goods');

INSERT INTO orders (order_id, customer_id, order_date, gross_cents, status) VALUES
    ('O1', 'A', '2026-08-05', 10000, 'completed'),
    ('O2', 'A', '2026-08-20',  5000, 'completed'),
    ('O3', 'B', '2026-08-10',  8000, 'completed'),
    ('O4', 'A', '2026-09-05', 14000, 'completed'),
    ('O5', 'B', '2026-09-10', 10000, 'completed'),
    ('O6', 'C', '2026-09-15',  6000, 'completed'),
    ('O7', 'C', '2026-09-20',  2000, 'cancelled'),
    ('O8', 'A', '2026-10-01',  9000, 'completed');

INSERT INTO refunds (refund_id, order_id, refund_date, refund_cents) VALUES
    ('R1', 'O1', '2026-08-12', 1000),
    ('R2', 'O4', '2026-09-08', 2000),
    ('R3', 'O4', '2026-10-02', 1000),
    ('R4', 'O5', '2026-09-12', 1000);

-- Integrity checks. Each must return zero rows.
SELECT 'duplicate customer' AS problem, customer_id AS id FROM customers GROUP BY customer_id HAVING COUNT(*) > 1
UNION ALL
SELECT 'duplicate order', order_id FROM orders GROUP BY order_id HAVING COUNT(*) > 1
UNION ALL
SELECT 'duplicate refund', refund_id FROM refunds GROUP BY refund_id HAVING COUNT(*) > 1
UNION ALL
SELECT 'order without customer', o.order_id FROM orders o
    LEFT JOIN customers c ON c.customer_id = o.customer_id WHERE c.customer_id IS NULL
UNION ALL
SELECT 'refund without order', r.refund_id FROM refunds r
    LEFT JOIN orders o ON o.order_id = r.order_id WHERE o.order_id IS NULL;
