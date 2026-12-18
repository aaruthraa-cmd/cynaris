"""
restaurant_ranking.py
─────────────────────
Ranks restaurants by overall_score and identifies top-N and bottom-N.

The minimum-orders threshold (config: analysis.min_orders_for_ranking)
prevents single-order restaurants from distorting rankings.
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


def rank_restaurants(
    scored_df: pd.DataFrame,
    restaurant_master: pd.DataFrame | None = None,
    config: dict | None = None,
) -> pd.DataFrame:
    """
    Rank all eligible restaurants by overall_score (descending).

    Parameters
    ----------
    scored_df : pd.DataFrame
        Output of kpi_calculator.calculate_kpi_scores()
    restaurant_master : pd.DataFrame | None
        Restaurant dimension table for name/city lookup
    config : dict | None
        settings.yaml; loaded from file if None

    Returns
    -------
    pd.DataFrame
        One row per restaurant, ordered by rank, with columns:
          rank, restaurant_id, restaurant_name, city,
          order_volume, avg_rating, refund_rate,
          delivery_time_avg, delivery_time_std,
          overall_score, performance_band
    """
    if config is None:
        config = _load_config()

    min_orders = config["analysis"].get("min_orders_for_ranking", 10)

    df = scored_df.copy()

    # Filter by minimum orders
    eligible = df[df["order_volume"] >= min_orders].copy()
    excluded = len(df) - len(eligible)
    if excluded:
        logger.info(
            f"Excluded {excluded} restaurants with fewer than {min_orders} orders "
            f"from ranking (kept {len(eligible)})"
        )

    # Sort by overall_score descending
    eligible = eligible.sort_values("overall_score", ascending=False).reset_index(drop=True)
    eligible["rank"] = eligible.index + 1

    # Attach restaurant master metadata
    if restaurant_master is not None:
        meta_cols = ["restaurant_id", "restaurant_name", "primary_city", "cuisine_type"]
        available_meta = [c for c in meta_cols if c in restaurant_master.columns]
        eligible = eligible.merge(
            restaurant_master[available_meta], on="restaurant_id", how="left"
        )
        if "primary_city" in eligible.columns:
            eligible = eligible.rename(columns={"primary_city": "city"})

    # Round display columns
    for col in ["avg_rating", "refund_rate", "delivery_time_avg", "delivery_time_std", "overall_score"]:
        if col in eligible.columns:
            eligible[col] = eligible[col].round(2)

    logger.info(
        f"Ranking complete: {len(eligible)} restaurants ranked "
        f"(scores: {eligible['overall_score'].min():.1f} – {eligible['overall_score'].max():.1f})"
    )
    return eligible


def get_top_n(ranked_df: pd.DataFrame, n: int | None = None, config: dict | None = None) -> pd.DataFrame:
    """Return the top-N restaurants by overall_score."""
    if config is None:
        config = _load_config()
    if n is None:
        n = config["analysis"].get("top_n", 10)
    top = ranked_df.nsmallest(n, "rank")
    logger.info(f"Top {n} restaurants identified (scores: {top['overall_score'].min():.1f}–{top['overall_score'].max():.1f})")
    return top


def get_bottom_n(ranked_df: pd.DataFrame, n: int | None = None, config: dict | None = None) -> pd.DataFrame:
    """Return the bottom-N restaurants by overall_score."""
    if config is None:
        config = _load_config()
    if n is None:
        n = config["analysis"].get("bottom_n", 10)
    bottom = ranked_df.nlargest(n, "rank")
    logger.info(f"Bottom {n} restaurants identified (scores: {bottom['overall_score'].min():.1f}–{bottom['overall_score'].max():.1f})")
    return bottom


def print_ranking_summary(ranked_df: pd.DataFrame, config: dict | None = None) -> None:
    """Print a formatted ranking table to the console."""
    if config is None:
        config = _load_config()

    top_n = config["analysis"].get("top_n", 10)
    bottom_n = config["analysis"].get("bottom_n", 10)

    print("\n" + "=" * 80)
    print("  RESTAURANT PERFORMANCE RANKING")
    print("=" * 80)
    print(f"\n  {'Rank':<5} {'Restaurant':<30} {'Orders':>7} {'Rating':>7} {'Refund%':>8} {'Delivery':>9} {'Score':>7} {'Band'}")
    print(f"  {'─'*4} {'─'*29} {'─'*7} {'─'*7} {'─'*8} {'─'*9} {'─'*7} {'─'*18}")

    name_col = "restaurant_name" if "restaurant_name" in ranked_df.columns else "restaurant_id"

    for _, row in ranked_df.iterrows():
        band_symbol = {"Excellent": "🟢", "Good": "🟡", "Needs Improvement": "🔴"}.get(
            row.get("performance_band", ""), "⚪"
        )
        print(
            f"  {int(row['rank']):<5} "
            f"{str(row[name_col]):<30} "
            f"{int(row['order_volume']):>7,} "
            f"{row['avg_rating']:>7.2f} "
            f"{row['refund_rate']:>7.1f}% "
            f"{row['delivery_time_avg']:>8.1f}m "
            f"{row['overall_score']:>7.1f} "
            f"{band_symbol} {row.get('performance_band', '')}"
        )

    print("=" * 80)
