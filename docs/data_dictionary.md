# Data Dictionary

## da_sales_transactions.csv

| Column | Type | Description | Constraints |
|---|---|---|---|
| order_id | TEXT | Primary order identifier | NOT NULL, should be unique after cleaning |
| customer_id | TEXT | FK → customer_profiles | NOT NULL |
| restaurant_id | TEXT | FK → product_catalogue | NOT NULL (cleaned) |
| product_id | TEXT | FK → product_catalogue | NOT NULL |
| order_date | DATETIME | Timestamp of order placement | NOT NULL, format YYYY-MM-DD HH:MM:SS |
| order_status | TEXT | Order terminal state | 'Delivered' / 'Refunded' / 'Partially Refunded' / 'Cancelled' |
| quantity | INTEGER | Items ordered | > 0 |
| unit_price | REAL | Price per item (INR) | > 0 |
| discount_percent | REAL | Discount applied (%) | 0–100 |
| discount_amount | REAL | Computed discount (INR) | ≥ 0 |
| gross_amount | REAL | Pre-discount total (INR) | > 0 |
| net_amount | REAL | Post-discount total (INR) | ≥ 0 |
| payment_method | TEXT | Payment channel | 'UPI' / 'Credit Card' / 'Debit Card' / 'Cash on Delivery' / 'Wallet' |
| delivery_time_minutes | REAL | Minutes from order to delivery | NULL if not Delivered |
| preparation_time_minutes | REAL | Kitchen prep time | ≥ 0 |
| total_fulfillment_time_minutes | REAL | Prep + delivery total | NULL if not Delivered |
| customer_rating | REAL | 1.0 (worst) to 5.0 (best) | NULL if not Delivered |
| refund_amount | REAL | INR refunded (0 if no refund) | ≥ 0 |
| is_refunded | INTEGER | Binary flag | 0 or 1 |
| delivery_partner_id | TEXT | Delivery agent identifier | Assigned at dispatch |
| city | TEXT | Delivery city | 'Mumbai' / 'Delhi' / 'Bengaluru' / 'Hyderabad' / 'Chennai' |

### Derived columns (added during cleaning):

| Column | Type | Description |
|---|---|---|
| order_week | INTEGER | ISO week number |
| order_year | INTEGER | ISO year |
| week_label | TEXT | Format: YYYY-WNN (e.g. 2024-W03) |
| order_month | INTEGER | Month extracted from order_date |
| order_day | DATE | Date portion of order_date |

---

## da_product_catalogue.csv

| Column | Type | Description | Constraints |
|---|---|---|---|
| product_id | TEXT | Primary key | NOT NULL, unique |
| product_name | TEXT | Display name | NOT NULL |
| restaurant_id | TEXT | FK → transactions | NOT NULL |
| category | TEXT | 'Starter' / 'Main Course' / 'Dessert' / 'Beverage' / 'Side Dish' / 'Combo Meal' | |
| price | REAL | Menu price (INR) | > 0 |
| is_veg | BOOLEAN | Vegetarian flag | True / False |
| is_available | BOOLEAN | Stocking status | True / False |
| spice_level | TEXT | 'None' / 'Mild' / 'Medium' / 'Spicy' / 'Extra Spicy' | NULL filled with 'None' |
| preparation_time_min | INTEGER | Expected cook time | ≥ 0 |
| calories | REAL | Nutritional info | ≥ 0 |
| discount_percent | REAL | Catalogue discount | 0–100 |

---

## da_customer_profiles.csv

| Column | Type | Description | Constraints |
|---|---|---|---|
| customer_id | TEXT | Primary key | NOT NULL, unique |
| customer_name | TEXT | Full name | NOT NULL |
| email | TEXT | Email address | NOT NULL, unique |
| phone | TEXT | Stored as string | NOT NULL |
| city | TEXT | Home city | 'Mumbai' / 'Delhi' / 'Bengaluru' / 'Hyderabad' / 'Chennai' |
| area | TEXT | Neighbourhood | |
| age | INTEGER | 18–100 | Clipped after cleaning |
| gender | TEXT | 'Male' / 'Female' / 'Other' | Standardised (title case) |
| registration_date | DATE | Sign-up date | YYYY-MM-DD |
| loyalty_tier | TEXT | 'Bronze' / 'Silver' / 'Gold' / 'Platinum' | |
| total_lifetime_orders | INTEGER | Historical order count | ≥ 0 |
| is_active | BOOLEAN | Account status | True / False |

---

## Derived: restaurant_master (built from transactions + products)

| Column | Type | Description |
|---|---|---|
| restaurant_id | TEXT | Primary key |
| restaurant_name | TEXT | Generated name: "Restaurant 0001" |
| primary_city | TEXT | Most frequent city from transactions |
| cuisine_type | TEXT | Mode of product category |
| menu_items | INTEGER | Count of products in catalogue |
| avg_menu_price | REAL | Mean price of products |
