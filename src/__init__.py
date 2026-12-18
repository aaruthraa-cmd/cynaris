"""
Zomato Restaurant Analytics — public package API.

Import shortcuts so callers can write:
    from src import load_all, run_cleaning_pipeline, calculate_kpi_scores
instead of importing from individual submodules.
"""

from src.data_loader import load_all, load_transactions, load_products, load_customers, build_restaurant_master
from src.data_cleaning import run_cleaning_pipeline, clean_transactions, clean_products, clean_customers
from src.data_validation import run_validation_suite
from src.feature_engineering import build_restaurant_summary, build_restaurant_weekly_agg
from src.kpi_calculator import calculate_kpi_scores, normalize, calculate_rating_trend
from src.restaurant_ranking import rank_restaurants, get_top_n, get_bottom_n
from src.anomaly_detection import run_anomaly_detection
from src.visualization import generate_all_visualizations
from src.excel_report import generate_excel_report
from src.weekly_automation import run_pipeline

__all__ = [
    "load_all", "load_transactions", "load_products", "load_customers", "build_restaurant_master",
    "run_cleaning_pipeline", "clean_transactions", "clean_products", "clean_customers",
    "run_validation_suite",
    "build_restaurant_summary", "build_restaurant_weekly_agg",
    "calculate_kpi_scores", "normalize", "calculate_rating_trend",
    "rank_restaurants", "get_top_n", "get_bottom_n",
    "run_anomaly_detection",
    "generate_all_visualizations",
    "generate_excel_report",
    "run_pipeline",
]
