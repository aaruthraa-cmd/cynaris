"""
kpi_calculator.py
─────────────────
Computes and normalises the five core KPIs for each restaurant.

KPIs
----
A. order_volume          : count of distinct valid orders
B. avg_rating            : mean customer rating (delivered orders only)
C. refund_rate           : refunded / valid orders × 100
D. delivery_time_avg     : mean delivery time in minutes
E. delivery_time_std     : std deviation of delivery time (consistency)

Each KPI is normalised to [0, 1] using the method in config/kpi_weights.yaml.
Directions are applied so that "higher normalised score = better restaurant"
for all KPIs before weighting.
"""

import pandas as pd
import numpy as np
import yaml
import os
from src.logger import get_logger

logger = get_logger(__name__)


def _load_weights() -> dict:
    path = os.path.join(
        os.path.dirname(__file__), "..", "config", "kpi_weights.yaml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


# ── Normalisation helpers ──────────────────────────────────────────────────────

def _min_max_normalize(series: pd.Series) -> pd.Series:
    """Scale series to [0, 1]. Returns 0.5 for constant series."""
    s_min, s_max = series.min(), series.max()
    if s_max == s_min:
        return pd.Series(0.5, index=series.index)
    return (series - s_min) / (s_max - s_min)


def _zscore_normalize(series: pd.Series) -> pd.Series:
    """Z-score normalise then clip to [0, 1]."""
    mean, std = series.mean(), series.std()
    if std == 0:
        return pd.Series(0.5, index=series.index)
    z = (series - mean) / std
    # Clip at ±3 then rescale to [0, 1]
    z_clipped = z.clip(-3, 3)
    return (z_clipped + 3) / 6


def _rank_percentile(series: pd.Series) -> pd.Series:
    """Convert to rank percentile [0, 1]."""
    return series.rank(pct=True)


def normalize(series: pd.Series, method: str = "min_max") -> pd.Series:
    """Dispatch to the chosen normalisation method."""
    if method == "z_score":
        return _zscore_normalize(series)
    elif method == "rank_percentile":
        return _rank_percentile(series)
    else:
        return _min_max_normalize(series)


# ── Main KPI scoring function ─────────────────────────────────────────────────

def calculate_kpi_scores(
    restaurant_summary: pd.DataFrame,
    weight_config: dict | None = None,
) -> pd.DataFrame:
    """
    Add normalised KPI scores and the composite performance score to
    the restaurant summary DataFrame.

    Parameters
    ----------
    restaurant_summary : pd.DataFrame
        Output of feature_engineering.build_restaurant_summary()
    weight_config : dict | None
        Loaded kpi_weights.yaml; loaded from file if None.

    Returns
    -------
    pd.DataFrame
        Input DataFrame with additional columns:
          score_order_volume, score_avg_rating, score_refund_rate,
          score_delivery_time_avg, score_delivery_time_std,
          overall_score (0–100), performance_band
    """
    if weight_config is None:
        weight_config = _load_weights()

    df = restaurant_summary.copy()
    kpi_weights = weight_config["kpi_weights"]
    norm_method = weight_config.get("normalization", {}).get("method", "min_max")

    logger.info(f"Calculating KPI scores using '{norm_method}' normalisation")

    # Map: internal KPI key → column in restaurant_summary
    kpi_column_map = {
        "order_volume":       "order_volume",
        "avg_rating":         "avg_rating",
        "refund_rate":        "refund_rate",
        "delivery_time_avg":  "delivery_time_avg",
        "delivery_time_std":  "delivery_time_std",
    }

    score_cols = []
    weight_values = []

    for kpi_key, col_name in kpi_column_map.items():
        kpi_cfg = kpi_weights.get(kpi_key, {})
        weight = kpi_cfg.get("weight", 0)
        direction = kpi_cfg.get("direction", 1)  # +1 = higher is better, -1 = lower is better

        if weight == 0:
            logger.info(f"  Skipping {kpi_key} (weight = 0)")
            continue

        if col_name not in df.columns:
            logger.warning(f"  {kpi_key}: column '{col_name}' missing — KPI skipped")
            continue

        raw = df[col_name].fillna(df[col_name].median())

        # Normalise
        normalised = normalize(raw, method=norm_method)

        # Flip if lower is better (direction = -1)
        if direction == -1:
            normalised = 1.0 - normalised

        score_col = f"score_{kpi_key}"
        df[score_col] = normalised.round(4)
        score_cols.append(score_col)
        weight_values.append(weight)
        logger.info(
            f"  {kpi_key:<25} weight={weight:>3}  dir={direction:>+2}  "
            f"col={col_name}  score range [{normalised.min():.2f}, {normalised.max():.2f}]"
        )

    # Weighted average → scale to [0, 100]
    total_weight = sum(weight_values)
    if total_weight == 0:
        logger.error("All KPI weights are zero — cannot compute overall score")
        df["overall_score"] = np.nan
    else:
        normalised_weights = [w / total_weight for w in weight_values]
        df["overall_score"] = sum(
            df[col] * w for col, w in zip(score_cols, normalised_weights)
        ) * 100
        df["overall_score"] = df["overall_score"].round(2)
        logger.info(f"  Overall score range: [{df['overall_score'].min():.1f}, {df['overall_score'].max():.1f}]")

    # Performance band
    bands = weight_config.get("score_bands", {})
    excellent_min = bands.get("excellent", {}).get("min", 75)
    good_min = bands.get("good", {}).get("min", 50)

    def assign_band(score):
        if pd.isna(score):
            return "N/A"
        if score >= excellent_min:
            return "Excellent"
        elif score >= good_min:
            return "Good"
        else:
            return "Needs Improvement"

    df["performance_band"] = df["overall_score"].apply(assign_band)

    logger.info("KPI scoring complete.")
    return df


# ── Rating trend calculation ──────────────────────────────────────────────────

def calculate_rating_trend(weekly_df: pd.DataFrame) -> pd.DataFrame:
    """
    Add a 'rating_trend' column to the weekly aggregation:
      'Improving', 'Declining', or 'Stable' based on the last 4 weeks.
    """
    df = weekly_df.copy()
    df = df.sort_values(["restaurant_id", "order_year", "order_week"])

    # Rolling 4-week slope per restaurant
    def trend_direction(series):
        vals = series.dropna()
        if len(vals) < 2:
            return "Stable"
        slope = np.polyfit(range(len(vals)), vals, 1)[0]
        if slope > 0.05:
            return "Improving"
        elif slope < -0.05:
            return "Declining"
        return "Stable"

    trend = (
        df.groupby("restaurant_id")["avg_rating"]
        .apply(trend_direction)
        .reset_index()
        .rename(columns={"avg_rating": "rating_trend"})
    )
    df = df.merge(trend, on="restaurant_id", how="left")
    return df
