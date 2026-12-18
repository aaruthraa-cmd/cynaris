"""
data_cleaning.py
────────────────
All cleaning steps for the three datasets.
Each function is pure: it accepts a DataFrame and returns a cleaned copy,
leaving the original untouched. The pipeline calls them in order.

Steps applied to transactions:
  1. Remove fully duplicate rows
  2. Deduplicate on order_id (keep first occurrence)
  3. Drop rows with null restaurant_id
  4. Parse order_date if not already datetime
  5. Clip delivery_time and rating to valid ranges
  6. Coerce numeric columns to correct types
  7. Add derived columns: order_week, order_year, week_label
"""

import pandas as pd
import numpy as np
from src.logger import get_logger

logger = get_logger(__name__)


# ── Transactions ─────────────────────────────────────────────────────────────

def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full cleaning pipeline for the sales transactions DataFrame.

    Returns a cleaned copy. Logs every action with counts.
    """
    original_shape = df.shape
    df = df.copy()
    logger.info(f"Cleaning transactions: starting shape {original_shape}")

    # Step 1: Remove fully duplicate rows
    full_dups = df.duplicated().sum()
    df = df.drop_duplicates()
    logger.info(f"  Step 1 — Removed {full_dups} fully duplicate rows")

    # Step 2: Deduplicate on order_id (keep first; duplicates may differ by status)
    oid_dups = df["order_id"].duplicated().sum()
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    logger.info(f"  Step 2 — Removed {oid_dups} duplicate order_id rows (kept first)")

    # Step 3: Drop rows with null restaurant_id
    null_rest = df["restaurant_id"].isnull().sum()
    df = df.dropna(subset=["restaurant_id"])
    logger.info(f"  Step 3 — Dropped {null_rest} rows with null restaurant_id")

    # Step 4: Ensure order_date is datetime
    if not pd.api.types.is_datetime64_any_dtype(df["order_date"]):
        df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
        invalid_dates = df["order_date"].isnull().sum()
        if invalid_dates:
            df = df.dropna(subset=["order_date"])
            logger.warning(f"  Step 4 — Dropped {invalid_dates} rows with unparseable dates")
    logger.info("  Step 4 — order_date dtype confirmed as datetime64")

    # Step 5: Clip customer_rating to [1.0, 5.0]
    if "customer_rating" in df.columns:
        before = df["customer_rating"].between(1.0, 5.0, inclusive="both").sum()
        df["customer_rating"] = df["customer_rating"].clip(lower=1.0, upper=5.0)
        logger.info("  Step 5 — customer_rating clipped to [1.0, 5.0]")

    # Step 6: Clip delivery_time to sensible range [0, 300] minutes
    if "delivery_time_minutes" in df.columns:
        extreme = (df["delivery_time_minutes"] > 300).sum()
        df["delivery_time_minutes"] = df["delivery_time_minutes"].clip(lower=0, upper=300)
        if extreme:
            logger.warning(f"  Step 6 — Clipped {extreme} extreme delivery times (> 300 min)")
        else:
            logger.info("  Step 6 — delivery_time_minutes range OK")

    # Step 7: Coerce numeric columns
    numeric_cols = [
        "quantity", "unit_price", "discount_percent", "discount_amount",
        "gross_amount", "net_amount", "refund_amount", "is_refunded",
        "preparation_time_minutes",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    logger.info("  Step 7 — Numeric columns coerced")

    # Step 8: Add time-based derived columns (used in weekly aggregation)
    df["order_week"]  = df["order_date"].dt.isocalendar().week.astype(int)
    df["order_year"]  = df["order_date"].dt.isocalendar().year.astype(int)
    df["week_label"]  = df["order_year"].astype(str) + "-W" + df["order_week"].astype(str).str.zfill(2)
    df["order_month"] = df["order_date"].dt.month
    df["order_day"]   = df["order_date"].dt.date
    logger.info("  Step 8 — Derived time columns added: order_week, order_year, week_label, order_month, order_day")

    final_shape = df.shape
    rows_removed = original_shape[0] - final_shape[0]
    logger.info(f"Transactions cleaning complete: {original_shape} → {final_shape} ({rows_removed} rows removed)")
    return df


# ── Products ──────────────────────────────────────────────────────────────────

def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleaning pipeline for the product catalogue.

    Steps:
      1. Remove fully duplicate rows
      2. Fill null spice_level with 'None'
      3. Coerce price / calories to numeric
      4. Mark items with price ≤ 0 as suspicious
    """
    df = df.copy()
    logger.info(f"Cleaning products: starting shape {df.shape}")

    dups = df.duplicated().sum()
    df = df.drop_duplicates()
    logger.info(f"  Step 1 — Removed {dups} duplicate rows")

    if "spice_level" in df.columns:
        filled = df["spice_level"].isnull().sum()
        df["spice_level"] = df["spice_level"].fillna("None")
        logger.info(f"  Step 2 — Filled {filled} null spice_level values with 'None'")

    for col in ["price", "calories", "discount_percent", "preparation_time_min"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    logger.info("  Step 3 — Numeric columns coerced")

    if "price" in df.columns:
        suspicious = (df["price"] <= 0).sum()
        if suspicious:
            logger.warning(f"  Step 4 — {suspicious} products have price ≤ 0 — flagged but retained")
            df["price_suspect"] = df["price"] <= 0
    logger.info(f"Products cleaning complete: {df.shape}")
    return df


# ── Customers ─────────────────────────────────────────────────────────────────

def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleaning pipeline for customer profiles.

    Steps:
      1. Remove fully duplicate rows
      2. Clip age to [18, 100]
      3. Ensure registration_date is datetime
      4. Standardise gender values
    """
    df = df.copy()
    logger.info(f"Cleaning customers: starting shape {df.shape}")

    dups = df.duplicated().sum()
    df = df.drop_duplicates()
    logger.info(f"  Step 1 — Removed {dups} duplicate rows")

    if "age" in df.columns:
        df["age"] = pd.to_numeric(df["age"], errors="coerce").clip(lower=18, upper=100)
        logger.info("  Step 2 — age clipped to [18, 100]")

    if "registration_date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["registration_date"]):
        df["registration_date"] = pd.to_datetime(df["registration_date"], errors="coerce")
        logger.info("  Step 3 — registration_date parsed as datetime")

    if "gender" in df.columns:
        df["gender"] = df["gender"].str.strip().str.title()
        logger.info("  Step 4 — gender standardised")

    logger.info(f"Customers cleaning complete: {df.shape}")
    return df


# ── Full pipeline ─────────────────────────────────────────────────────────────

def run_cleaning_pipeline(
    transactions: pd.DataFrame,
    products: pd.DataFrame,
    customers: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Run all three cleaning functions and return cleaned DataFrames.
    """
    logger.info("=" * 60)
    logger.info("Running data cleaning pipeline")
    logger.info("=" * 60)
    clean_trans = clean_transactions(transactions)
    clean_prod = clean_products(products)
    clean_cust = clean_customers(customers)
    logger.info("Data cleaning pipeline complete.")
    return clean_trans, clean_prod, clean_cust
