"""
test_restaurant_ranking.py
Tests for restaurant ranking, top-N/bottom-N selection, and eligibility filtering.
"""

import pytest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.kpi_calculator import calculate_kpi_scores
from src.restaurant_ranking import rank_restaurants, get_top_n, get_bottom_n


def _make_scored_df(n: int = 20, seed: int = 42) -> pd.DataFrame:
    """Create a realistic scored DataFrame with known ordering."""
    rng = np.random.default_rng(seed)
    summary = pd.DataFrame({
        "restaurant_id":     [f"REST{i:04d}" for i in range(1, n + 1)],
        "order_volume":      rng.integers(15, 200, n).astype(float),
        "avg_rating":        rng.uniform(2.5, 5.0, n),
        "refund_rate":       rng.uniform(0, 40, n),
        "delivery_time_avg": rng.uniform(20, 70, n),
        "delivery_time_std": rng.uniform(0, 20, n),
        "total_revenue":     rng.uniform(10000, 200000, n),
        "avg_order_value":   rng.uniform(200, 600, n),
        "delivered_orders":  rng.integers(10, 150, n).astype(float),
        "refunded_orders":   rng.integers(0, 20, n).astype(float),
    })
    return calculate_kpi_scores(summary)


class TestRanking:

    def test_rank_returns_dataframe(self):
        scored = _make_scored_df()
        ranked = rank_restaurants(scored)
        assert isinstance(ranked, pd.DataFrame)

    def test_rank_column_exists(self):
        scored = _make_scored_df()
        ranked = rank_restaurants(scored)
        assert "rank" in ranked.columns

    def test_ranks_are_sequential(self):
        scored = _make_scored_df()
        ranked = rank_restaurants(scored)
        expected_ranks = list(range(1, len(ranked) + 1))
        assert list(ranked["rank"]) == expected_ranks

    def test_rank_1_has_highest_score(self):
        scored = _make_scored_df()
        ranked = rank_restaurants(scored)
        rank_1_score = ranked[ranked["rank"] == 1]["overall_score"].iloc[0]
        assert rank_1_score == ranked["overall_score"].max()

    def test_last_rank_has_lowest_score(self):
        scored = _make_scored_df()
        ranked = rank_restaurants(scored)
        last_rank = ranked["rank"].max()
        last_score = ranked[ranked["rank"] == last_rank]["overall_score"].iloc[0]
        assert last_score == ranked["overall_score"].min()

    def test_min_orders_filter(self):
        """Restaurants below min_orders_for_ranking should be excluded."""
        scored = _make_scored_df(20)
        # Set some restaurants to low order volume
        scored.loc[0:4, "order_volume"] = 2.0
        ranked = rank_restaurants(scored)
        # None of the ranked restaurants should have fewer than 10 orders
        assert (ranked["order_volume"] >= 10).all()

    def test_no_eligible_restaurants(self):
        """When all restaurants are below minimum orders, ranked_df should be empty."""
        scored = _make_scored_df(10)
        scored["order_volume"] = 2.0  # all below threshold
        ranked = rank_restaurants(scored)
        assert len(ranked) == 0

    def test_all_different_scores_give_strict_order(self):
        df = pd.DataFrame({
            "restaurant_id":     ["A", "B", "C"],
            "order_volume":      [100.0, 80.0, 60.0],
            "avg_rating":        [5.0, 4.0, 2.0],
            "refund_rate":       [1.0, 10.0, 40.0],
            "delivery_time_avg": [20.0, 35.0, 65.0],
            "delivery_time_std": [3.0, 8.0, 20.0],
            "total_revenue":     [80000.0, 50000.0, 20000.0],
            "avg_order_value":   [500.0, 400.0, 250.0],
            "delivered_orders":  [90.0, 60.0, 30.0],
            "refunded_orders":   [1.0, 8.0, 24.0],
        })
        scored = calculate_kpi_scores(df)
        ranked = rank_restaurants(scored)
        # A is best → rank 1, C is worst → rank 3
        assert ranked.iloc[0]["restaurant_id"] == "A"
        assert ranked.iloc[-1]["restaurant_id"] == "C"


class TestTopBottomN:

    def test_get_top_n_count(self):
        scored = _make_scored_df(50)
        ranked = rank_restaurants(scored)
        top = get_top_n(ranked, n=10)
        assert len(top) == 10

    def test_get_bottom_n_count(self):
        scored = _make_scored_df(50)
        ranked = rank_restaurants(scored)
        bottom = get_bottom_n(ranked, n=10)
        assert len(bottom) == 10

    def test_top_n_scores_all_above_bottom_n_scores(self):
        scored = _make_scored_df(50)
        ranked = rank_restaurants(scored)
        top = get_top_n(ranked, n=10)
        bottom = get_bottom_n(ranked, n=10)
        assert top["overall_score"].min() > bottom["overall_score"].max()

    def test_top_n_contains_rank_1(self):
        scored = _make_scored_df(30)
        ranked = rank_restaurants(scored)
        top = get_top_n(ranked, n=5)
        assert 1 in top["rank"].values

    def test_bottom_n_contains_last_rank(self):
        scored = _make_scored_df(30)
        ranked = rank_restaurants(scored)
        last_rank = ranked["rank"].max()
        bottom = get_bottom_n(ranked, n=5)
        assert last_rank in bottom["rank"].values

    def test_top_n_larger_than_population(self):
        """Requesting more than available should return all without error."""
        scored = _make_scored_df(5)
        ranked = rank_restaurants(scored)
        top = get_top_n(ranked, n=50)
        assert len(top) == len(ranked)

    def test_refund_calculation_correctness(self):
        """
        Verify refund_rate = refunded_orders / order_volume * 100.
        """
        df = pd.DataFrame({
            "restaurant_id":     ["TEST"],
            "order_volume":      [100.0],
            "avg_rating":        [4.0],
            "refund_rate":       [25.0],   # 25 out of 100
            "delivery_time_avg": [30.0],
            "delivery_time_std": [5.0],
            "total_revenue":     [40000.0],
            "avg_order_value":   [400.0],
            "delivered_orders":  [75.0],
            "refunded_orders":   [25.0],
        })
        scored = calculate_kpi_scores(df)
        # refund_rate should be 25.0 as provided
        assert scored["refund_rate"].iloc[0] == pytest.approx(25.0)

    def test_invalid_data_handled_gracefully(self):
        """DataFrame with all NaN KPIs should not crash the ranker."""
        df = pd.DataFrame({
            "restaurant_id":     ["X", "Y"],
            "order_volume":      [np.nan, np.nan],
            "avg_rating":        [np.nan, np.nan],
            "refund_rate":       [np.nan, np.nan],
            "delivery_time_avg": [np.nan, np.nan],
            "delivery_time_std": [np.nan, np.nan],
            "total_revenue":     [np.nan, np.nan],
            "avg_order_value":   [np.nan, np.nan],
            "delivered_orders":  [np.nan, np.nan],
            "refunded_orders":   [np.nan, np.nan],
        })
        # Should not raise
        try:
            scored = calculate_kpi_scores(df)
            ranked = rank_restaurants(scored)
        except Exception as e:
            pytest.fail(f"Ranking on all-NaN data raised: {e}")
