"""
feature_engineering.py
───────────────────────
Builds aggregated tables that KPI calculations depend on.

Outputs:
  - restaurant_orders  : one row per restaurant with order-level counts
  - weekly_restaurant  : one row per (restaurant × week) with KPI inputs
  - restaurant_summary : fully aggregated restaurant KPI inputs (pre-scoring)
"""

import pandas as pd
import numpy as np
import yaml
import os
from src.logger import get_logger

logger = get_logger(__name__)


def _load_config() -> dict:
    config_path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    with open(config_path) as f:
        return yaml.safe_load(f)


def build_restaurant_weekly_agg(
    df: pd.DataFrame, config: dict | None = None
) -> pd.DataFrame:
    """
    Aggregate transactions to (restaurant_id × week_label) grain.

    Returns columns:
      restaurant_id, week_label, order_year, order_week,
      total_orders, delivered_orders, refunded_orders, cancelled_orders,
      total_revenue, avg_rating, delivery_time_avg, delivery_time_std,
      refund_rate, refund_amount_total
    """
    if config is None:
        config = _load_config()

    valid_statuses = config["analysis"]["valid_statuses"]
    refund_statuses = config["analysis"]["refund_statuses"]
    delivered_status = config["analysis"]["delivered_status"]

    logger.info("Building weekly restaurant aggregation...")

    # Subset to valid orders only
    valid = df[df["order_status"].isin(valid_statuses)].copy()

    # Group by restaurant + week
    grouped = valid.groupby(["restaurant_id", "week_label", "order_year", "order_week"])

    agg = grouped.agg(
        total_orders=("order_id", "count"),
        total_revenue=("net_amount", "sum"),
        refund_amount_total=("refund_amount", "sum"),
    ).reset_index()

    # Delivered-only metrics (rating, delivery time)
    delivered = df[df["order_status"] == delivered_status].copy()
    del_grouped = delivered.groupby(["restaurant_id", "week_label"])

    del_agg = del_grouped.agg(
        delivered_orders=("order_id", "count"),
        avg_rating=("customer_rating", "mean"),
        delivery_time_avg=("delivery_time_minutes", "mean"),
        delivery_time_std=("delivery_time_minutes", "std"),
    ).reset_index()

    # Refunded orders
    refunded = df[df["order_status"].isin(refund_statuses)].copy()
    ref_grouped = refunded.groupby(["restaurant_id", "week_label"])
    ref_agg = ref_grouped.agg(
        refunded_orders=("order_id", "count"),
    ).reset_index()

    # Cancelled
    cancelled = df[df["order_status"] == "Cancelled"].copy()
    can_agg = (
        cancelled.groupby(["restaurant_id", "week_label"])
        .agg(cancelled_orders=("order_id", "count"))
        .reset_index()
    )

    # Merge all together
    result = agg.merge(del_agg, on=["restaurant_id", "week_label"], how="left")
    result = result.merge(ref_agg, on=["restaurant_id", "week_label"], how="left")
    result = result.merge(can_agg, on=["restaurant_id", "week_label"], how="left")

    # Fill NaN counts
    for col in ["delivered_orders", "refunded_orders", "cancelled_orders"]:
        result[col] = result[col].fillna(0).astype(int)

    # Compute refund rate per week
    result["refund_rate"] = (result["refunded_orders"] / result["total_orders"] * 100).round(2)

    # Sort
    result = result.sort_values(["restaurant_id", "order_year", "order_week"]).reset_index(drop=True)

    # Add week-over-week rating change
    result = result.sort_values(["restaurant_id", "order_year", "order_week"])
    result["avg_rating_prev_week"] = result.groupby("restaurant_id")["avg_rating"].shift(1)
    result["rating_wow_change"] = (result["avg_rating"] - result["avg_rating_prev_week"]).round(3)

    logger.info(f"Weekly aggregation complete: {len(result):,} rows")
    return result


def build_restaurant_summary(
    df: pd.DataFrame, config: dict | None = None
) -> pd.DataFrame:
    """
    Full-period restaurant-level aggregation (one row per restaurant).

    This is the input to the KPI calculator and restaurant ranker.
    """
    if config is None:
        config = _load_config()

    valid_statuses = config["analysis"]["valid_statuses"]
    refund_statuses = config["analysis"]["refund_statuses"]
    delivered_status = config["analysis"]["delivered_status"]

    logger.info("Building restaurant summary aggregation...")

    valid = df[df["order_status"].isin(valid_statuses)].copy()
    delivered = df[df["order_status"] == delivered_status].copy()
    refunded = df[df["order_status"].isin(refund_statuses)].copy()

    # Order volume
    vol = (
        valid.groupby("restaurant_id")
        .agg(
            order_volume=("order_id", "count"),
            total_revenue=("net_amount", "sum"),
            avg_order_value=("net_amount", "mean"),
        )
        .reset_index()
    )

    # Delivery time consistency
    del_metrics = (
        delivered.groupby("restaurant_id")
        .agg(
            delivered_orders=("order_id", "count"),
            avg_rating=("customer_rating", "mean"),
            delivery_time_avg=("delivery_time_minutes", "mean"),
            delivery_time_std=("delivery_time_minutes", "std"),
        )
        .reset_index()
    )

    # Refund
    ref_metrics = (
        refunded.groupby("restaurant_id")
        .agg(refunded_orders=("order_id", "count"),)
        .reset_index()
    )

    # Merge
    summary = vol.merge(del_metrics, on="restaurant_id", how="left")
    summary = summary.merge(ref_metrics, on="restaurant_id", how="left")
    summary["refunded_orders"] = summary["refunded_orders"].fillna(0).astype(int)
    summary["refund_rate"] = (summary["refunded_orders"] / summary["order_volume"] * 100).round(2)

    # delivery_time_std may be NaN for single-order restaurants
    summary["delivery_time_std"] = summary["delivery_time_std"].fillna(0.0)

    summary = summary.round({"avg_rating": 2, "delivery_time_avg": 2, "avg_order_value": 2})

    logger.info(f"Restaurant summary complete: {len(summary)} restaurants")
    return summary
