-- ─────────────────────────────────────────────────────────────────────────────
-- data_quality_checks.sql
-- Automated data quality assertions for the pipeline
-- Each query returns rows only when a problem is found (zero rows = pass)
-- ─────────────────────────────────────────────────────────────────────────────

-- QC1: Duplicate order IDs
SELECT 'QC1 - Duplicate order_id' AS check_name,
       order_id, COUNT(*) AS occurrence_count
FROM   sales_transactions
GROUP  BY order_id
HAVING COUNT(*) > 1;

-- QC2: Null restaurant_id
SELECT 'QC2 - Null restaurant_id' AS check_name,
       COUNT(*) AS null_count
FROM   sales_transactions
WHERE  restaurant_id IS NULL
HAVING COUNT(*) > 0;

-- QC3: Ratings outside valid range
SELECT 'QC3 - Invalid customer_rating' AS check_name,
       order_id, customer_rating
FROM   sales_transactions
WHERE  customer_rating IS NOT NULL
  AND  (customer_rating < 1.0 OR customer_rating > 5.0);

-- QC4: Negative net_amount
SELECT 'QC4 - Negative net_amount' AS check_name,
       order_id, net_amount
FROM   sales_transactions
WHERE  net_amount < 0;

-- QC5: Delivery time for non-delivered orders (should be NULL)
SELECT 'QC5 - Delivery time on non-delivered order' AS check_name,
       order_id, order_status, delivery_time_minutes
FROM   sales_transactions
WHERE  order_status != 'Delivered'
  AND  delivery_time_minutes IS NOT NULL;

-- QC6: Orders from customers not in profile table
SELECT 'QC6 - Orphan customer_id in transactions' AS check_name,
       t.order_id, t.customer_id
FROM   sales_transactions t
LEFT   JOIN customer_profiles c ON t.customer_id = c.customer_id
WHERE  c.customer_id IS NULL
LIMIT  20;

-- QC7: Duplicate product IDs in catalogue
SELECT 'QC7 - Duplicate product_id' AS check_name,
       product_id, COUNT(*) AS cnt
FROM   product_catalogue
GROUP  BY product_id
HAVING COUNT(*) > 1;

-- QC8: Products with zero or negative price
SELECT 'QC8 - Invalid product price' AS check_name,
       product_id, product_name, price
FROM   product_catalogue
WHERE  price <= 0;

-- QC9: Duplicate customer IDs
SELECT 'QC9 - Duplicate customer_id' AS check_name,
       customer_id, COUNT(*) AS cnt
FROM   customer_profiles
GROUP  BY customer_id
HAVING COUNT(*) > 1;

-- QC10: Extreme delivery times (> 180 min)
SELECT 'QC10 - Extreme delivery time' AS check_name,
       order_id, restaurant_id, delivery_time_minutes
FROM   sales_transactions
WHERE  delivery_time_minutes > 180
ORDER  BY delivery_time_minutes DESC
LIMIT  20;
