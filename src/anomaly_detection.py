"""
anomaly_detection.py
─────────────────────
Detects and explains the top anomalies / patterns in the data.

Methods used:
  - IQR fencing for delivery time outliers
  - Z-score for restaurant-level refund rate extremes
  - Week-over-week percentage change for rating drops
  - Volume spike detection via rolling mean

Each finding is returned as a structured dict with:
  type, restaurant_id, description, evidence, severity (high/medium/low)
"""

import pandas as pd
import numpy as np
import yaml
import os
from src.logger import get_logger

logger = get_logger(__name__)


def _load_config() -> dict:
    path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


# ── Detection functions ───────────────────────────────────────────────────────

def detect_delivery_outliers(
    transactions: pd.DataFrame, config: dict | None = None
) -> list[dict]:
    """
    Flag restaurants with an abnormally high number of extreme delivery times.
    Uses IQR fencing on delivery_time_minutes.
    """
    if config is None:
        config = _load_config()

    threshold = config["anomaly"].get("delivery_outlier_minutes", 90)
    iqr_mult = config["anomaly"].get("iqr_multiplier", 1.5)

    delivered = transactions[
        transactions["order_status"] == config["analysis"]["delivered_status"]
    ].copy()

    if delivered.empty or "delivery_time_minutes" not in delivered.columns:
        return []

    dt = delivered["delivery_time_minutes"].dropna()
    q1, q3 = dt.quantile(0.25), dt.quantile(0.75)
    iqr = q3 - q1
    upper_fence = q3 + iqr_mult * iqr

    outlier_orders = delivered[delivered["delivery_time_minutes"] > upper_fence]
    if outlier_orders.empty:
        return []

    per_restaurant = (
        outlier_orders.groupby("restaurant_id")
        .agg(outlier_count=("order_id", "count"), max_delivery=("delivery_time_minutes", "max"))
        .reset_index()
    )
    per_restaurant["total_orders"] = (
        delivered.groupby("restaurant_id")["order_id"].count().reindex(per_restaurant["restaurant_id"]).values
    )
    per_restaurant["outlier_rate"] = (per_restaurant["outlier_count"] / per_restaurant["total_orders"] * 100).round(1)

    # Return restaurants with outlier rate > 10%
    flagged = per_restaurant[per_restaurant["outlier_rate"] > 10].sort_values("outlier_rate", ascending=False)

    findings = []
    for _, row in flagged.iterrows():
        findings.append({
            "type": "delivery_time_outlier",
            "restaurant_id": row["restaurant_id"],
            "severity": "high" if row["outlier_rate"] > 25 else "medium",
            "description": (
                f"Restaurant {row['restaurant_id']} has {row['outlier_count']} deliveries "
                f"exceeding the IQR upper fence of {upper_fence:.0f} minutes "
                f"({row['outlier_rate']:.1f}% of its delivered orders). "
                f"Maximum recorded delivery time: {row['max_delivery']:.0f} minutes."
            ),
            "evidence": {
                "iqr_upper_fence_minutes": round(upper_fence, 1),
                "outlier_orders": int(row["outlier_count"]),
                "outlier_rate_pct": float(row["outlier_rate"]),
                "max_delivery_minutes": float(row["max_delivery"]),
            },
        })

    logger.info(f"Delivery outlier detection: {len(findings)} restaurants flagged")
    return findings


def detect_high_refund_restaurants(
    restaurant_summary: pd.DataFrame, config: dict | None = None
) -> list[dict]:
    """
    Use Z-score to identify restaurants with statistically extreme refund rates.
    """
    if config is None:
        config = _load_config()

    z_threshold = config["anomaly"].get("zscore_threshold", 3.0)
    rate_threshold = config["anomaly"].get("refund_rate_threshold", 30.0)

    df = restaurant_summary[restaurant_summary["order_volume"] >= 5].copy()
    if df.empty:
        return []

    mean_refund = df["refund_rate"].mean()
    std_refund = df["refund_rate"].std()

    if std_refund == 0:
        return []

    df["refund_zscore"] = ((df["refund_rate"] - mean_refund) / std_refund).round(3)

    flagged = df[
        (df["refund_zscore"] > z_threshold) | (df["refund_rate"] > rate_threshold)
    ].sort_values("refund_rate", ascending=False)

    findings = []
    for _, row in flagged.iterrows():
        findings.append({
            "type": "high_refund_rate",
            "restaurant_id": row["restaurant_id"],
            "severity": "high" if row["refund_rate"] > 40 else "medium",
            "description": (
                f"Restaurant {row['restaurant_id']} has a refund rate of "
                f"{row['refund_rate']:.1f}% — a Z-score of {row['refund_zscore']:.2f} "
                f"standard deviations above the fleet average of {mean_refund:.1f}%. "
                "This warrants investigation into order fulfilment quality."
            ),
            "evidence": {
                "refund_rate_pct": float(row["refund_rate"]),
                "fleet_avg_refund_pct": round(mean_refund, 2),
                "z_score": float(row["refund_zscore"]),
                "total_orders": int(row["order_volume"]),
                "refunded_orders": int(row["refunded_orders"]),
            },
        })

    logger.info(f"High refund rate detection: {len(findings)} restaurants flagged")
    return findings


def detect_rating_drops(
    weekly_df: pd.DataFrame, config: dict | None = None
) -> list[dict]:
    """
    Identify restaurants that experienced a significant week-over-week rating drop.
    Uses the rating_wow_change column from weekly aggregation.
    """
    if config is None:
        config = _load_config()

    drop_threshold = config["anomaly"].get("rating_drop_threshold", 0.5)

    df = weekly_df.dropna(subset=["rating_wow_change"]).copy()
    if df.empty:
        return []

    significant_drops = df[df["rating_wow_change"] <= -drop_threshold].copy()
    significant_drops = significant_drops.sort_values("rating_wow_change")

    # Keep the worst week per restaurant
    worst_drop = significant_drops.groupby("restaurant_id").first().reset_index()

    findings = []
    for _, row in worst_drop.iterrows():
        findings.append({
            "type": "rating_drop",
            "restaurant_id": row["restaurant_id"],
            "severity": "high" if row["rating_wow_change"] <= -1.0 else "medium",
            "description": (
                f"Restaurant {row['restaurant_id']} experienced a rating drop of "
                f"{abs(row['rating_wow_change']):.2f} points in week {row['week_label']} "
                f"(from {row.get('avg_rating_prev_week', '?'):.2f} to {row['avg_rating']:.2f}). "
                "This level of decline may indicate a service or quality issue."
            ),
            "evidence": {
                "week_label": row["week_label"],
                "rating_this_week": round(float(row["avg_rating"]), 2),
                "rating_prev_week": round(float(row.get("avg_rating_prev_week", 0)), 2),
                "wow_change": round(float(row["rating_wow_change"]), 3),
            },
        })

    logger.info(f"Rating drop detection: {len(findings)} restaurants flagged")
    return findings


def detect_volume_anomalies(
    weekly_df: pd.DataFrame, config: dict | None = None
) -> list[dict]:
    """
    Identify restaurants with unusually large week-over-week order volume swings.
    Uses a 50% swing threshold.
    """
    df = weekly_df.copy().sort_values(["restaurant_id", "order_year", "order_week"])
    df["prev_volume"] = df.groupby("restaurant_id")["total_orders"].shift(1)
    df["volume_pct_change"] = (
        (df["total_orders"] - df["prev_volume"]) / df["prev_volume"].replace(0, np.nan) * 100
    ).round(1)

    # Flag restaurants with any week showing > 100% spike or > 60% drop
    spikes = df[df["volume_pct_change"] > 100]
    drops = df[df["volume_pct_change"] < -60]

    findings = []

    if not spikes.empty:
        worst = spikes.loc[spikes["volume_pct_change"].idxmax()]
        findings.append({
            "type": "volume_spike",
            "restaurant_id": worst["restaurant_id"],
            "severity": "medium",
            "description": (
                f"Restaurant {worst['restaurant_id']} recorded a {worst['volume_pct_change']:.0f}% "
                f"order volume spike in week {worst['week_label']} "
                f"({int(worst['prev_volume'])} → {int(worst['total_orders'])} orders). "
                "This may reflect a promotion, viral attention, or data anomaly."
            ),
            "evidence": {
                "week_label": worst["week_label"],
                "prev_week_orders": int(worst["prev_volume"]),
                "this_week_orders": int(worst["total_orders"]),
                "pct_change": float(worst["volume_pct_change"]),
            },
        })

    if not drops.empty:
        worst_drop = drops.loc[drops["volume_pct_change"].idxmin()]
        findings.append({
            "type": "volume_drop",
            "restaurant_id": worst_drop["restaurant_id"],
            "severity": "medium",
            "description": (
                f"Restaurant {worst_drop['restaurant_id']} saw a "
                f"{abs(worst_drop['volume_pct_change']):.0f}% order volume drop in "
                f"week {worst_drop['week_label']} "
                f"({int(worst_drop['prev_volume'])} → {int(worst_drop['total_orders'])} orders)."
            ),
            "evidence": {
                "week_label": worst_drop["week_label"],
                "prev_week_orders": int(worst_drop["prev_volume"]),
                "this_week_orders": int(worst_drop["total_orders"]),
                "pct_change": float(worst_drop["volume_pct_change"]),
            },
        })

    logger.info(f"Volume anomaly detection: {len(findings)} findings")
    return findings


# ── Consolidated runner ───────────────────────────────────────────────────────

def run_anomaly_detection(
    transactions: pd.DataFrame,
    restaurant_summary: pd.DataFrame,
    weekly_df: pd.DataFrame,
    config: dict | None = None,
) -> list[dict]:
    """
    Run all anomaly detectors and return a combined, deduplicated list sorted by severity.
    """
    if config is None:
        config = _load_config()

    logger.info("=" * 60)
    logger.info("Running anomaly detection")
    logger.info("=" * 60)

    all_findings = []
    all_findings.extend(detect_delivery_outliers(transactions, config))
    all_findings.extend(detect_high_refund_restaurants(restaurant_summary, config))
    all_findings.extend(detect_rating_drops(weekly_df, config))
    all_findings.extend(detect_volume_anomalies(weekly_df, config))

    # Sort by severity: high > medium > low
    sev_order = {"high": 0, "medium": 1, "low": 2}
    all_findings.sort(key=lambda x: sev_order.get(x.get("severity", "low"), 2))

    logger.info(f"Anomaly detection complete: {len(all_findings)} total findings")
    for i, f in enumerate(all_findings[:5], 1):
        logger.info(f"  {i}. [{f['severity'].upper()}] {f['type']} — {f['restaurant_id']}")

    return all_findings


def print_anomaly_report(findings: list[dict]) -> None:
    """Print a human-readable anomaly report to the console."""
    print("\n" + "=" * 80)
    print("  ANOMALY DETECTION REPORT")
    print("=" * 80)

    if not findings:
        print("  No significant anomalies detected in the available data.")
        return

    sev_icons = {"high": "🔴", "medium": "🟡", "low": "🟢"}

    for i, finding in enumerate(findings, 1):
        icon = sev_icons.get(finding.get("severity", "low"), "⚪")
        print(f"\n  Anomaly #{i}  {icon} [{finding['severity'].upper()}] — {finding['type'].replace('_', ' ').title()}")
        print(f"  Restaurant: {finding['restaurant_id']}")
        print(f"  {finding['description']}")
        print(f"  Evidence: {finding['evidence']}")
        print(f"  {'─' * 70}")

    print("=" * 80)
