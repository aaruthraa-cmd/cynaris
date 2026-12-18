#!/usr/bin/env python3
"""
main.py
───────
Entry point for the Zomato Restaurant Analytics System.

Usage:
  python main.py                    # Full pipeline
  python main.py --dry-run          # Validate without writing outputs
  python main.py --module kpi       # Run only KPI scoring
  python main.py --module rank      # Run only ranking
  python main.py --module viz       # Run only visualisations
  python main.py --module excel     # Run only Excel export
  python main.py --module anomaly   # Run only anomaly detection
  python main.py --validate-only    # Data quality check only
  python main.py --help             # Show this help
"""

import sys
import os
import argparse

# Ensure the project root is on the path regardless of working directory
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import yaml
from src.logger import get_logger

logger = get_logger("main")


def load_config() -> dict:
    path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    with open(path) as f:
        return yaml.safe_load(f)


def run_full_pipeline(dry_run: bool = False) -> None:
    from src.weekly_automation import run_pipeline
    run_pipeline(dry_run=dry_run)


def run_validate_only() -> None:
    from src.data_loader import load_all, build_restaurant_master
    from src.data_cleaning import run_cleaning_pipeline
    from src.data_validation import run_validation_suite

    config = load_config()
    transactions_raw, products_raw, customers_raw = load_all(config)
    transactions, products, customers = run_cleaning_pipeline(
        transactions_raw, products_raw, customers_raw
    )
    restaurant_master = build_restaurant_master(transactions, products)
    report = run_validation_suite(transactions, products, customers, restaurant_master)
    status = "✅ PASSED" if report["overall_passed"] else "⚠️ ISSUES FOUND"
    print(f"\n  Validation result: {status}")
    for dataset, rep in report.items():
        if isinstance(rep, dict) and "issues" in rep:
            if rep["issues"]:
                for issue in rep["issues"]:
                    print(f"    ⚠ {dataset}: {issue}")
            else:
                print(f"    ✅ {dataset}: clean")


def run_module(module_name: str) -> None:
    """Run a single module independently for testing or re-runs."""
    config = load_config()

    from src.data_loader import load_all, build_restaurant_master
    from src.data_cleaning import run_cleaning_pipeline
    from src.feature_engineering import build_restaurant_weekly_agg, build_restaurant_summary
    from src.kpi_calculator import calculate_kpi_scores, calculate_rating_trend
    from src.restaurant_ranking import rank_restaurants, get_top_n, get_bottom_n

    print(f"\n  Running module: {module_name}")

    transactions_raw, products_raw, customers_raw = load_all(config)
    transactions, products, customers = run_cleaning_pipeline(
        transactions_raw, products_raw, customers_raw
    )
    restaurant_master = build_restaurant_master(transactions, products)
    weekly_df = build_restaurant_weekly_agg(transactions, config)
    weekly_df = calculate_rating_trend(weekly_df)
    restaurant_summary = build_restaurant_summary(transactions, config)
    scored_df = calculate_kpi_scores(restaurant_summary)
    ranked_df = rank_restaurants(scored_df, restaurant_master, config)
    top_df = get_top_n(ranked_df, config=config)
    bottom_df = get_bottom_n(ranked_df, config=config)

    if module_name == "kpi":
        print(scored_df[["restaurant_id", "order_volume", "avg_rating",
                          "refund_rate", "delivery_time_avg", "overall_score"]].to_string())

    elif module_name == "rank":
        from src.restaurant_ranking import print_ranking_summary
        print_ranking_summary(ranked_df)

    elif module_name == "viz":
        from src.visualization import generate_all_visualizations
        paths = generate_all_visualizations(
            transactions, restaurant_summary, weekly_df, top_df, bottom_df, config
        )
        print(f"\n  Generated {len(paths)} charts.")

    elif module_name == "excel":
        from src.data_validation import run_validation_suite
        from src.anomaly_detection import run_anomaly_detection
        from src.excel_report import generate_excel_report
        validation_report = run_validation_suite(transactions, products, customers, restaurant_master)
        anomalies = run_anomaly_detection(transactions, restaurant_summary, weekly_df, config)
        path = generate_excel_report(
            ranked_df, top_df, bottom_df, weekly_df,
            anomalies, validation_report, config
        )
        print(f"\n  Excel report saved: {path}")

    elif module_name == "anomaly":
        from src.anomaly_detection import run_anomaly_detection, print_anomaly_report
        anomalies = run_anomaly_detection(transactions, restaurant_summary, weekly_df, config)
        print_anomaly_report(anomalies)

    else:
        print(f"  Unknown module '{module_name}'. Options: kpi, rank, viz, excel, anomaly")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Zomato Restaurant Analytics System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate pipeline without writing any output files"
    )
    parser.add_argument(
        "--validate-only", action="store_true",
        help="Run data quality validation only"
    )
    parser.add_argument(
        "--module", type=str, default=None,
        choices=["kpi", "rank", "viz", "excel", "anomaly"],
        help="Run a single module independently"
    )

    args = parser.parse_args()

    if args.validate_only:
        run_validate_only()
    elif args.module:
        run_module(args.module)
    else:
        run_full_pipeline(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
