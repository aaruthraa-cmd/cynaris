-- ─────────────────────────────────────────────────────────────────────────────
-- restaurant_kpis.sql
-- Core KPI queries for the restaurant performance scorecard
-- ─────────────────────────────────────────────────────────────────────────────

-- ── KPI A: Order Volume ────────────────────────────────────────────────────────
-- Count of distinct valid orders (Delivered + Refunded + Partially Refunded)
-- Cancelled orders are excluded from performance metrics.

SELECT
    restaurant_id,
    COUNT(DISTINCT order_id)                        AS order_volume,
    SUM(net_amount)                                 AS total_revenue,
    ROUND(AVG(net_amount), 2)                       AS avg_order_value
FROM sales_transactions
WHERE order_status IN ('Delivered', 'Refunded', 'Partially Refunded')
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id
ORDER BY order_volume DESC;


-- ── KPI B: Average Rating (Delivered orders only) ─────────────────────────────

SELECT
    restaurant_id,
    ROUND(AVG(customer_rating), 2)                  AS avg_rating,
    COUNT(customer_rating)                          AS rated_orders,
    ROUND(MIN(customer_rating), 1)                  AS min_rating,
    ROUND(MAX(customer_rating), 1)                  AS max_rating
FROM sales_transactions
WHERE order_status = 'Delivered'
  AND customer_rating IS NOT NULL
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id
ORDER BY avg_rating DESC;


-- ── KPI C: Refund Rate ────────────────────────────────────────────────────────

SELECT
    restaurant_id,
    COUNT(DISTINCT order_id)                            AS valid_orders,
    SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END)   AS refunded_orders,
    ROUND(
        100.0 * SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END)
              / COUNT(DISTINCT order_id),
        2
    )                                                   AS refund_rate_pct,
    ROUND(SUM(refund_amount), 2)                        AS total_refund_amount
FROM sales_transactions
WHERE order_status IN ('Delivered', 'Refunded', 'Partially Refunded')
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id
ORDER BY refund_rate_pct DESC;


-- ── KPI D & E: Delivery Time Consistency ─────────────────────────────────────

SELECT
    restaurant_id,
    COUNT(delivery_time_minutes)                            AS delivered_orders,
    ROUND(AVG(delivery_time_minutes), 2)                    AS avg_delivery_minutes,
    -- SQLite does not have a native STDDEV; approximate with variance formula
    ROUND(
        SQRT(
            AVG(delivery_time_minutes * delivery_time_minutes)
            - AVG(delivery_time_minutes) * AVG(delivery_time_minutes)
        ),
        2
    )                                                       AS delivery_std_dev,
    ROUND(MIN(delivery_time_minutes), 0)                    AS min_delivery,
    ROUND(MAX(delivery_time_minutes), 0)                    AS max_delivery,
    ROUND(
        AVG(delivery_time_minutes)
        + 2 * SQRT(
            AVG(delivery_time_minutes * delivery_time_minutes)
            - AVG(delivery_time_minutes) * AVG(delivery_time_minutes)
        ),
        0
    )                                                       AS p95_approx_delivery
FROM sales_transactions
WHERE order_status = 'Delivered'
  AND delivery_time_minutes IS NOT NULL
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id
ORDER BY avg_delivery_minutes ASC;


-- ── Full KPI Summary (single query) ──────────────────────────────────────────

SELECT
    v.restaurant_id,
    v.order_volume,
    ROUND(v.total_revenue, 2)           AS total_revenue,
    d.avg_rating,
    d.rated_orders,
    r.refund_rate_pct                   AS refund_rate,
    dt.avg_delivery_minutes             AS delivery_time_avg,
    dt.delivery_std_dev                 AS delivery_time_std
FROM (
    SELECT restaurant_id,
           COUNT(DISTINCT order_id) AS order_volume,
           SUM(net_amount) AS total_revenue
    FROM   sales_transactions
    WHERE  order_status IN ('Delivered','Refunded','Partially Refunded')
      AND  restaurant_id IS NOT NULL
    GROUP  BY restaurant_id
) v
LEFT JOIN (
    SELECT restaurant_id, ROUND(AVG(customer_rating),2) AS avg_rating, COUNT(customer_rating) AS rated_orders
    FROM   sales_transactions
    WHERE  order_status = 'Delivered' AND customer_rating IS NOT NULL
    GROUP  BY restaurant_id
) d ON v.restaurant_id = d.restaurant_id
LEFT JOIN (
    SELECT restaurant_id,
           ROUND(100.0 * SUM(CASE WHEN is_refunded=1 THEN 1 ELSE 0 END) / COUNT(DISTINCT order_id), 2) AS refund_rate_pct
    FROM   sales_transactions
    WHERE  order_status IN ('Delivered','Refunded','Partially Refunded')
    GROUP  BY restaurant_id
) r ON v.restaurant_id = r.restaurant_id
LEFT JOIN (
    SELECT restaurant_id,
           ROUND(AVG(delivery_time_minutes),2) AS avg_delivery_minutes,
           ROUND(SQRT(AVG(delivery_time_minutes*delivery_time_minutes) - AVG(delivery_time_minutes)*AVG(delivery_time_minutes)),2) AS delivery_std_dev
    FROM   sales_transactions
    WHERE  order_status = 'Delivered' AND delivery_time_minutes IS NOT NULL
    GROUP  BY restaurant_id
) dt ON v.restaurant_id = dt.restaurant_id
ORDER BY v.order_volume DESC;
