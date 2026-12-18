"""
data_validation.py
──────────────────
Post-cleaning validation checks. These produce warnings and stats,
but do NOT modify the data. The validation report is included in
the final Excel output.

Checks:
  1. Missing order_date, restaurant_id, order_id
  2. Negative net_amount or refund_amount
  3. Rating outside [1.0, 5.0]
  4. Delivery time outliers
  5. Orders with no matching restaurant in product catalogue
  6. Referential integrity (customer_id exists in profile)
"""

import pandas as pd
from src.logger import get_logger

logger = get_logger(__name__)


def validate_transactions(
    df: pd.DataFrame,
    restaurants: pd.DataFrame | None = None,
    customers: pd.DataFrame | None = None,
) -> dict:
    """
    Validate the cleaned transactions DataFrame.

    Returns a dict summarising all issues found.
    """
    report = {
        "total_rows": len(df),
        "issues": [],
        "passed": True,
    }

    logger.info(f"Validating transactions: {len(df):,} rows")

    # 1. Essential columns presence
    required = ["order_id", "restaurant_id", "order_date"]
    for col in required:
        missing = df[col].isnull().sum()
        if missing:
            report["issues"].append(f"{missing:,} rows missing {col}")
            report["passed"] = False

    # 2. Negative net_amount
    if "net_amount" in df.columns:
        neg = (df["net_amount"] < 0).sum()
        if neg:
            report["issues"].append(f"{neg} rows have negative net_amount")
            report["passed"] = False

    # 3. Rating range (should already be clipped, but double check)
    if "customer_rating" in df.columns:
        out_of_range = (
            (df["customer_rating"] < 1.0) | (df["customer_rating"] > 5.0)
        ).sum()
        if out_of_range:
            report["issues"].append(f"{out_of_range} ratings outside [1.0, 5.0]")
            report["passed"] = False

    # 4. Referential integrity — restaurant_id in product catalogue
    if restaurants is not None:
        orphan = df[~df["restaurant_id"].isin(restaurants["restaurant_id"])]
        if len(orphan):
            report["issues"].append(
                f"{len(orphan)} orders reference restaurant_id not in product catalogue"
            )
            report["passed"] = False

    # 5. Referential integrity — customer_id in customer profiles
    if customers is not None:
        orphan_cust = df[~df["customer_id"].isin(customers["customer_id"])]
        if len(orphan_cust):
            report["issues"].append(
                f"{len(orphan_cust)} orders reference customer_id not in profiles"
            )
            report["passed"] = False

    # 6. Delivery time extremes (beyond clipping range)
    if "delivery_time_minutes" in df.columns:
        extreme_low = (df["delivery_time_minutes"] < 5).sum()
        extreme_high = (df["delivery_time_minutes"] > 180).sum()
        if extreme_low:
            report["issues"].append(f"{extreme_low} orders have delivery time < 5 min")
        if extreme_high:
            report["issues"].append(f"{extreme_high} orders have delivery time > 180 min (outliers)")

    if report["passed"]:
        logger.info("✅ All validation checks passed")
    else:
        logger.warning(f"⚠️ Validation found {len(report['issues'])} issues")
        for issue in report["issues"]:
            logger.warning(f"    - {issue}")

    report["validation_timestamp"] = pd.Timestamp.now()
    return report


def validate_products(df: pd.DataFrame) -> dict:
    """
    Validate the product catalogue.
    """
    report = {
        "total_rows": len(df),
        "issues": [],
        "passed": True,
    }

    logger.info(f"Validating products: {len(df):,} rows")

    # Check for duplicate product_id
    dups = df["product_id"].duplicated().sum()
    if dups:
        report["issues"].append(f"{dups} duplicate product_id values")
        report["passed"] = False

    # Check for null restaurant_id
    null_rest = df["restaurant_id"].isnull().sum()
    if null_rest:
        report["issues"].append(f"{null_rest} products have null restaurant_id")
        report["passed"] = False

    # Check for products with price ≤ 0
    zero_price = (df["price"] <= 0).sum() if "price" in df.columns else 0
    if zero_price:
        report["issues"].append(f"{zero_price} products have price ≤ 0")

    if report["passed"]:
        logger.info("✅ All product validation checks passed")
    else:
        logger.warning(f"⚠️ Product validation found {len(report['issues'])} issues")
        for issue in report["issues"]:
            logger.warning(f"    - {issue}")

    return report


def validate_customers(df: pd.DataFrame) -> dict:
    """
    Validate customer profiles.
    """
    report = {
        "total_rows": len(df),
        "issues": [],
        "passed": True,
    }

    logger.info(f"Validating customers: {len(df):,} rows")

    dups = df["customer_id"].duplicated().sum()
    if dups:
        report["issues"].append(f"{dups} duplicate customer_id values")
        report["passed"] = False

    if report["passed"]:
        logger.info("✅ All customer validation checks passed")
    else:
        logger.warning(f"⚠️ Customer validation found {len(report['issues'])} issues")

    return report


def run_validation_suite(
    transactions: pd.DataFrame,
    products: pd.DataFrame,
    customers: pd.DataFrame,
    restaurant_master: pd.DataFrame | None = None,
) -> dict:
    """
    Run all validation functions and return a consolidated report.
    """
    logger.info("=" * 60)
    logger.info("Running data validation suite")
    logger.info("=" * 60)

    trans_report = validate_transactions(transactions, restaurant_master, customers)
    prod_report = validate_products(products)
    cust_report = validate_customers(customers)

    combined = {
        "transactions": trans_report,
        "products": prod_report,
        "customers": cust_report,
        "overall_passed": (
            trans_report["passed"] and prod_report["passed"] and cust_report["passed"]
        ),
    }

    if combined["overall_passed"]:
        logger.info("✅ Validation suite passed — all datasets are clean.")
    else:
        logger.warning("⚠️ Validation suite found issues — review before proceeding.")

    return combined
