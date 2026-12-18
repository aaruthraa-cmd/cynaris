"""
weekly_automation.py
─────────────────────
Orchestrates the full analytics pipeline in the correct order.
Can be run via main.py or imported as a module.

Steps:
  1. Load raw datasets
  2. Clean data
  3. Validate data
  4. Build feature tables (weekly & restaurant aggregations)
  5. Calculate KPI scores
  6. Rank restaurants
  7. Run anomaly detection
  8. Generate visualisations
  9. Export Excel report
 10. Save processed data
 11. Print summary
"""

import os
import sys
import time
import argparse
import yaml
import pandas as pd
from datetime import datetime

# Ensure project root is on sys.path whether this file is imported or run directly
_here = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_here)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.logger import get_logger
from src.data_loader import load_all, build_restaurant_master
from src.data_cleaning import run_cleaning_pipeline
from src.data_validation import run_validation_suite
from src.feature_engineering import build_restaurant_weekly_agg, build_restaurant_summary
from src.kpi_calculator import calculate_kpi_scores, calculate_rating_trend
from src.restaurant_ranking import rank_restaurants, get_top_n, get_bottom_n, print_ranking_summary
from src.anomaly_detection import run_anomaly_detection, print_anomaly_report
from src.visualization import generate_all_visualizations
from src.excel_report import generate_excel_report

logger = get_logger(__name__)


def _load_config() -> dict:
    path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


def _resolve(rel: str) -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, rel)


def _progress(step: int, total: int, label: str) -> None:
    pct = int(step / total * 100)
    bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
    print(f"\r  [{bar}] {pct:>3}%  Step {step}/{total}: {label}", flush=True)
    if step == total:
        print()


def run_pipeline(dry_run: bool = False, config: dict | None = None) -> dict:
    """
    Execute the complete analytics pipeline.

    Parameters
    ----------
    dry_run : bool
        If True, skip writing any output files (reports, visualisations).
    config : dict | None
        Loaded settings.yaml; loaded from file if None.

    Returns
    -------
    dict
        Summary of all generated files and key metrics.
    """
    start_time = time.time()
    total_steps = 11

    if config is None:
        config = _load_config()

    if dry_run or config.get("dry_run", False):
        dry_run = True
        logger.info("🔍 DRY RUN MODE — no files will be written")
        print("\n  ⚠️  DRY RUN MODE — validation only, no outputs written.\n")

    print("\n" + "=" * 65)
    print("  🍽  ZOMATO RESTAURANT ANALYTICS — PIPELINE START")
    print("=" * 65)
    logger.info("Pipeline started")

    generated_files = []

    # ── Step 1: Load ──────────────────────────────────────────────────────────
    _progress(1, total_steps, "Loading raw datasets")
    transactions_raw, products_raw, customers_raw = load_all(config)

    # ── Step 2: Clean ─────────────────────────────────────────────────────────
    _progress(2, total_steps, "Cleaning data")
    transactions, products, customers = run_cleaning_pipeline(
        transactions_raw, products_raw, customers_raw
    )

    # ── Step 3: Validate ──────────────────────────────────────────────────────
    _progress(3, total_steps, "Validating data quality")
    restaurant_master = build_restaurant_master(transactions, products)
    validation_report = run_validation_suite(transactions, products, customers, restaurant_master)

    if not validation_report["overall_passed"]:
        logger.warning("Validation found issues — continuing with available data")

    # ── Step 4: Feature engineering ───────────────────────────────────────────
    _progress(4, total_steps, "Building aggregations")
    weekly_df = build_restaurant_weekly_agg(transactions, config)
    weekly_df = calculate_rating_trend(weekly_df)
    restaurant_summary = build_restaurant_summary(transactions, config)

    # ── Step 5: KPI scoring ───────────────────────────────────────────────────
    _progress(5, total_steps, "Calculating KPI scores")
    scored_df = calculate_kpi_scores(restaurant_summary)

    # ── Step 6: Ranking ───────────────────────────────────────────────────────
    _progress(6, total_steps, "Ranking restaurants")
    ranked_df = rank_restaurants(scored_df, restaurant_master, config)
    top_df = get_top_n(ranked_df, config=config)
    bottom_df = get_bottom_n(ranked_df, config=config)

    print_ranking_summary(ranked_df)

    # ── Step 7: Anomaly detection ─────────────────────────────────────────────
    _progress(7, total_steps, "Running anomaly detection")
    anomalies = run_anomaly_detection(transactions, restaurant_summary, weekly_df, config)
    print_anomaly_report(anomalies)

    if dry_run:
        _progress(8, total_steps, "Visualisations — SKIPPED (dry run)")
        _progress(9, total_steps, "Excel report — SKIPPED (dry run)")
        _progress(10, total_steps, "Saving processed data — SKIPPED (dry run)")
    else:
        # ── Step 8: Visualisations ────────────────────────────────────────────
        _progress(8, total_steps, "Generating visualisations")
        viz_paths = generate_all_visualizations(
            transactions, restaurant_summary, weekly_df, top_df, bottom_df, config
        )
        generated_files.extend(viz_paths)

        # ── Step 9: Excel report ──────────────────────────────────────────────
        _progress(9, total_steps, "Generating Excel scorecard")
        excel_path = generate_excel_report(
            ranked_df, top_df, bottom_df, weekly_df,
            anomalies, validation_report, config
        )
        generated_files.append(excel_path)

        # ── Step 10: Save processed data ──────────────────────────────────────
        _progress(10, total_steps, "Saving processed datasets")
        processed_dir = _resolve(config["output"].get("reports_dir", "data/processed").replace("reports", "data/processed"))
        processed_dir = _resolve("data/processed")
        os.makedirs(processed_dir, exist_ok=True)

        trans_out = os.path.join(processed_dir, "transactions_clean.csv")
        ranked_out = os.path.join(processed_dir, "restaurant_rankings.csv")
        weekly_out = os.path.join(processed_dir, "weekly_kpi_trends.csv")
        anomaly_out = os.path.join(processed_dir, "anomaly_report.csv")

        transactions.to_csv(trans_out, index=False)
        ranked_df.to_csv(ranked_out, index=False)
        weekly_df.to_csv(weekly_out, index=False)
        pd.DataFrame(anomalies).to_csv(anomaly_out, index=False)

        generated_files.extend([trans_out, ranked_out, weekly_out, anomaly_out])

    # ── Step 11: Summary ──────────────────────────────────────────────────────
    _progress(11, total_steps, "Done")
    elapsed = time.time() - start_time

    summary = {
        "status": "dry_run" if dry_run else "success",
        "elapsed_seconds": round(elapsed, 1),
        "restaurants_ranked": len(ranked_df),
        "anomalies_found": len(anomalies),
        "generated_files": generated_files,
        "validation_passed": validation_report["overall_passed"],
    }

    print("\n" + "=" * 65)
    print("  ✅  PIPELINE COMPLETE")
    print("=" * 65)
    print(f"  Duration      : {elapsed:.1f}s")
    print(f"  Restaurants   : {len(ranked_df)} ranked")
    print(f"  Anomalies     : {len(anomalies)} detected")
    print(f"  Validation    : {'✅ Passed' if validation_report['overall_passed'] else '⚠️  Issues found'}")

    if not dry_run:
        print(f"\n  Generated files ({len(generated_files)}):")
        for f in generated_files:
            print(f"    📄 {os.path.relpath(f)}")

    print("=" * 65 + "\n")
    logger.info(f"Pipeline complete in {elapsed:.1f}s — {len(generated_files)} files generated")

    return summary


# ── Standalone entry point ────────────────────────────────────────────────────
# Run this file directly (from the project root):
#   python src/weekly_automation.py
#   python src/weekly_automation.py --dry-run
# This is equivalent to: python main.py

if __name__ == "__main__":
    _project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _project_root not in sys.path:
        sys.path.insert(0, _project_root)
    os.chdir(_project_root)

    _parser = argparse.ArgumentParser(description="Zomato Weekly Analytics Runner")
    _parser.add_argument("--dry-run", action="store_true",
                         help="Validate pipeline without writing any output files")
    _args = _parser.parse_args()
    run_pipeline(dry_run=_args.dry_run)
