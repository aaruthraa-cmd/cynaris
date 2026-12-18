# Project Architecture

## Design Principles

This project follows **modular, testable, maintainable** design:

1. **Separation of concerns:** Each module has a single responsibility (loading, cleaning, validation, scoring, ranking, anomaly detection, visualisation, reporting).
2. **Configuration over hardcoding:** All paths, thresholds, weights, and date ranges are externalised to `config/` YAML files.
3. **Testability:** Pure functions accept and return DataFrames without global state. 61 pytest unit tests cover all KPI calculations, cleaning, validation, and ranking logic.
4. **Logging:** Centralised `logger.py` sends timestamped logs to both console and file, allowing post-mortem debugging.
5. **Dry-run support:** The pipeline can validate data without writing any outputs (`--dry-run` flag).
6. **Modularity:** Each analytical step can be run independently via `--module` flags (e.g. `--module kpi` runs only scoring).

---

## Module Dependency Graph

```
main.py
  │
  └─→ weekly_automation.py (orchestrator)
         │
         ├──→ logger.py                     ← Used by all modules
         ├──→ data_loader.py
         │      └──→ load_all()
         ├──→ data_cleaning.py
         │      └──→ run_cleaning_pipeline()
         ├──→ data_validation.py
         │      └──→ run_validation_suite()
         ├──→ feature_engineering.py
         │      ├──→ build_restaurant_weekly_agg()
         │      └──→ build_restaurant_summary()
         ├──→ kpi_calculator.py
         │      ├──→ normalize()
         │      ├──→ calculate_kpi_scores()
         │      └──→ calculate_rating_trend()
         ├──→ restaurant_ranking.py
         │      ├──→ rank_restaurants()
         │      ├──→ get_top_n()
         │      ├──→ get_bottom_n()
         │      └──→ print_ranking_summary()
         ├──→ anomaly_detection.py
         │      ├──→ detect_delivery_outliers()
         │      ├──→ detect_high_refund_restaurants()
         │      ├──→ detect_rating_drops()
         │      ├──→ detect_volume_anomalies()
         │      └──→ print_anomaly_report()
         ├──→ visualization.py
         │      ├──→ plot_order_volume_distribution()
         │      ├──→ plot_rating_distribution()
         │      ├──→ plot_refund_rate_distribution()
         │      ├──→ plot_delivery_time_distribution()
         │      ├──→ plot_weekly_order_volume()
         │      ├──→ plot_weekly_rating_trend()
         │      ├──→ plot_refund_rate_trend()
         │      ├──→ plot_top_bottom_comparison()
         │      └──→ plot_kpi_heatmap()
         └──→ excel_report.py
                ├──→ _sheet_executive_summary()
                ├──→ _sheet_scorecard()
                ├──→ _sheet_top_bottom()
                ├──→ _sheet_weekly_trends()
                ├──→ _sheet_data_quality()
                └──→ _sheet_methodology()
```

---

## Data Flow

```
Raw CSV files (data/raw/)
      │
      ▼
load_transactions()          ← Parse dates, alias columns
load_products()
load_customers()
      │
      ▼
clean_transactions()         ← Dedup, type fix, derive time columns
clean_products()             ← Fill nulls, standardise values
clean_customers()            ← Clip age, convert phone to string
      │
      ▼
validate_transactions()      ← Check nulls, negative amounts, rating range
validate_products()
validate_customers()
      │
      ▼
build_restaurant_weekly_agg()   ← Group by (restaurant_id, week_label)
build_restaurant_summary()      ← Group by restaurant_id
      │
      ▼
calculate_kpi_scores()          ← Normalise, weight, composite score
      │
      ▼
rank_restaurants()              ← Sort by overall_score, assign rank
get_top_n(), get_bottom_n()
      │
      ▼
run_anomaly_detection()         ← IQR, Z-score, WoW analysis
      │
      ▼
generate_all_visualizations()   ← 9 PNG charts
      │
      ▼
generate_excel_report()         ← 7-sheet XLSX workbook
      │
      ▼
Save to data/processed/,
      reports/excel/,
      visualizations/
```

---

## Extension Points

### Adding a new KPI

1. Add it to `restaurant_summary` in `feature_engineering.py`
2. Add a weight entry in `config/kpi_weights.yaml`
3. Add a row to `kpi_column_map` in `kpi_calculator.py`
4. Update `docs/kpi_definitions.md`

### Changing the normalisation method

Edit `config/kpi_weights.yaml` → `normalization.method`:
```yaml
normalization:
  method: "z_score"   # Options: min_max | z_score | rank_percentile
```

### Adding a new anomaly detector

1. Write a function in `src/anomaly_detection.py` that returns a list of dicts with `type`, `restaurant_id`, `severity`, `description`, `evidence`.
2. Call it from `run_anomaly_detection()`.
3. It will automatically be included in the Excel report and console summary.

### Adding a new visualisation

1. Write a function in `src/visualization.py` that returns the saved file path.
2. Call it from `generate_all_visualizations()`.
3. It will be tracked in the pipeline summary.

---

## Testing Strategy

| Test File | Coverage |
|---|---|
| `test_data_loader.py` | CSV loading, column validation, restaurant master construction |
| `test_data_validation.py` | Cleaning steps, duplicate removal, age/rating clipping, validation logic |
| `test_kpi_calculator.py` | Normalisation methods (min-max, z-score, rank percentile), scoring, direction flipping |
| `test_restaurant_ranking.py` | Rank assignment, top-N/bottom-N selection, eligibility filtering |

All 61 tests pass on each run. Run with: `pytest tests/ -v`

---

## Deployment Notes

For production use:

1. Replace SQLite with PostgreSQL or BigQuery.
2. Replace file-based CSV ingestion with direct database connection.
3. Wrap the pipeline in a scheduler (Airflow, Prefect) for weekly runs.
4. Add Slack/email alerting for anomaly detection.
5. Expose the Excel report via an S3-backed web dashboard.
6. Add incremental load logic (only process new orders since last run).
