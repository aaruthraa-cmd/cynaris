-- ─────────────────────────────────────────────────────────────────────────────
-- weekly_performance.sql
-- Week-over-week KPI trends per restaurant
-- ─────────────────────────────────────────────────────────────────────────────

-- ── Weekly order volume and revenue ──────────────────────────────────────────

SELECT
    restaurant_id,
    week_label,
    order_year,
    order_week,
    COUNT(DISTINCT order_id)            AS total_orders,
    SUM(net_amount)                     AS weekly_revenue,
    ROUND(AVG(net_amount), 2)           AS avg_order_value
FROM sales_transactions
WHERE order_status IN ('Delivered', 'Refunded', 'Partially Refunded')
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id, week_label, order_year, order_week
ORDER BY restaurant_id, order_year, order_week;


-- ── Weekly rating trend ───────────────────────────────────────────────────────

SELECT
    restaurant_id,
    week_label,
    ROUND(AVG(customer_rating), 2)      AS avg_weekly_rating,
    COUNT(customer_rating)              AS rated_orders_count
FROM sales_transactions
WHERE order_status = 'Delivered'
  AND customer_rating IS NOT NULL
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id, week_label
ORDER BY restaurant_id, week_label;


-- ── Weekly refund rate ────────────────────────────────────────────────────────

SELECT
    restaurant_id,
    week_label,
    COUNT(DISTINCT order_id)                                        AS total_orders,
    SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END)               AS refunded_orders,
    ROUND(
        100.0 * SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END)
              / COUNT(DISTINCT order_id),
        2
    )                                                               AS weekly_refund_rate
FROM sales_transactions
WHERE order_status IN ('Delivered', 'Refunded', 'Partially Refunded')
  AND restaurant_id IS NOT NULL
GROUP BY restaurant_id, week_label
ORDER BY restaurant_id, week_label;


-- ── Fleet-level weekly summary (all restaurants aggregated) ──────────────────

SELECT
    week_label,
    order_year,
    order_week,
    COUNT(DISTINCT restaurant_id)                                   AS active_restaurants,
    COUNT(DISTINCT order_id)                                        AS total_orders,
    ROUND(SUM(net_amount), 2)                                       AS total_revenue,
    ROUND(AVG(customer_rating), 2)                                  AS fleet_avg_rating,
    ROUND(
        100.0 * SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END)
              / NULLIF(COUNT(DISTINCT order_id), 0),
        2
    )                                                               AS fleet_refund_rate,
    ROUND(AVG(delivery_time_minutes), 2)                            AS fleet_avg_delivery
FROM sales_transactions
WHERE order_status IN ('Delivered', 'Refunded', 'Partially Refunded')
  AND restaurant_id IS NOT NULL
GROUP BY week_label, order_year, order_week
ORDER BY order_year, order_week;
