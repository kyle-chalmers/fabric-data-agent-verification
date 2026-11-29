-- Example queries for round B1b of the agent configuration. Each one is pasted into
-- the agent's example queries with the question above it. Neither returns a held-out
-- answer: the first covers the tuning questions, the second is an August breakdown.

-- Question: What was net revenue by order month?
WITH refund_per_order AS (
    SELECT order_id, SUM(refund_cents) AS refund_cents
    FROM refunds
    WHERE refund_date <= '2026-10-15'
    GROUP BY order_id
)
SELECT
    YEAR(o.order_date) AS order_year,
    MONTH(o.order_date) AS order_month,
    SUM(o.gross_cents - COALESCE(r.refund_cents, 0)) / 100.0 AS net_revenue_usd
FROM orders o
LEFT JOIN refund_per_order r ON r.order_id = o.order_id
WHERE o.status = 'completed'
GROUP BY YEAR(o.order_date), MONTH(o.order_date)
ORDER BY order_year, order_month;

-- Question: What was net revenue per customer for orders placed in August 2026?
WITH refund_per_order AS (
    SELECT order_id, SUM(refund_cents) AS refund_cents
    FROM refunds
    WHERE refund_date <= '2026-10-15'
    GROUP BY order_id
)
SELECT
    c.customer_name,
    SUM(o.gross_cents - COALESCE(r.refund_cents, 0)) / 100.0 AS net_revenue_usd
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN refund_per_order r ON r.order_id = o.order_id
WHERE o.status = 'completed'
  AND o.order_date >= '2026-08-01' AND o.order_date < '2026-09-01'
GROUP BY c.customer_name
ORDER BY net_revenue_usd DESC;
