"""
data_loader.py
──────────────
Loads raw CSV datasets and applies column-name aliasing from settings.yaml
so the rest of the pipeline never references raw column names directly.

Extension point: when real portal data arrives, update config/settings.yaml
→ column_map section. No analytical code needs to change.
"""

import os
import pandas as pd
import yaml
from src.logger import get_logger

logger = get_logger(__name__)


def _load_config() -> dict:
    """Load settings.yaml from the config directory."""
    config_path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    with open(config_path) as f:
        return yaml.safe_load(f)


def _resolve_path(relative: str) -> str:
    """Resolve a path relative to the project root."""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(project_root, relative)


def load_transactions(config: dict | None = None) -> pd.DataFrame:
    """
    Load da_sales_transactions.csv.

    Returns
    -------
    pd.DataFrame
        Raw transactions with order_date parsed as datetime.
    """
    if config is None:
        config = _load_config()

    raw_dir = _resolve_path(config["data"]["raw_dir"])
    filename = config["data"]["files"]["transactions"]
    path = os.path.join(raw_dir, filename)

    logger.info(f"Loading transactions from: {path}")

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Transactions file not found at {path}.\n"
            "Place da_sales_transactions.csv in data/raw/ and re-run."
        )

    df = pd.read_csv(path, parse_dates=["order_date"])
    logger.info(f"Loaded transactions: {len(df):,} rows × {len(df.columns)} columns")

    # Apply column aliases from config
    col_map = config["data"].get("column_map", {})
    rename = {v: k for k, v in col_map.items() if v in df.columns and v != k}
    if rename:
        df = df.rename(columns=rename)
        logger.debug(f"Column aliases applied: {rename}")

    return df


def load_products(config: dict | None = None) -> pd.DataFrame:
    """Load da_product_catalogue.csv."""
    if config is None:
        config = _load_config()

    raw_dir = _resolve_path(config["data"]["raw_dir"])
    filename = config["data"]["files"]["products"]
    path = os.path.join(raw_dir, filename)

    logger.info(f"Loading product catalogue from: {path}")

    if not os.path.exists(path):
        raise FileNotFoundError(f"Product catalogue not found at {path}.")

    df = pd.read_csv(path)
    logger.info(f"Loaded products: {len(df):,} rows × {len(df.columns)} columns")
    return df


def load_customers(config: dict | None = None) -> pd.DataFrame:
    """Load da_customer_profiles.csv and fix known type issues."""
    if config is None:
        config = _load_config()

    raw_dir = _resolve_path(config["data"]["raw_dir"])
    filename = config["data"]["files"]["customers"]
    path = os.path.join(raw_dir, filename)

    logger.info(f"Loading customer profiles from: {path}")

    if not os.path.exists(path):
        raise FileNotFoundError(f"Customer profiles not found at {path}.")

    df = pd.read_csv(path, parse_dates=["registration_date"])

    # Phone is stored as int — convert to string to prevent arithmetic on it
    if "phone" in df.columns:
        df["phone"] = df["phone"].astype(str)

    logger.info(f"Loaded customers: {len(df):,} rows × {len(df.columns)} columns")
    return df


def load_all(config: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Convenience loader — returns (transactions, products, customers).

    Usage
    -----
    transactions, products, customers = load_all()
    """
    if config is None:
        config = _load_config()
    logger.info("=" * 60)
    logger.info("Loading all datasets")
    logger.info("=" * 60)
    transactions = load_transactions(config)
    products = load_products(config)
    customers = load_customers(config)
    logger.info("All datasets loaded successfully.")
    return transactions, products, customers


def build_restaurant_master(
    transactions: pd.DataFrame, products: pd.DataFrame
) -> pd.DataFrame:
    """
    Derive a restaurant dimension table since no explicit restaurant master
    file is provided.

    Columns: restaurant_id, restaurant_name (inferred), city, cuisine_type
    """
    # Get unique restaurant IDs from transactions
    rest_ids = transactions["restaurant_id"].dropna().unique()

    # Pull any product-level metadata for each restaurant
    prod_meta = (
        products.groupby("restaurant_id")
        .agg(
            cuisine_type=("category", lambda x: x.mode().iloc[0] if len(x) > 0 else "Unknown"),
            menu_items=("product_id", "count"),
            avg_menu_price=("price", "mean"),
        )
        .reset_index()
    )

    # City from transactions (most frequent city per restaurant)
    city_meta = (
        transactions.dropna(subset=["restaurant_id"])
        .groupby("restaurant_id")["city"]
        .agg(lambda x: x.mode().iloc[0])
        .reset_index()
        .rename(columns={"city": "primary_city"})
    )

    restaurant_master = pd.DataFrame({"restaurant_id": rest_ids})
    restaurant_master = restaurant_master.merge(prod_meta, on="restaurant_id", how="left")
    restaurant_master = restaurant_master.merge(city_meta, on="restaurant_id", how="left")

    # Assign readable names (R001 → "Restaurant 001")
    restaurant_master["restaurant_name"] = restaurant_master["restaurant_id"].apply(
        lambda x: f"Restaurant {x.replace('REST', '')}"
    )

    restaurant_master["cuisine_type"] = restaurant_master["cuisine_type"].fillna("Unknown")
    restaurant_master["primary_city"] = restaurant_master["primary_city"].fillna("Unknown")

    logger.info(f"Restaurant master table built: {len(restaurant_master)} restaurants")
    return restaurant_master
