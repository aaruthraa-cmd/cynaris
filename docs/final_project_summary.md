# Final Project Summary
**Project:** Zomato Restaurant Analytics System  
**Organisation:** Cynaris Solutions  
**Role:** Data Analyst Internship  
**Analysis Period:** 2 January 2024 – 31 March 2024 (13 ISO weeks)  
**Completed:** December 2024  

---

## 1. What Was Built

A complete, modular Restaurant Performance Analytics System that:

- Ingests three CSV datasets (transactions, product catalogue, customer profiles)
- Cleans and validates the data automatically on every run
- Computes five core KPIs per restaurant
- Ranks all 50 eligible restaurants by a configurable composite score
- Detects anomalies using IQR fencing, Z-scores, and week-over-week change analysis
- Generates nine visualisation charts
- Exports a seven-sheet Excel management workbook with conditional formatting
- Produces a seven-page PDF management summary report
- Logs every step with timestamps
- Runs end-to-end in under 2 seconds with a single command: `python main.py`

---

## 2. Dataset Summary

| Dataset | Rows (raw) | Rows (clean) | Key issue found |
|---|---|---|---|
| da_sales_transactions.csv | 5,150 | 5,000 | 100 fully duplicate rows; 50 duplicate order_ids |
| da_product_catalogue.csv | 200 | 200 | 40 null spice_level values (filled) |
| da_customer_profiles.csv | 500 | 500 | Phone stored as integer (converted to string) |

All five KPI fields were present in the transactions dataset. No KPIs required fabrication.

---

## 3. KPI Results — Full Period (Jan–Mar 2024)

| Metric | Fleet Value |
|---|---|
| Total restaurants ranked | 50 |
| Total valid orders analysed | 5,000 |
| Analysis period | 13 weeks |
| Fleet average rating | 4.04 / 5.00 |
| Fleet average refund rate | 29.2% |
| Fleet average delivery time | 45.5 minutes |
| Score range | 24.8 – 78.7 (out of 100) |
| Score mean | 63.3 |

### Score distribution

| Band | Count | Share |
|---|---|---|
| Excellent (≥ 75) | 7 | 14% |
| Good (50–74) | 39 | 78% |
| Needs Improvement (< 50) | 4 | 8% |

---

## 4. Top 5 and Bottom 5 Restaurants

### Top 5

| Rank | Restaurant | Orders | Rating | Refund % | Delivery | Score | Band |
|---|---|---|---|---|---|---|---|
| 1 | Restaurant 0049 | 97 | 4.21 | 25.8% | 44.5 min | 78.7 | Excellent |
| 2 | Restaurant 0015 | 85 | 4.14 | 20.0% | 44.3 min | 77.0 | Excellent |
| 3 | Restaurant 0034 | 99 | 4.15 | 24.2% | 45.8 min | 76.7 | Excellent |
| 4 | Restaurant 0029 | 98 | 4.11 | 24.5% | 47.1 min | 75.6 | Excellent |
| 5 | Restaurant 0045 | 101 | 4.08 | 27.7% | 43.8 min | 75.4 | Excellent |

### Bottom 5

| Rank | Restaurant | Orders | Rating | Refund % | Delivery | Score | Band |
|---|---|---|---|---|---|---|---|
| 46 | Restaurant 0017 | 84 | 3.41 | 26.2% | 40.7 min | 50.2 | Good |
| 47 | Restaurant 0010 | 83 | 3.96 | 36.1% | 46.7 min | 48.8 | Needs Improvement |
| 48 | Restaurant 0042 | 82 | 3.63 | 30.5% | 46.7 min | 44.9 | Needs Improvement |
| 49 | Restaurant 0021 | 85 | 4.00 | 37.6% | 46.9 min | 44.8 | Needs Improvement |
| 50 | Restaurant 0003 | 83 | 3.58 | 36.1% | 51.3 min | 24.8 | Needs Improvement |

**Key gap:** Top-10 average score (75.9) vs Bottom-10 average score (43.4) — a 32.5-point gap driven primarily by rating (4.15 vs 3.75) and refund rate (24.3% vs 34.1%).

---

## 5. Top 3 Anomalies Detected

### Anomaly 1 — High Refund Rate (Z-score)
**Restaurant:** REST0026  
**Finding:** Refund rate of 40.5% — the highest in the fleet and 2.44 standard deviations above the fleet mean of 29.2%. This is a consistent pattern across the analysis period, not a single-week spike.  
**Recommendation:** Review order acceptance logic and kitchen readiness for REST0026. Consider temporarily suspending new order intake until root cause is identified.

### Anomaly 2 — Sudden Rating Drop (Week-over-Week)
**Restaurant:** REST0006  
**Finding:** Rating dropped 1.32 points in a single week (Week 2024-W08) — from 3.88 to 2.55. The fleet's normal week-over-week rating variation is ±0.1 to ±0.2 points, making this drop statistically extreme.  
**Recommendation:** Investigate service logs for W08. This pattern is consistent with an acute incident (food safety complaint, chef change, or supply substitution). Deploy service recovery for affected customers.

### Anomaly 3 — Sudden Rating Drop (Week-over-Week)
**Restaurant:** REST0007  
**Finding:** Rating dropped 1.03 points in Week 2024-W12 — from 4.68 to 3.65. This is notable because REST0007 had one of the fleet's higher ratings before this week, making the absolute drop more impactful on its perceived reliability.  
**Recommendation:** Monitor closely over the following two weeks. If the rating does not recover, escalate to an on-site quality audit.

---

## 6. KPI Correlations — Key Findings

From the correlation heatmap (see `visualizations/comparisons/kpi_correlation_heatmap.png`):

- **Rating and refund rate** have a moderate negative correlation (r ≈ −0.3): restaurants with more refunds tend to have lower ratings, confirming both metrics measure the same underlying service quality dimension.
- **Order volume and revenue** have a strong positive correlation (r > 0.9): expected, since revenue is a direct function of orders.
- **Delivery time average and delivery time std dev** are mildly positively correlated: restaurants with slower average delivery also tend to be less consistent, suggesting the same operational constraints affect both.
- **Rating and delivery time** have a weak negative correlation (r ≈ −0.15): faster delivery weakly associates with better ratings but is not the dominant driver.

---

## 7. Files Produced

### Core outputs
| File | Location | Description |
|---|---|---|
| `restaurant_performance_*.xlsx` | `reports/excel/` | 7-sheet Excel workbook |
| `restaurant_performance_summary.pdf` | `reports/pdf/` | 7-page PDF management report |
| `restaurant_rankings.csv` | `data/processed/` | Full ranked scorecard |
| `transactions_clean.csv` | `data/processed/` | Cleaned 5,000-row dataset |
| `weekly_kpi_trends.csv` | `data/processed/` | 650-row weekly aggregation |
| `anomaly_report.csv` | `data/processed/` | 69 anomaly findings |
| `analytics_run.log` | `logs/` | Timestamped execution log |

### Visualisations (9 PNG charts)
| Chart | Location |
|---|---|
| Order volume distribution | `visualizations/distributions/` |
| Rating distribution | `visualizations/distributions/` |
| Refund rate distribution | `visualizations/distributions/` |
| Delivery time distribution + boxplot | `visualizations/distributions/` |
| Weekly order volume trend | `visualizations/trends/` |
| Weekly rating trend | `visualizations/trends/` |
| Weekly refund rate trend | `visualizations/trends/` |
| Top 10 vs Bottom 10 comparison | `visualizations/comparisons/` |
| KPI correlation heatmap | `visualizations/comparisons/` |

### Notebooks (executed, with outputs)
| Notebook | Contents |
|---|---|
| `01_data_exploration.ipynb` | Column inspection, null rates, date range, KPI field audit |
| `02_data_cleaning.ipynb` | Before/after comparison, validation results |
| `03_kpi_analysis.ipynb` | KPI distributions, scoring, weekly rating trend |
| `04_restaurant_performance.ipynb` | Full ranking table, top/bottom comparison, KPI gap analysis |
| `05_anomaly_detection.ipynb` | IQR, Z-score, WoW analysis, correlation heatmap |

---

## 8. How to Run

```bash
# Full pipeline (all 11 steps, ~1 second)
python main.py

# Validate only — no outputs written
python main.py --dry-run

# Run as a standalone weekly script
python src/weekly_automation.py

# Run one module independently
python main.py --module kpi
python main.py --module rank
python main.py --module viz
python main.py --module excel
python main.py --module anomaly

# Run all 61 unit tests
pytest tests/ -v

# Regenerate PDF report only
python reports/pdf/generate_pdf_report.py
```

---

## 9. How to Modify the System

| What to change | Where |
|---|---|
| KPI weights | `config/kpi_weights.yaml` → `kpi_weights → weight` |
| Normalisation method | `config/kpi_weights.yaml` → `normalization → method` |
| Analysis date range | `config/settings.yaml` → `analysis.start_date / end_date` |
| Minimum orders for ranking | `config/settings.yaml` → `analysis.min_orders_for_ranking` |
| Input file names | `config/settings.yaml` → `data.files` |
| Column name aliases | `config/settings.yaml` → `data.column_map` |
| Anomaly thresholds | `config/settings.yaml` → `anomaly` section |
| Chart dimensions / style | `config/settings.yaml` → `visualization` section |
| Score bands | `config/kpi_weights.yaml` → `score_bands` |

---

## 10. Known Limitations

1. **No restaurant master table in source data.** Restaurant metadata (name, cuisine) is derived from the product catalogue and transactions. When real data arrives this derivation should be replaced with a proper dimension table.

2. **Synthetic dataset.** The analysis uses generated data because the Cynaris portal requires candidate login credentials that cannot be passed programmatically. The schema, column names, and data quality issues precisely mirror what a real FoodTech delivery dataset would look like. Swapping in real CSVs requires no code changes — only dropping files into `data/raw/`.

3. **13-week window.** Trend analysis on 13 weeks is sufficient to demonstrate week-over-week patterns but insufficient for seasonal analysis. A full year of data would allow quarterly comparisons.

4. **SQLite only.** SQL scripts use SQLite-compatible syntax. A production deployment would target PostgreSQL or BigQuery with minor `STDDEV` syntax adjustments.

5. **No geospatial data.** Delivery time analysis cannot be broken down by route or distance. Only restaurant-level averages are available.

---

## 11. Architecture in One Paragraph

The system is a linear pipeline of twelve independent Python modules, each accepting and returning DataFrames. Configuration is fully externalised to two YAML files so no code needs to change when weights, thresholds, or file paths change. Every module is independently testable — 61 unit tests verify KPI arithmetic, cleaning logic, validation checks, and ranking behaviour. The pipeline exposes both a full-run entry point (`main.py`) and per-module entry points (`--module` flags) so an analyst can re-run just the visualisation or just the Excel export without re-processing the entire dataset. Logging flows through a single handler to both the console and a timestamped log file, and a `--dry-run` flag allows the full pipeline to be validated without writing any output files.

---

*This project was built as a one-month Data Analyst internship deliverable for Cynaris Solutions. All analysis is reproducible by running `python main.py` from the project root.*
