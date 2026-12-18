# Methodology Document
**Project:** Zomato Restaurant Analytics System  

---

## 1. Data Pipeline Architecture

```
Raw CSVs (data/raw/)
        │
        ▼
   data_loader.py          ← Load, alias columns
        │
        ▼
  data_cleaning.py         ← Dedup, type fix, derive time columns
        │
        ▼
 data_validation.py        ← Post-clean assertions
        │
        ▼
feature_engineering.py     ← Weekly agg + restaurant agg
        │
        ▼
  kpi_calculator.py        ← Normalise + score
        │
        ▼
restaurant_ranking.py      ← Rank, top-N, bottom-N
        │
        ▼
anomaly_detection.py       ← IQR + Z-score + WoW analysis
        │
        ▼
  visualization.py         ← 9 charts
        │
        ▼
   excel_report.py         ← 7-sheet workbook
        │
        ▼
  data/processed/          ← Outputs saved
```

---

## 2. Valid vs Invalid Orders

Only orders with `order_status` in `['Delivered', 'Refunded', 'Partially Refunded']` are included
in KPI calculations. Cancelled orders are excluded because:
- They did not complete the fulfilment cycle
- Including them would dilute restaurant-level volume metrics with unactionable noise
- Ratings and delivery times are always null for cancelled orders

---

## 3. Normalisation

**Method:** Min-Max scaling (default; configurable via `config/kpi_weights.yaml`)

```
normalised = (x - min) / (max - min)
```

Applied independently to each KPI across all restaurants. If all restaurants have the same
value for a KPI (constant series), that KPI scores 0.5 for all to avoid dividing by zero.

**Direction adjustment:** KPIs where lower is better (refund_rate, delivery_time_avg, delivery_time_std)
have their normalised score flipped: `score = 1 - normalised`. This ensures that
"higher normalised score = better restaurant" uniformly across all KPIs before weighting.

---

## 4. Composite Score

```
overall_score = Σ [ (weight_i / Σ weights) × score_i ] × 100
```

Scaled to [0, 100]. Default weights:

| KPI | Weight | % of total |
|---|---|---|
| Avg Rating | 30 | 30% |
| Order Volume | 25 | 25% |
| Refund Rate | 20 | 20% |
| Delivery Time Avg | 15 | 15% |
| Delivery Time Std | 10 | 10% |

---

## 5. Anomaly Detection Methods

**IQR (Delivery time):**
```
Q1 = 25th percentile, Q3 = 75th percentile
IQR = Q3 - Q1
Upper fence = Q3 + 1.5 × IQR
Outlier = delivery_time_minutes > upper_fence
```

**Z-score (Refund rate):**
```
z = (x - μ) / σ
Flagged if z > 3.0 OR refund_rate > 30%
```

**Week-over-week (Rating drop):**
```
Δ = avg_rating(week_t) - avg_rating(week_t-1)
Flagged if Δ < -0.5
```

---

## 6. Weekly Aggregation

Transactions are grouped by `(restaurant_id, week_label)` where `week_label = YYYY-WNN`
using ISO week numbering. This avoids the year-boundary split issue where calendar weeks
straddle December/January.

---

## 7. Rating Trend Classification

For each restaurant, a linear slope is fitted to its full sequence of weekly average ratings:

```python
slope = numpy.polyfit(range(len(weekly_ratings)), weekly_ratings, deg=1)[0]
Improving: slope > +0.05
Declining: slope < -0.05
Stable: otherwise
```

---

## 8. Assumptions

1. Each `order_id` maps to exactly one restaurant and one product per transaction row.
2. `delivery_time_minutes` is recorded in minutes from order placement to delivery completion.
3. Ratings reflect the customer's overall experience, not just food quality.
4. Restaurants with fewer than 10 valid orders in the analysis period are excluded from rankings
   (insufficient data for reliable KPI estimation).
5. Partial refunds are treated the same as full refunds for the refund rate KPI (binary flag).
