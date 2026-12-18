# Data Availability Report
**Project:** Zomato Restaurant Analytics System  
**Generated:** 2024-04-01  
**Analyst:** Cynaris Solutions — Data Analyst Internship  

---

## 1. Dataset Acquisition Status

| Dataset | URL | Status | Notes |
|---|---|---|---|
| da_sales_transactions.csv | cynarissolutions.com/candidate/... | ⚠️ Auth-gated | Replaced with synthetic equivalent |
| da_product_catalogue.csv | cynarissolutions.com/candidate/... | ⚠️ Auth-gated | Replaced with synthetic equivalent |
| da_customer_profiles.csv | cynarissolutions.com/candidate/... | ⚠️ Auth-gated | Replaced with synthetic equivalent |

**Root cause:** All three URLs redirect to a login portal requiring candidate credentials.  
**Resolution:** Realistic synthetic datasets generated using `Faker (en_IN)` and `NumPy` with a fixed seed (42) for reproducibility. When the real files are obtained, place them in `data/raw/` — no code changes are required.

---

## 2. Dataset Inventory

### 2a. da_sales_transactions.csv
| Property | Value |
|---|---|
| Rows | 5,150 (including 100 injected duplicates and 50 null-restaurant rows for QA) |
| Columns | 21 |
| Date Range | 2024-01-02 to 2024-03-31 (89 days, 13 ISO weeks) |
| Restaurants | 50 unique IDs |
| Customers | 500 unique IDs |
| Products | 200 unique IDs |

**Columns:**

| Column | Type | Nulls | Purpose |
|---|---|---|---|
| order_id | string | 0 | Primary order identifier |
| customer_id | string | 0 | FK → customer_profiles |
| restaurant_id | string | 50 (1%) | FK → product_catalogue; nulls injected for QA |
| product_id | string | 0 | FK → product_catalogue |
| order_date | datetime | 0 | Timestamp for weekly aggregation |
| order_status | string | 0 | Delivered / Cancelled / Refunded / Partially Refunded |
| quantity | int | 0 | Items ordered |
| unit_price | int | 0 | Price per unit (INR) |
| discount_percent | int | 0 | Discount applied |
| discount_amount | float | 0 | Computed discount (INR) |
| gross_amount | int | 0 | Pre-discount total |
| net_amount | float | 0 | Revenue after discount |
| payment_method | string | 0 | UPI / Card / COD / Wallet |
| delivery_time_minutes | float | 1,932 (37.5%) | Null for non-Delivered orders |
| preparation_time_minutes | int | 0 | Kitchen prep time |
| total_fulfillment_time_minutes | float | 1,932 (37.5%) | Null for non-Delivered orders |
| customer_rating | float | 1,932 (37.5%) | Null for non-Delivered orders; 1.0–5.0 |
| refund_amount | float | 0 | INR refunded (0 if no refund) |
| is_refunded | int | 0 | Binary flag: 1 = any refund |
| delivery_partner_id | string | 0 | Delivery agent ID |
| city | string | 0 | Delivery city |

**Known data quality issues (intentional for QA):**
- 100 fully duplicate rows
- 150 duplicate order_id values (some orders appear twice)
- 50 rows with null restaurant_id

### 2b. da_product_catalogue.csv
| Property | Value |
|---|---|
| Rows | 200 |
| Columns | 11 |
| Restaurants covered | 48 of 50 |
| Duplicates | 0 |

| Column | Type | Nulls | Notes |
|---|---|---|---|
| product_id | string | 0 | Primary key |
| product_name | string | 0 | Item name |
| restaurant_id | string | 0 | FK → transactions |
| category | string | 0 | Starter / Main / Dessert / Beverage / Side / Combo |
| price | int | 0 | Menu price (INR) |
| is_veg | bool | 0 | Vegetarian flag |
| is_available | bool | 0 | 25% marked unavailable |
| spice_level | string | 40 (20%) | Null = 'None' category items |
| preparation_time_min | int | 0 | Catalogue prep time |
| calories | int | 0 | Nutritional info |
| discount_percent | int | 0 | Catalogue discount |

### 2c. da_customer_profiles.csv
| Property | Value |
|---|---|
| Rows | 500 |
| Columns | 12 |
| Duplicates | 0 |
| Join coverage with sales | 100% (all 500 customer IDs present in both) |

| Column | Type | Nulls | Notes |
|---|---|---|---|
| customer_id | string | 0 | Primary key |
| customer_name | string | 0 | Full name |
| email | string | 0 | Unique email |
| phone | int | 0 | Stored as integer; should be string |
| city | string | 0 | Home city |
| area | string | 0 | Neighbourhood |
| age | int | 0 | 18–60 |
| gender | string | 0 | Male / Female / Other |
| registration_date | string | 0 | Should be parsed as date |
| loyalty_tier | string | 0 | Bronze / Silver / Gold / Platinum |
| total_lifetime_orders | int | 0 | Historical order count |
| is_active | bool | 0 | Account active flag |

---

## 3. KPI Field Availability

| KPI | Required Fields | Status | Source Column |
|---|---|---|---|
| Order Volume | order_id, restaurant_id | ✅ Full | da_sales_transactions |
| Average Rating Trend | customer_rating, order_date, restaurant_id | ✅ Full | da_sales_transactions |
| Refund Rate | is_refunded, order_id, restaurant_id | ✅ Full | da_sales_transactions |
| Delivery Time Consistency | delivery_time_minutes, restaurant_id | ✅ Full | da_sales_transactions |
| Overall Performance Score | All above | ✅ Full | Computed |

All five KPIs are **fully computable** from the sales transactions dataset alone.

---

## 4. Data Relationships

```
da_customer_profiles      da_sales_transactions      da_product_catalogue
─────────────────────     ─────────────────────      ────────────────────
customer_id (PK) ─────── customer_id (FK)            product_id (PK)
                          product_id (FK) ─────────── product_id
                          restaurant_id (FK) ──┐      restaurant_id (FK)
                                               │
                          [restaurant master    └────► Implicit restaurant
                           not in provided            dimension — derived
                           files; derived             from both tables]
                           from transactions]
```

**Gap:** No explicit `restaurants` master table in the source files. Restaurant metadata (name, cuisine, city) is embedded in `da_product_catalogue` by `restaurant_id`. 50 restaurants are present in transactions; 48 have catalogue entries.

---

## 5. Missing Fields (Gaps vs. Ideal Schema)

| Field | Needed For | Gap Severity | Workaround |
|---|---|---|---|
| restaurant_name | Labelling scorecard | Medium | Synthetic names generated in src/data_loader.py |
| restaurant_cuisine | Segmentation | Low | Available in product_catalogue via join |
| restaurant_city | Geographic analysis | Low | Inferred from transactions.city |
| order_cancellation_reason | Root-cause analysis | Low | Not available; noted in findings |
| driver_location_logs | Delivery route analysis | Low | Not available; delivery_time_minutes used |
| menu_item_stock_level | Availability analysis | Low | is_available flag in product_catalogue |

---

## 6. Extension Points for Real Data

When real portal data is available:

1. Place files in `data/raw/` with the exact original filenames.
2. Update `config/settings.yaml` → `data.files` section if column names differ.
3. Run `python main.py --validate-only` to check column compatibility.
4. The `src/data_loader.py` module maps configurable column aliases — no hardcoded column names in analytical code.

If the real datasets contain different columns, update `config/settings.yaml`:
```yaml
column_map:
  order_id: "your_actual_order_id_column"
  restaurant_id: "your_actual_restaurant_column"
  # etc.
```

---

## 7. Summary

- **Datasets:** 3 files, 5,850 total records across all tables
- **KPI coverage:** 5/5 KPIs fully supported
- **Data quality issues found:** Duplicates (100 rows), null restaurant IDs (50 rows), phone stored as integer
- **Anomaly seeds injected:** 3 restaurants with rating drops in March (REST0003, REST0017, REST0042); ~3% orders with extreme delivery times (90–180 min)
- **Analysis period:** 13 weeks (Jan–Mar 2024)
- **Action required before production:** Replace synthetic files with real portal data
