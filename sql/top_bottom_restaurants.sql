-- ─────────────────────────────────────────────────────────────────────────────
-- top_bottom_restaurants.sql
-- Identify and compare top-10 and bottom-10 performers
-- Requires restaurant_kpis table to be populated first
-- ─────────────────────────────────────────────────────────────────────────────

-- ── Top 10 restaurants ────────────────────────────────────────────────────────

SELECT
    rank,
    restaurant_id,
    order_volume,
    ROUND(avg_rating, 2)            AS avg_rating,
    ROUND(refund_rate, 1)           AS refund_rate_pct,
    ROUND(delivery_time_avg, 1)     AS avg_delivery_min,
    ROUND(overall_score, 2)         AS overall_score,
    performance_band
FROM   restaurant_kpis
WHERE  rank IS NOT NULL
ORDER  BY rank ASC
LIMIT  10;


-- ── Bottom 10 restaurants ─────────────────────────────────────────────────────

SELECT
    rank,
    restaurant_id,
    order_volume,
    ROUND(avg_rating, 2)            AS avg_rating,
    ROUND(refund_rate, 1)           AS refund_rate_pct,
    ROUND(delivery_time_avg, 1)     AS avg_delivery_min,
    ROUND(overall_score, 2)         AS overall_score,
    performance_band
FROM   restaurant_kpis
WHERE  rank IS NOT NULL
ORDER  BY rank DESC
LIMIT  10;


-- ── KPI gap: top 10 vs bottom 10 average ─────────────────────────────────────

SELECT
    'Top 10'    AS group_label,
    ROUND(AVG(avg_rating), 2)           AS avg_rating,
    ROUND(AVG(refund_rate), 1)          AS avg_refund_rate,
    ROUND(AVG(delivery_time_avg), 1)    AS avg_delivery_min,
    ROUND(AVG(order_volume), 0)         AS avg_order_volume,
    ROUND(AVG(overall_score), 1)        AS avg_score
FROM restaurant_kpis WHERE rank <= 10

UNION ALL

SELECT
    'Bottom 10' AS group_label,
    ROUND(AVG(avg_rating), 2),
    ROUND(AVG(refund_rate), 1),
    ROUND(AVG(delivery_time_avg), 1),
    ROUND(AVG(order_volume), 0),
    ROUND(AVG(overall_score), 1)
FROM restaurant_kpis
WHERE rank = (SELECT MAX(rank) FROM restaurant_kpis) - 9
   OR rank >= (SELECT MAX(rank) FROM restaurant_kpis) - 9;
