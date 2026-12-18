"""
test_data_loader.py
Tests for data loading and restaurant master table construction.
"""

import pytest
import pandas as pd
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data_loader import load_transactions, load_products, load_customers, build_restaurant_master


class TestDataLoader:

    def test_load_transactions_returns_dataframe(self):
        df = load_transactions()
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0

    def test_load_transactions_required_columns(self):
        df = load_transactions()
        required = [
            "order_id", "customer_id", "restaurant_id", "order_date",
            "order_status", "net_amount", "is_refunded", "customer_rating",
            "delivery_time_minutes",
        ]
        for col in required:
            assert col in df.columns, f"Missing column: {col}"

    def test_load_transactions_order_date_dtype(self):
        df = load_transactions()
        assert pd.api.types.is_datetime64_any_dtype(df["order_date"]), \
            "order_date should be parsed as datetime"

    def test_load_products_returns_dataframe(self):
        df = load_products()
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0

    def test_load_products_required_columns(self):
        df = load_products()
        required = ["product_id", "restaurant_id", "price", "category"]
        for col in required:
            assert col in df.columns, f"Missing column: {col}"

    def test_load_customers_returns_dataframe(self):
        df = load_customers()
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0

    def test_load_customers_phone_as_string(self):
        df = load_customers()
        # Phone should be coerced to string by the loader.
        # Pandas 3.x reports StringDtype; older versions use object.
        dtype_name = str(df["phone"].dtype).lower()
        assert "str" in dtype_name or df["phone"].dtype == object, \
            f"phone should be stored as string, got {df['phone'].dtype}"

    def test_load_customers_required_columns(self):
        df = load_customers()
        required = ["customer_id", "loyalty_tier", "age", "city"]
        for col in required:
            assert col in df.columns, f"Missing column: {col}"


class TestRestaurantMaster:

    def test_build_restaurant_master_returns_dataframe(self):
        t = load_transactions()
        p = load_products()
        # Clean first to remove nulls
        t_clean = t.dropna(subset=["restaurant_id"])
        master = build_restaurant_master(t_clean, p)
        assert isinstance(master, pd.DataFrame)

    def test_restaurant_master_has_expected_columns(self):
        t = load_transactions().dropna(subset=["restaurant_id"])
        p = load_products()
        master = build_restaurant_master(t, p)
        required = ["restaurant_id", "restaurant_name", "primary_city"]
        for col in required:
            assert col in master.columns, f"Missing column: {col}"

    def test_restaurant_master_no_null_ids(self):
        t = load_transactions().dropna(subset=["restaurant_id"])
        p = load_products()
        master = build_restaurant_master(t, p)
        assert master["restaurant_id"].notna().all()

    def test_restaurant_master_unique_ids(self):
        t = load_transactions().dropna(subset=["restaurant_id"])
        p = load_products()
        master = build_restaurant_master(t, p)
        assert master["restaurant_id"].nunique() == len(master), \
            "restaurant_id should be unique in the master table"
