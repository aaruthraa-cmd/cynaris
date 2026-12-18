"""
test_data_validation.py
Tests for data validation, missing value detection, and duplicate detection.
"""

import pytest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data_cleaning import clean_transactions, clean_products, clean_customers
from src.data_validation import validate_transactions, validate_products, validate_customers
from src.data_loader import load_transactions, load_products, load_customers


# ── Cleaning tests ────────────────────────────────────────────────────────────

class TestTransactionCleaning:

    def _make_df(self, n=20):
        return pd.DataFrame({
            "order_id":                     [f"ORD{i:07d}" for i in range(1, n + 1)],
            "customer_id":                  [f"CUST{i:05d}" for i in range(1, n + 1)],
            "restaurant_id":                [f"REST{i:04d}" for i in range(1, n + 1)],
            "product_id":                   [f"PROD{i:05d}" for i in range(1, n + 1)],
            "order_date":                   pd.date_range("2024-01-01", periods=n, freq="D"),
            "order_status":                 ["Delivered"] * n,
            "quantity":                     [2] * n,
            "unit_price":                   [199.0] * n,
            "discount_percent":             [0.0] * n,
            "discount_amount":              [0.0] * n,
            "gross_amount":                 [398.0] * n,
            "net_amount":                   [398.0] * n,
            "payment_method":               ["UPI"] * n,
            "delivery_time_minutes":        [30.0] * n,
            "preparation_time_minutes":     [15] * n,
            "total_fulfillment_time_minutes": [45.0] * n,
            "customer_rating":              [4.5] * n,
            "refund_amount":                [0.0] * n,
            "is_refunded":                  [0] * n,
            "delivery_partner_id":          [f"DP{i:04d}" for i in range(1, n + 1)],
            "city":                         ["Mumbai"] * n,
        })

    def test_removes_full_duplicates(self):
        df = self._make_df(10)
        df_with_dups = pd.concat([df, df.iloc[:3]], ignore_index=True)
        result = clean_transactions(df_with_dups)
        assert result.duplicated().sum() == 0

    def test_deduplicates_order_id(self):
        df = self._make_df(10)
        # Add duplicate order_id
        dup = df.iloc[0:1].copy()
        df_with_dup = pd.concat([df, dup], ignore_index=True)
        result = clean_transactions(df_with_dup)
        assert result["order_id"].duplicated().sum() == 0

    def test_drops_null_restaurant_id(self):
        df = self._make_df(10)
        df.loc[0, "restaurant_id"] = np.nan
        df.loc[1, "restaurant_id"] = np.nan
        result = clean_transactions(df)
        assert result["restaurant_id"].isna().sum() == 0

    def test_clips_customer_rating(self):
        df = self._make_df(5)
        df.loc[0, "customer_rating"] = 7.5    # too high
        df.loc[1, "customer_rating"] = -1.0   # too low
        result = clean_transactions(df)
        assert result["customer_rating"].max() <= 5.0
        assert result["customer_rating"].min() >= 1.0

    def test_adds_time_derived_columns(self):
        df = self._make_df(5)
        result = clean_transactions(df)
        for col in ["order_week", "order_year", "week_label"]:
            assert col in result.columns, f"Missing derived column: {col}"

    def test_week_label_format(self):
        df = self._make_df(5)
        result = clean_transactions(df)
        # week_label should match pattern YYYY-WWW
        assert result["week_label"].str.match(r"^\d{4}-W\d{2}$").all()

    def test_empty_transactions(self):
        df = self._make_df(0)
        result = clean_transactions(df)
        assert len(result) == 0

    def test_missing_values_in_valid_data(self):
        """
        After cleaning raw data, the columns used for KPI computation
        should have acceptable null levels (only delivery_time and rating
        are allowed to be null for non-Delivered rows).
        """
        df = load_transactions()
        result = clean_transactions(df)
        # Critical columns should have no nulls after cleaning
        for col in ["order_id", "order_date", "order_status"]:
            assert result[col].isna().sum() == 0, f"{col} should have no nulls"


class TestProductCleaning:

    def test_fills_null_spice_level(self):
        df = pd.DataFrame({
            "product_id": ["P1", "P2", "P3"],
            "product_name": ["A", "B", "C"],
            "restaurant_id": ["R1", "R1", "R2"],
            "category": ["Starter", "Dessert", "Beverage"],
            "price": [199.0, 299.0, 99.0],
            "is_veg": [True, False, True],
            "is_available": [True, True, True],
            "spice_level": ["Hot", None, None],
            "preparation_time_min": [15, 10, 5],
            "calories": [300, 400, 50],
            "discount_percent": [0, 10, 0],
        })
        result = clean_products(df)
        assert result["spice_level"].isna().sum() == 0

    def test_removes_product_duplicates(self):
        df = pd.DataFrame({
            "product_id": ["P1", "P1"],
            "product_name": ["A", "A"],
            "restaurant_id": ["R1", "R1"],
            "category": ["Starter", "Starter"],
            "price": [199.0, 199.0],
            "is_veg": [True, True],
            "is_available": [True, True],
            "spice_level": ["Hot", "Hot"],
            "preparation_time_min": [15, 15],
            "calories": [300, 300],
            "discount_percent": [0, 0],
        })
        result = clean_products(df)
        assert len(result) == 1


class TestCustomerCleaning:

    def test_clips_age(self):
        df = pd.DataFrame({
            "customer_id": ["C1", "C2", "C3"],
            "customer_name": ["A", "B", "C"],
            "email": ["a@a.com", "b@b.com", "c@c.com"],
            "phone": ["9999999999", "8888888888", "7777777777"],
            "city": ["Mumbai", "Delhi", "Chennai"],
            "area": ["Area1", "Area2", "Area3"],
            "age": [150, 10, 30],           # 150 and 10 are out of range
            "gender": ["Male", "Female", "Other"],
            "registration_date": ["2022-01-01", "2021-06-01", "2023-03-01"],
            "loyalty_tier": ["Gold", "Silver", "Bronze"],
            "total_lifetime_orders": [50, 20, 100],
            "is_active": [True, True, False],
        })
        result = clean_customers(df)
        assert result["age"].max() <= 100
        assert result["age"].min() >= 18


# ── Validation tests ──────────────────────────────────────────────────────────

class TestValidation:

    def _clean_transactions(self):
        raw = load_transactions()
        return clean_transactions(raw)

    def test_validate_clean_transactions_passes(self):
        df = self._clean_transactions()
        report = validate_transactions(df)
        assert report["passed"], f"Validation should pass on clean data. Issues: {report['issues']}"

    def test_validate_detects_negative_net_amount(self):
        df = self._clean_transactions()
        df = df.copy()
        df.loc[df.index[0], "net_amount"] = -100.0
        report = validate_transactions(df)
        assert not report["passed"]
        assert any("negative" in issue.lower() for issue in report["issues"])

    def test_validate_detects_out_of_range_rating(self):
        df = self._clean_transactions()
        df = df.copy()
        # Manually inject invalid rating (bypass clip)
        idx = df[df["customer_rating"].notna()].index[0]
        df.loc[idx, "customer_rating"] = 9.9
        report = validate_transactions(df)
        assert not report["passed"]

    def test_validate_products_no_issues_on_clean_data(self):
        df = load_products()
        from src.data_cleaning import clean_products
        df_clean = clean_products(df)
        report = validate_products(df_clean)
        assert report["passed"]

    def test_validate_customers_no_issues_on_clean_data(self):
        df = load_customers()
        from src.data_cleaning import clean_customers
        df_clean = clean_customers(df)
        report = validate_customers(df_clean)
        assert report["passed"]
