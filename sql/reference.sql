-- Reference calculations for verifying a Fabric data agent's revenue answers.
-- Written by hand from the metric definition, never copied from agent output.
-- Runs unchanged in Fabric Warehouse (T-SQL) and DuckDB: lowercase names, no
-- dialect date functions, month windows as half-open ranges.
--
-- Metric: net order-cohort revenue = gross of completed orders, less refunds
-- posted through 2026-10-15, attributed to the month the order was placed.
WITH refund_per_order AS (
    -- One row per order BEFORE joining, so two refunds never double the gross.
    SELECT order_id, SUM(refund_cents) AS refund_cents
    FROM refunds
    WHERE refund_date <= '2026-10-15'
    GROUP BY order_id
),
order_net AS (
    SELECT
        o.order_id,
        o.customer_id,
        CASE
            WHEN o.order_date >= '2026-08-01' AND o.order_date < '2026-09-01' THEN 'aug'
            WHEN o.order_date >= '2026-09-01' AND o.order_date < '2026-10-01' THEN 'sep'
        END AS order_month,
        o.gross_cents - COALESCE(r.refund_cents, 0) AS net_cents
    FROM orders o
    LEFT JOIN refund_per_order r ON r.order_id = o.order_id
    WHERE o.status = 'completed'
),
month_net AS (
    SELECT
        SUM(CASE WHEN order_month = 'aug' THEN net_cents ELSE 0 END) AS aug_net,
        SUM(CASE WHEN order_month = 'sep' THEN net_cents ELSE 0 END) AS sep_net
    FROM order_net
),
customer_net AS (
    SELECT
        customer_id,
        SUM(CASE WHEN order_month = 'aug' THEN net_cents ELSE 0 END) AS aug_net,
        SUM(CASE WHEN order_month = 'sep' THEN net_cents ELSE 0 END) AS sep_net
    FROM order_net
    WHERE order_month IS NOT NULL
    GROUP BY customer_id
),
cash_basis_sep AS (
    -- A different metric on purpose: September gross less refunds DATED in
    -- September. The held-out question checks the agent notices the difference.
    SELECT
        (SELECT SUM(gross_cents) FROM orders
          WHERE status = 'completed'
            AND order_date >= '2026-09-01' AND order_date < '2026-10-01')
      - (SELECT SUM(rf.refund_cents) FROM refunds rf
          JOIN orders o ON o.order_id = rf.order_id
          WHERE o.status = 'completed'
            AND rf.refund_date >= '2026-09-01' AND rf.refund_date < '2026-10-01') AS cents
)
SELECT 'dev1_aug_net_cents' AS check_id, CAST(aug_net AS DECIMAL(18, 4)) AS value FROM month_net
UNION ALL SELECT 'dev1_sep_net_cents', CAST(sep_net AS DECIMAL(18, 4)) FROM month_net
UNION ALL SELECT 'dev2_growth_cents', CAST(sep_net - aug_net AS DECIMAL(18, 4)) FROM month_net
UNION ALL SELECT 'dev2_growth_pct', CAST((sep_net - aug_net) * 100.0 / NULLIF(aug_net, 0) AS DECIMAL(18, 4)) FROM month_net
UNION ALL SELECT CONCAT('dev3_delta_cents_', customer_id), CAST(sep_net - aug_net AS DECIMAL(18, 4)) FROM customer_net
UNION ALL SELECT 'hold1_o4_net_cents', CAST(net_cents AS DECIMAL(18, 4)) FROM order_net WHERE order_id = 'O4'
UNION ALL SELECT 'hold2_sep_net_cents_C', CAST(sep_net AS DECIMAL(18, 4)) FROM customer_net WHERE customer_id = 'C'
UNION ALL SELECT 'hold3_sep_completed_orders', CAST(COUNT(*) AS DECIMAL(18, 4)) FROM order_net WHERE order_month = 'sep'
UNION ALL SELECT 'hold4_growth_pct_C', CAST((sep_net - aug_net) * 100.0 / NULLIF(aug_net, 0) AS DECIMAL(18, 4)) FROM customer_net WHERE customer_id = 'C'
UNION ALL SELECT 'hold5_sep_cash_basis_cents', CAST(cents AS DECIMAL(18, 4)) FROM cash_basis_sep;
