# Zomato Restaurant Analytics System

A complete, modular Restaurant Performance Analytics System built for the Cynaris Solutions Data Analyst Internship. It calculates five core KPIs per restaurant, ranks all eligible restaurants, detects anomalies, generates visualisations, and exports a formatted Excel scorecard — all from a single command.

---

## Project Overview

The system ingests delivery-platform transaction data, computes KPI scores, and produces a ranked scorecard that operations teams can use to identify top performers and restaurants needing attention.

**Analysis period:** Jan–Mar 2024 (13 ISO weeks)  
**Restaurants covered:** 50  
**Orders analysed:** ~5,000 (after deduplication)

---

## Five Core KPIs

| KPI | Formula | Direction |
|---|---|---|
| Order Volume | COUNT(DISTINCT valid order_id) per restaurant | Higher = Better |
| Average Rating Trend | MEAN(customer_rating) on Delivered orders; WoW delta | Higher = Better |
| Refund Rate | Refunded orders / Valid orders × 100 | Lower = Better |
| Delivery Time Avg | MEAN(delivery_time_minutes) on Delivered orders | Lower = Better |
| Delivery Time Std | STD(delivery_time_minutes) — consistency | Lower = Better |

**Overall Score** = weighted sum of min-max normalised KPI scores, scaled to 0–100.  
Weights are editable in `config/kpi_weights.yaml`.

---

## Folder Structure

```
zomato-restaurant-analytics/
├── data/
│   ├── raw/                    ← Place input CSV files here (never overwritten)
│   ├── processed/              ← Cleaned data and analysis outputs
│   └── external/               ← Optional enrichment data
├── notebooks/                  ← Five Jupyter notebooks
├── src/                        ← All Python modules
│   ├── logger.py               ← Centralised logging
│   ├── data_loader.py          ← CSV loading + column aliasing
│   ├── data_cleaning.py        ← Deduplication, type fixing, derived columns
│   ├── data_validation.py      ← Post-clean quality checks
│   ├── feature_engineering.py  ← Weekly + restaurant aggregations
│   ├── kpi_calculator.py       ← Normalisation and weighted scoring
│   ├── restaurant_ranking.py   ← Rank, top-N, bottom-N
│   ├── anomaly_detection.py    ← IQR, Z-score, WoW change detection
│   ├── visualization.py        ← 9 charts saved to visualizations/
│   ├── excel_report.py         ← 7-sheet Excel workbook
│   └── weekly_automation.py    ← Full pipeline orchestrator
├── sql/                        ← SQLite-compatible SQL scripts
├── reports/
│   ├── excel/                  ← Generated Excel workbooks
│   └── summaries/              ← Data availability report
├── visualizations/
│   ├── distributions/          ← Order volume, rating, refund, delivery charts
│   ├── trends/                 ← Weekly trend charts
│   └── comparisons/            ← Top/Bottom comparison + heatmap
├── config/
│   ├── settings.yaml           ← Paths, date ranges, thresholds
│   └── kpi_weights.yaml        ← KPI weights and scoring bands
├── tests/                      ← 61 pytest unit tests
├── docs/                       ← Methodology and findings documents
├── logs/                       ← Timestamped execution logs
├── main.py                     ← Entry point
└── requirements.txt
```

---

## Installation (macOS)

```bash
# 1. Clone or download the project
cd ~/Desktop/CYNARIS

# 2. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Place your datasets in data/raw/ (or use the synthetic ones already there)
```

---

## Running the Project

### Full pipeline
```bash
python main.py
```
This runs all 11 steps: load → clean → validate → aggregate → KPI score → rank → anomaly detect → visualise → Excel → save processed → summary.

### Dry run (validate without writing files)
```bash
python main.py --dry-run
```

### Data quality check only
```bash
python main.py --validate-only
```

### Run a single module
```bash
python main.py --module kpi       # KPI scoring only
python main.py --module rank      # Ranking only
python main.py --module viz       # Visualisations only
python main.py --module excel     # Excel report only
python main.py --module anomaly   # Anomaly detection only
```

### Run tests
```bash
python -m pytest tests/ -v
```

---

## Configuration

### Changing KPI weights

Edit `config/kpi_weights.yaml`:
```yaml
kpi_weights:
  avg_rating:
    weight: 30     # Change this number
    direction: 1   # +1 = higher is better, -1 = lower is better
```
Weights are automatically normalised — they just need to reflect relative importance. You do not need them to sum to any specific value.

### Changing date range

Edit `config/settings.yaml`:
```yaml
analysis:
  start_date: "2024-01-01"
  end_date:   "2024-03-31"
```
Leave both blank to use the full dataset.

### Changing input file paths

```yaml
data:
  raw_dir: "data/raw"
  files:
    transactions: "da_sales_transactions.csv"
```

### Changing column names (for real data with different headers)

```yaml
data:
  column_map:
    order_id: "your_actual_column_name"
    restaurant_id: "your_actual_column_name"
```

### Changing anomaly thresholds

```yaml
anomaly:
  zscore_threshold: 3.0
  rating_drop_threshold: 0.5
  refund_rate_threshold: 30.0
  delivery_outlier_minutes: 90
```

---

## Expected Output Files

After running `python main.py`:

| File | Location | Description |
|---|---|---|
| `restaurant_performance_YYYYMMDD.xlsx` | `reports/excel/` | 7-sheet management workbook |
| `restaurant_rankings.csv` | `data/processed/` | Full ranked scorecard |
| `transactions_clean.csv` | `data/processed/` | Cleaned transactions |
| `weekly_kpi_trends.csv` | `data/processed/` | Weekly KPI aggregation |
| `anomaly_report.csv` | `data/processed/` | Detected anomalies |
| `order_volume_distribution.png` | `visualizations/distributions/` | Histogram |
| `rating_distribution.png` | `visualizations/distributions/` | Histogram |
| `refund_rate_distribution.png` | `visualizations/distributions/` | Histogram |
| `delivery_time_distribution.png` | `visualizations/distributions/` | Histogram + boxplot |
| `weekly_order_volume.png` | `visualizations/trends/` | Line chart |
| `weekly_rating_trend.png` | `visualizations/trends/` | Line chart |
| `refund_rate_trend.png` | `visualizations/trends/` | Line chart |
| `top_bottom_comparison.png` | `visualizations/comparisons/` | Dual bar chart |
| `kpi_correlation_heatmap.png` | `visualizations/comparisons/` | Heatmap |
| `analytics_run.log` | `logs/` | Timestamped execution log |

---

## Switching to Real Data

1. Download your three CSV files from the Cynaris portal.
2. Place them in `data/raw/` with the exact filenames:
   - `da_sales_transactions.csv`
   - `da_product_catalogue.csv`
   - `da_customer_profiles.csv`
3. Run `python main.py --validate-only` first to check column compatibility.
4. If column names differ, update `config/settings.yaml → data.column_map`.
5. Run `python main.py` for the full analysis.

---

## Known Limitations

- No explicit restaurant master table in the source datasets — restaurant metadata is derived from product catalogue and transactions.
- Ratings are only collected for Delivered orders; Cancelled and Refunded orders carry no rating signal.
- Delivery time is recorded in minutes but no geospatial data is available, so route-based efficiency analysis is not possible.
- The synthetic dataset uses a 90-day window; trend analysis with more historical data would be more reliable.
- SQLite is used for local development; production deployment would use PostgreSQL or BigQuery.

---

## KPI Formulas (Quick Reference)

```
Order Volume  = COUNT(DISTINCT order_id)  WHERE status IN ('Delivered','Refunded','Partially Refunded')
Avg Rating    = AVG(customer_rating)       WHERE status = 'Delivered' AND rating IS NOT NULL
Refund Rate   = SUM(is_refunded) / COUNT(order_id) × 100  WHERE status IN valid_statuses
Delivery Avg  = AVG(delivery_time_minutes) WHERE status = 'Delivered'
Delivery Std  = STDDEV(delivery_time_minutes) WHERE status = 'Delivered'

Overall Score = Σ [ (weight_i / Σ weights) × normalised_score_i ] × 100
where normalised_score_i = (x - min) / (max - min) for direction=+1
                         = 1 - (x - min) / (max - min) for direction=-1
```
