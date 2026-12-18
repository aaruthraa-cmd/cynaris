"""
test_kpi_calculator.py
Tests for KPI calculations: normalization, scoring, edge cases.
"""

import pytest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.kpi_calculator import (
    normalize,
    _min_max_normalize,
    _zscore_normalize,
    _rank_percentile,
    calculate_kpi_scores,
)


# ── Normalization tests ────────────────────────────────────────────────────────

class TestNormalization:

    def test_min_max_range(self):
        s = pd.Series([10.0, 20.0, 30.0, 40.0, 50.0])
        result = _min_max_normalize(s)
        assert result.min() == pytest.approx(0.0)
        assert result.max() == pytest.approx(1.0)

    def test_min_max_constant_series(self):
        s = pd.Series([5.0, 5.0, 5.0])
        result = _min_max_normalize(s)
        # Constant series → 0.5 (no meaningful direction)
        assert all(result == 0.5)

    def test_min_max_single_value(self):
        s = pd.Series([42.0])
        result = _min_max_normalize(s)
        assert result.iloc[0] == 0.5

    def test_zscore_range(self):
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        result = _zscore_normalize(s)
        assert result.min() >= 0.0
        assert result.max() <= 1.0

    def test_zscore_constant(self):
        s = pd.Series([7.0, 7.0, 7.0])
        result = _zscore_normalize(s)
        assert all(result == 0.5)

    def test_rank_percentile_range(self):
        s = pd.Series([10, 20, 30, 40])
        result = _rank_percentile(s)
        assert result.min() > 0
        assert result.max() <= 1.0

    def test_normalize_dispatch_min_max(self):
        s = pd.Series([1.0, 2.0, 3.0])
        result = normalize(s, method="min_max")
        assert result.max() == pytest.approx(1.0)

    def test_normalize_dispatch_z_score(self):
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        result = normalize(s, method="z_score")
        assert result.min() >= 0.0 and result.max() <= 1.0

    def test_normalize_unknown_method_fallback(self):
        s = pd.Series([1.0, 2.0, 3.0])
        # Unknown method should fall back to min_max
        result = normalize(s, method="unknown_method")
        assert result.max() == pytest.approx(1.0)


# ── KPI scoring tests ─────────────────────────────────────────────────────────

class TestKpiScoring:

    def _make_summary(self, n=10):
        """Create a minimal restaurant summary DataFrame."""
        rng = np.random.default_rng(42)
        return pd.DataFrame({
            "restaurant_id":    [f"REST{i:04d}" for i in range(1, n + 1)],
            "order_volume":     rng.integers(20, 200, n).astype(float),
            "avg_rating":       rng.uniform(2.5, 5.0, n),
            "refund_rate":      rng.uniform(0, 40, n),
            "delivery_time_avg": rng.uniform(20, 70, n),
            "delivery_time_std": rng.uniform(0, 20, n),
            "total_revenue":    rng.uniform(10000, 200000, n),
            "avg_order_value":  rng.uniform(200, 600, n),
            "delivered_orders": rng.integers(10, 150, n).astype(float),
            "refunded_orders":  rng.integers(0, 20, n).astype(float),
        })

    def test_overall_score_range(self):
        df = self._make_summary(20)
        result = calculate_kpi_scores(df)
        assert result["overall_score"].between(0, 100).all(), "Scores must be in [0, 100]"

    def test_score_columns_created(self):
        df = self._make_summary()
        result = calculate_kpi_scores(df)
        expected_cols = [
            "score_order_volume", "score_avg_rating",
            "score_refund_rate", "score_delivery_time_avg", "score_delivery_time_std",
            "overall_score", "performance_band",
        ]
        for col in expected_cols:
            assert col in result.columns, f"Missing column: {col}"

    def test_performance_band_values(self):
        df = self._make_summary(30)
        result = calculate_kpi_scores(df)
        valid_bands = {"Excellent", "Good", "Needs Improvement"}
        assert set(result["performance_band"].unique()).issubset(valid_bands)

    def test_higher_rating_leads_to_better_score(self):
        """A restaurant with a perfect rating should outscore one with a low rating."""
        df = pd.DataFrame({
            "restaurant_id":     ["A", "B"],
            "order_volume":      [100.0, 100.0],
            "avg_rating":        [5.0, 1.5],
            "refund_rate":       [5.0, 5.0],
            "delivery_time_avg": [30.0, 30.0],
            "delivery_time_std": [5.0, 5.0],
            "total_revenue":     [50000.0, 50000.0],
            "avg_order_value":   [400.0, 400.0],
            "delivered_orders":  [80.0, 80.0],
            "refunded_orders":   [5.0, 5.0],
        })
        result = calculate_kpi_scores(df)
        score_A = result[result["restaurant_id"] == "A"]["overall_score"].iloc[0]
        score_B = result[result["restaurant_id"] == "B"]["overall_score"].iloc[0]
        assert score_A > score_B, "Higher rating should produce higher overall score"

    def test_lower_refund_rate_leads_to_better_score(self):
        df = pd.DataFrame({
            "restaurant_id":     ["A", "B"],
            "order_volume":      [100.0, 100.0],
            "avg_rating":        [4.0, 4.0],
            "refund_rate":       [1.0, 50.0],
            "delivery_time_avg": [30.0, 30.0],
            "delivery_time_std": [5.0, 5.0],
            "total_revenue":     [50000.0, 50000.0],
            "avg_order_value":   [400.0, 400.0],
            "delivered_orders":  [80.0, 80.0],
            "refunded_orders":   [1.0, 50.0],
        })
        result = calculate_kpi_scores(df)
        score_A = result[result["restaurant_id"] == "A"]["overall_score"].iloc[0]
        score_B = result[result["restaurant_id"] == "B"]["overall_score"].iloc[0]
        assert score_A > score_B, "Lower refund rate should produce higher score"

    def test_single_restaurant(self):
        """Single-restaurant edge case — should not raise."""
        df = pd.DataFrame({
            "restaurant_id":     ["ONLY"],
            "order_volume":      [50.0],
            "avg_rating":        [4.0],
            "refund_rate":       [10.0],
            "delivery_time_avg": [35.0],
            "delivery_time_std": [8.0],
            "total_revenue":     [20000.0],
            "avg_order_value":   [400.0],
            "delivered_orders":  [40.0],
            "refunded_orders":   [5.0],
        })
        result = calculate_kpi_scores(df)
        assert len(result) == 1
        assert 0 <= result["overall_score"].iloc[0] <= 100

    def test_empty_dataframe(self):
        """Empty input should return empty output without error."""
        cols = ["restaurant_id", "order_volume", "avg_rating", "refund_rate",
                "delivery_time_avg", "delivery_time_std", "total_revenue",
                "avg_order_value", "delivered_orders", "refunded_orders"]
        df = pd.DataFrame(columns=cols)
        result = calculate_kpi_scores(df)
        assert len(result) == 0

    def test_nan_kpi_handled(self):
        """NaN in a KPI column should be filled with median — not raise."""
        df = pd.DataFrame({
            "restaurant_id":     ["A", "B", "C"],
            "order_volume":      [100.0, 80.0, np.nan],
            "avg_rating":        [4.0, np.nan, 3.5],
            "refund_rate":       [5.0, 10.0, np.nan],
            "delivery_time_avg": [30.0, 40.0, 35.0],
            "delivery_time_std": [5.0, 8.0, 6.0],
            "total_revenue":     [40000.0, 30000.0, 25000.0],
            "avg_order_value":   [400.0, 375.0, 350.0],
            "delivered_orders":  [80.0, 60.0, 50.0],
            "refunded_orders":   [5.0, 8.0, 10.0],
        })
        result = calculate_kpi_scores(df)
        assert not result["overall_score"].isna().any(), "No NaN scores should remain"
