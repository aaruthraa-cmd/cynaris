# KPI Definitions

## KPI A — Order Volume

**Definition:** The total count of distinct valid orders placed at a restaurant within the analysis period.

**Formula:** `COUNT(DISTINCT order_id) WHERE order_status IN ('Delivered','Refunded','Partially Refunded')`

**Why valid orders only:** Cancelled orders do not reflect restaurant performance because the customer chose to cancel before fulfilment began.

**Normalisation direction:** Higher = Better (+1). A restaurant with more orders is delivering more value to the platform.

---

## KPI B — Average Rating Trend

**Definition:** The mean customer rating across all delivered orders per restaurant, tracked week-over-week.

**Formula:**
```
avg_rating = AVG(customer_rating) WHERE order_status = 'Delivered'
rating_wow_change = avg_rating(current_week) - avg_rating(previous_week)
```

**Why Delivered only:** Ratings are null for cancelled and refunded orders. Including nulls would suppress the mean toward zero incorrectly.

**Scale:** 1.0 (worst) to 5.0 (best)

**Normalisation direction:** Higher = Better (+1).

---

## KPI C — Refund Rate

**Definition:** The percentage of valid orders that resulted in a full or partial refund.

**Formula:**
```
refund_rate = (COUNT(order_id WHERE is_refunded = 1) / COUNT(DISTINCT valid order_id)) × 100
```

**Includes:** Both 'Refunded' and 'Partially Refunded' statuses.

**Normalisation direction:** Lower = Better (−1). A high refund rate indicates quality or fulfilment failures.

---

## KPI D — Delivery Time Average

**Definition:** The mean time from order placement to delivery completion, in minutes, for delivered orders.

**Formula:** `AVG(delivery_time_minutes) WHERE order_status = 'Delivered'`

**Normalisation direction:** Lower = Better (−1).

---

## KPI E — Delivery Time Standard Deviation (Consistency)

**Definition:** The standard deviation of delivery time for delivered orders. Lower variability means customers can more reliably predict their wait time.

**Formula:** `STDDEV(delivery_time_minutes) WHERE order_status = 'Delivered'`

**Why this matters:** A restaurant that always delivers in 35±3 minutes is more trustworthy than one that delivers in 35±25 minutes, even though the mean is identical.

**Normalisation direction:** Lower = Better (−1).

---

## Overall Performance Score

**Definition:** A single composite score from 0 to 100 combining all five KPIs via configurable weighted averaging.

**Formula:**
```
score = Σ [ (weight_i / Σ weights) × normalised_kpi_i ] × 100
```

Where `normalised_kpi_i` is in [0, 1] after direction adjustment.

**Score bands:**
- Excellent: ≥ 75
- Good: 50–74
- Needs Improvement: < 50

**Editability:** Weights are stored in `config/kpi_weights.yaml`. Changing a weight re-runs scoring automatically on the next `python main.py` execution.
