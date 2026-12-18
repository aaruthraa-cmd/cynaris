-- ─────────────────────────────────────────────────────────────────────────────
-- schema.sql
-- SQLite schema for the Zomato Restaurant Analytics System
-- Run via: sqlite3 data/processed/analytics.db < sql/schema.sql
-- ─────────────────────────────────────────────────────────────────────────────

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ── Raw tables (mirror of CSV files) ─────────────────────────────────────────

CREATE TABLE IF NOT EXISTS sales_transactions (
    order_id                        TEXT        NOT NULL,
    customer_id                     TEXT        NOT NULL,
    restaurant_id                   TEXT,
    product_id                      TEXT        NOT NULL,
    order_date                      DATETIME    NOT NULL,
    order_status                    TEXT        NOT NULL CHECK (order_status IN ('Delivered','Cancelled','Refunded','Partially Refunded')),
    quantity                        INTEGER     NOT NULL CHECK (quantity > 0),
    unit_price                      REAL        NOT NULL CHECK (unit_price > 0),
    discount_percent                REAL        DEFAULT 0,
    discount_amount                 REAL        DEFAULT 0,
    gross_amount                    REAL        NOT NULL,
    net_amount                      REAL        NOT NULL,
    payment_method                  TEXT,
    delivery_time_minutes           REAL,       -- NULL for non-Delivered orders
    preparation_time_minutes        REAL,
    total_fulfillment_time_minutes  REAL,
    customer_rating                 REAL        CHECK (customer_rating BETWEEN 1 AND 5 OR customer_rating IS NULL),
    refund_amount                   REAL        DEFAULT 0,
    is_refunded                     INTEGER     DEFAULT 0 CHECK (is_refunded IN (0, 1)),
    delivery_partner_id             TEXT,
    city                            TEXT,
    order_week                      INTEGER,
    order_year                      INTEGER,
    week_label                      TEXT
);

CREATE TABLE IF NOT EXISTS product_catalogue (
    product_id              TEXT    PRIMARY KEY,
    product_name            TEXT    NOT NULL,
    restaurant_id           TEXT,
    category                TEXT,
    price                   REAL    CHECK (price > 0),
    is_veg                  INTEGER CHECK (is_veg IN (0, 1)),
    is_available            INTEGER CHECK (is_available IN (0, 1)),
    spice_level             TEXT,
    preparation_time_min    INTEGER,
    calories                REAL,
    discount_percent        REAL
);

CREATE TABLE IF NOT EXISTS customer_profiles (
    customer_id             TEXT    PRIMARY KEY,
    customer_name           TEXT,
    email                   TEXT,
    phone                   TEXT,
    city                    TEXT,
    area                    TEXT,
    age                     INTEGER CHECK (age BETWEEN 18 AND 100),
    gender                  TEXT,
    registration_date       DATE,
    loyalty_tier            TEXT    CHECK (loyalty_tier IN ('Bronze','Silver','Gold','Platinum')),
    total_lifetime_orders   INTEGER,
    is_active               INTEGER CHECK (is_active IN (0, 1))
);

-- ── Derived / analytical tables ───────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS restaurant_master (
    restaurant_id       TEXT    PRIMARY KEY,
    restaurant_name     TEXT,
    primary_city        TEXT,
    cuisine_type        TEXT,
    menu_items          INTEGER,
    avg_menu_price      REAL
);

CREATE TABLE IF NOT EXISTS restaurant_kpis (
    restaurant_id           TEXT    PRIMARY KEY,
    order_volume            INTEGER,
    delivered_orders        INTEGER,
    refunded_orders         INTEGER,
    total_revenue           REAL,
    avg_order_value         REAL,
    avg_rating              REAL,
    delivery_time_avg       REAL,
    delivery_time_std       REAL,
    refund_rate             REAL,
    overall_score           REAL,
    performance_band        TEXT,
    rank                    INTEGER
);

CREATE TABLE IF NOT EXISTS weekly_kpis (
    restaurant_id       TEXT    NOT NULL,
    week_label          TEXT    NOT NULL,
    order_year          INTEGER,
    order_week          INTEGER,
    total_orders        INTEGER,
    delivered_orders    INTEGER,
    refunded_orders     INTEGER,
    total_revenue       REAL,
    avg_rating          REAL,
    delivery_time_avg   REAL,
    delivery_time_std   REAL,
    refund_rate         REAL,
    rating_wow_change   REAL,
    PRIMARY KEY (restaurant_id, week_label)
);

-- ── Indexes for performance ───────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_trans_restaurant  ON sales_transactions(restaurant_id);
CREATE INDEX IF NOT EXISTS idx_trans_customer    ON sales_transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_trans_date        ON sales_transactions(order_date);
CREATE INDEX IF NOT EXISTS idx_trans_status      ON sales_transactions(order_status);
CREATE INDEX IF NOT EXISTS idx_trans_week        ON sales_transactions(week_label);
CREATE INDEX IF NOT EXISTS idx_prod_restaurant   ON product_catalogue(restaurant_id);
